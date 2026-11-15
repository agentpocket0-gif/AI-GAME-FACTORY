#!/usr/bin/env python3
"""Fail-closed four-suite video/audio QA: Gemini first, NVIDIA Omni fallback."""
import os, sys, time, subprocess, tempfile, base64
from pathlib import Path

GEMINI_MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash")
OMNI_MODEL = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"

def validate_deterministic_telemetry(suite_name: str, telemetry_text: str) -> list[str]:
    errors=[]
    if not telemetry_text.strip(): return [f"Telemetry for {suite_name} is missing or empty."]
    if "Status=COMPLETED" not in telemetry_text: errors.append("Status=COMPLETED marker is missing.")
    for line in telemetry_text.splitlines():
        if "QA_FAIL" in line or "CRITICAL_ERROR" in line: errors.append(line.strip())
    if suite_name == "mechanics_lab" and "block_puzzle" in os.environ.get("STUDIO_GENRE", "block_puzzle"):
        if "[BLOCK_PUZZLE_SELF_TEST_PASS]" not in telemetry_text and "[MECHANICS_LAB_PASS]" not in telemetry_text:
            errors.append("Missing block-puzzle mechanics self-test marker.")
    if suite_name == "multi_levels":
        for marker in ("[LEVEL_1_PASS]", "[LEVEL_8_PASS]", "[LEVEL_16_PASS]", "[LEVEL_30_PASS]"):
            if marker not in telemetry_text: errors.append(f"Missing progression marker {marker}")
    if suite_name == "save_ads_and_edge":
        for marker in ("[SAVE_LOAD_PASS]", "[OFFLINE_MODE_PASS]", "[GAME_OVER_AND_VICTORY_PASS]"):
            if marker not in telemetry_text: errors.append(f"Missing save/edge marker {marker}")
    return errors

def _explicit_verdict(text: str) -> str:
    upper=(text or "").upper()
    if "VERDICT: FAIL" in upper: return "FAIL"
    if "VERDICT: PASS" in upper: return "PASS"
    return "NO_EXPLICIT_VERDICT"

def _gemini(video_path: Path, prompt: str) -> tuple[str,str]:
    from google import genai
    key=os.environ.get("GEMINI_API_KEY", "").strip()
    if not key: return "NO_KEY", ""
    client=genai.Client(api_key=key)
    uploaded=client.files.upload(file=str(video_path))
    for _ in range(60):
        state=getattr(uploaded, "state", None)
        if not state or getattr(state, "name", "") != "PROCESSING": break
        time.sleep(2)
        uploaded=client.files.get(name=uploaded.name)
    if getattr(getattr(uploaded, "state", None), "name", "") == "FAILED":
        raise RuntimeError("Gemini file processing failed")
    last=""
    for model in GEMINI_MODELS:
        try:
            result=client.models.generate_content(model=model, contents=[uploaded, prompt])
            last=(getattr(result, "text", "") or "").strip()
            verdict=_explicit_verdict(last)
            print(f"[GEMINI_VIDEO_QA] model={model} verdict={verdict}")
            if verdict in ("PASS", "FAIL"): return verdict,last
        except Exception as exc:
            print(f"[GEMINI_VIDEO_QA_RETRY] model={model} error_type={type(exc).__name__}")
    return "NO_EXPLICIT_VERDICT", last

def _nvidia_omni(video_path: Path, prompt: str) -> tuple[str,str]:
    key=(os.environ.get("NVIDIA_API_KEY", "").strip() or os.environ.get("NVIDIA_NIM_API_KEY", "").strip())
    if not key: return "NO_KEY", ""
    import openai
    with tempfile.TemporaryDirectory(prefix="omni_qa_") as tmp:
        sample=Path(tmp)/"omni_sample.mp4"
        # NVIDIA Omni accepts up to 2 minutes. Sample at 1 FPS and keep the audio track.
        subprocess.run([
            "ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(video_path),
            "-t","120","-vf","fps=1,scale=1280:-2",
            "-c:v","libx264","-preset","veryfast","-crf","32","-pix_fmt","yuv420p",
            "-c:a","aac","-b:a","48k","-ac","1","-movflags","+faststart",str(sample)
        ],check=True)
        if sample.stat().st_size > 24 * 1024 * 1024:
            raise RuntimeError("NVIDIA_OMNI_VIDEO_SAMPLE_EXCEEDS_24MB")
        video_data_uri="data:video/mp4;base64,"+base64.b64encode(sample.read_bytes()).decode("ascii")
        client=openai.OpenAI(base_url="https://integrate.api.nvidia.com/v1",api_key=key,timeout=300)
        response=client.chat.completions.create(
            model=OMNI_MODEL,
            messages=[{"role":"user","content":[
                {"type":"text","text":prompt+" Inspect the sampled gameplay video, including its embedded audio. Reply with an explicit VERDICT: PASS or VERDICT: FAIL and concise evidence."},
                {"type":"video_url","video_url":{"url":video_data_uri}},
            ]}],
            max_tokens=2048,temperature=0.2,stream=False,
            extra_body={"mm_processor_kwargs":{"use_audio_in_video":True},"chat_template_kwargs":{"enable_thinking":False}},
        )
        answer=(response.choices[0].message.content or "").strip()
        return _explicit_verdict(answer),answer

def main() -> None:
    if len(sys.argv)>1 and sys.argv[1]=="--mode":
        print("Gemini models="+", ".join(GEMINI_MODELS)+"; NVIDIA fallback="+OMNI_MODEL); return
    suite=sys.argv[1] if len(sys.argv)>1 else "ui_shop"
    video=Path(sys.argv[2]) if len(sys.argv)>2 else Path(f"/tmp/qa_videos/{suite}.mp4")
    telemetry_dir=Path(sys.argv[3]) if len(sys.argv)>3 else Path("/tmp/studio_qa")
    telemetry_file=telemetry_dir/f"telemetry_{suite}.txt"
    telemetry=telemetry_file.read_text(encoding="utf-8") if telemetry_file.exists() else ""
    errors=validate_deterministic_telemetry(suite,telemetry)
    if errors:
        print("VERDICT: FAIL (deterministic telemetry gate)")
        for error in errors: print(" - "+error)
        raise SystemExit(1)
    if not video.exists() or video.stat().st_size<1024:
        print("VERDICT: FAIL (video artifact missing or empty)"); raise SystemExit(1)
    prompt=(f"Suite: {suite}\nDeterministic telemetry:\n{telemetry}\n"
            "Inspect gameplay motion, layout, text overlap, control response, clipping, "
            "audio quality, and any visible defects. Fail on material defects. "
            "Return exactly VERDICT: PASS or VERDICT: FAIL and concise evidence.")
    gem_key=os.environ.get("GEMINI_API_KEY", "").strip()
    nvidia_key=(os.environ.get("NVIDIA_API_KEY", "").strip() or os.environ.get("NVIDIA_NIM_API_KEY", "").strip())
    if not gem_key and not nvidia_key:
        if os.environ.get("REQUIRE_MULTIMODAL_QA","0")=="1":
            print("VERDICT: FAIL (no Gemini or NVIDIA multimodal QA key configured; API QA was not run)")
            raise SystemExit(2)
        print("[WARN] No multimodal QA keys in local offline unit-test mode; no API pass is claimed.")
        print("VERDICT: BLOCKED (offline deterministic checks only)"); raise SystemExit(2)
    gem_verdict="NO_EXPLICIT_VERDICT"
    if gem_key:
        try:
            gem_verdict,answer=_gemini(video,prompt)
            if gem_verdict=="PASS": print("VERDICT: PASS (Gemini multimodal review)"); return
            if gem_verdict=="FAIL": print("VERDICT: FAIL (Gemini reviewer found defects)"); print(answer[:1200]); raise SystemExit(1)
        except Exception as exc:
            print(f"[GEMINI_VIDEO_QA_FAILED] error_type={type(exc).__name__}; trying NVIDIA Omni fallback")
    omni_verdict="NO_KEY"
    if nvidia_key:
        try:
            omni_verdict,answer=_nvidia_omni(video,prompt)
            print(f"[NVIDIA_OMNI_QA] model={OMNI_MODEL} verdict={omni_verdict}")
            if omni_verdict=="PASS": print("VERDICT: PASS (NVIDIA Omni video/audio review)"); return
            if omni_verdict=="FAIL": print("VERDICT: FAIL (NVIDIA Omni reviewer found defects)"); print(answer[:1200]); raise SystemExit(1)
        except Exception as exc:
            print(f"[NVIDIA_OMNI_QA_FAILED] error_type={type(exc).__name__}")
    print("VERDICT: FAIL (configured multimodal APIs did not return an explicit PASS)")
    raise SystemExit(1)

if __name__=="__main__": main()
