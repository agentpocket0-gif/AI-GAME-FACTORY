#!/usr/bin/env python3
"""Execute real DSH headless code generation through the private NVIDIA NIM route."""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FILES=("scripts/game_manager.gd","scripts/ui_controller.gd")
PERMANENT_SKILLS=(".agents/skills/awesome-gamedev-agent-skills",".agents/skills/godogen",".agents/skills/security-audit")
TEMPORARY_SKILLS=(".agents/skills/replica-recon",".agents/skills/replica-entrepreneur",".agents/skills/replica-brand",".agents/skills/craft-anything")

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "MISSING"

def audit_skills() -> dict:
    result={}
    for folder in PERMANENT_SKILLS:
        p=ROOT/folder
        docs=list(p.rglob("SKILL.md")) if p.exists() else []
        if not docs: raise RuntimeError("PERMANENT_SKILL_MISSING: "+folder)
        result[Path(folder).name]={"status":"LOADED","skill_docs":len(docs),"bytes":sum(x.stat().st_size for x in docs)}
    for folder in TEMPORARY_SKILLS:
        p=ROOT/folder
        docs=list(p.rglob("SKILL.md")) if p.exists() else []
        result[Path(folder).name]={"status":"LOADED" if docs else "OPTIONAL_NOT_PRESENT","skill_docs":len(docs)}
    return result

def private_nim_probe(env: dict) -> dict:
    if not env.get("NVIDIA_NIM_API_KEY","").strip(): raise RuntimeError("NVIDIA_NIM_API_KEY_NOT_CONFIGURED")
    if not env.get("LITELLM_MASTER_KEY","").strip(): raise RuntimeError("LITELLM_MASTER_KEY_NOT_CONFIGURED")
    from openai import OpenAI
    client=OpenAI(base_url="http://127.0.0.1:4000/v1",api_key=env["LITELLM_MASTER_KEY"],timeout=180)
    start=time.monotonic()
    response=client.chat.completions.create(model="studio-coder",messages=[{"role":"user","content":"Reply with exactly this token and no other text: V5_NIM_LIVE_OK"}],max_tokens=24,temperature=0)
    answer=(response.choices[0].message.content or "").strip()
    if "V5_NIM_LIVE_OK" not in answer: raise RuntimeError("NVIDIA_NIM_PROBE_UNEXPECTED_RESPONSE")
    return {"status":"PASS","model_route":"studio-coder","http_request_confirmed":True,"latency_ms":int((time.monotonic()-start)*1000),"response_sha256":hashlib.sha256(answer.encode()).hexdigest()}

def run_dsh(prompt: str, dsh_bin: str, env: dict) -> str:
    result=subprocess.run([dsh_bin,"--profile","headless","--permission-mode","workspace-write","--add-dir",str(ROOT),prompt],cwd=ROOT,env=env,text=True,capture_output=True,timeout=3600,check=False)
    if result.returncode != 0:
        tail=(result.stderr or result.stdout or "No diagnostic returned").strip()[-1000:]
        raise RuntimeError("DSH_HEADLESS_FAILED exit="+str(result.returncode)+": "+tail)
    return (result.stdout or "").strip()

def build_prompt() -> str:
    order=(ROOT/"ORDER.md").read_text(encoding="utf-8")
    return (
        "You are the ONLY coding agent in AI Game Studio V5.0. Use your file tools to implement the actual playable game in this repository, not merely a plan.\n\n"
        "AUTHORITATIVE USER ORDER:\n"+order+"\n\n"
        "Build an original clean-room finite level-by-level block puzzle in Godot 4.7.2. This is NOT a bubble shooter, racing game or endless map. Never copy code, levels, images, assets, branding, text or exact UI from the Play Store reference. Use its broad public game category only.\n\n"
        "Modify these existing files: scripts/game_manager.gd and scripts/ui_controller.gd. You may add original level-data GDScript files only when needed. Do not alter project.godot, main.tscn, the verifier bot, QA gates, export presets, signing, or security scripts.\n\n"
        "GameManager must implement an 8x8 board, legal placement, overlap rejection, a 3-piece tray, no rotation, placement, simultaneous row and column clearing, score and combo system, 30 finite original level definitions, level loading and progression, save/resume, pause, retry, victory and game-over. Required functions: can_place_piece(), place_piece(), clear_completed_lines(), load_level(level_num: int) -> bool (true only when the level loads successfully), run_block_puzzle_self_test(). The self-test returns a Dictionary with true results for legal_placement, invalid_overlap_rejected, row_clear, column_clear, score_progression, and level_progression.\n\n"
        "The UI must include a complete responsive portrait mobile layout, tutorial, playable board, three-piece tray, score and level HUD, pause/settings/retry/win/lose transitions and accessible touch targets. Preserve safe-area and audio systems. All paths must exist.\n\n"
        "Do not use OS.execute, JavaScriptBridge, shell execution, external runtime downloads, remote assets, proprietary assets, or any secret. Do not falsify QA telemetry or write PASS markers. After editing, run Godot import/headless tests if available and fix errors. Be honest about remaining issues. Return a concise summary of the real files changed and tests executed."
    )

def execute() -> dict:
    cfg=json.loads((ROOT/"dsh_config.json").read_text(encoding="utf-8"))
    if cfg.get("harness")!="deepseek-harness" or cfg.get("opencode_enabled") is not False or cfg.get("shared_free_model_plugin_enabled") is not False:
        raise RuntimeError("DSH_MUST_BE_THE_ONLY_PRIVATE_CODING_AGENT")
    skills=audit_skills()
    dsh_bin=shutil.which("dsh")
    env=os.environ.copy()
    env["DSH_PERMISSION_MODE"]="workspace-write"
    env["DSH_HOME"]=env.get("DSH_HOME",str(Path.home()/".dsh"))
    if not dsh_bin:
        blocked={"status":"BLOCKED_DSH_CLI_NOT_INSTALLED","harness":"@deepseek-ai/dsh","secrets_logged":False,"generated_by_live_api":False}
        out=ROOT/"docs/DSH_SKILL_EXECUTION_REPORT.json"
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(blocked,indent=2),encoding="utf-8")
        print("[DSH_LIVE_CODEGEN_BLOCKED] DSH binary unavailable in static verification phase.")
        if env.get("REQUIRE_LIVE_DSH","0")=="1":
            raise RuntimeError("REQUIRE_LIVE_DSH enabled but DSH CLI was not installed")
        return blocked
    if not env.get("NVIDIA_NIM_API_KEY","").strip() or not env.get("LITELLM_MASTER_KEY","").strip():
        blocked={
            "status":"BLOCKED_NO_LIVE_NIM_CREDENTIALS",
            "harness":"@deepseek-ai/dsh",
            "profile":"headless",
            "secrets_logged":False,
            "skills":skills,
            "generated_by_live_api":False
        }
        out=ROOT/"docs/DSH_SKILL_EXECUTION_REPORT.json"
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(blocked,indent=2),encoding="utf-8")
        print("[DSH_LIVE_CODEGEN_BLOCKED] Static/offline verification only; no game source was generated.")
        if env.get("REQUIRE_LIVE_DSH","0")=="1":
            raise RuntimeError("REQUIRE_LIVE_DSH enabled but private NVIDIA NIM credentials/router were unavailable")
        return blocked
    probe=private_nim_probe(env)
    before={p:sha(ROOT/p) for p in FILES}
    output=run_dsh(build_prompt(),dsh_bin,env)
    after={p:sha(ROOT/p) for p in FILES}
    changed=[p for p in FILES if after[p]!=before[p] and after[p]!="MISSING"]
    if len(changed)!=len(FILES):
        raise RuntimeError("DSH_DID_NOT_CHANGE_BOTH_GAME_FILES: "+json.dumps(changed))
    game=(ROOT/FILES[0]).read_text(encoding="utf-8")
    ui=(ROOT/FILES[1]).read_text(encoding="utf-8")
    required=("func can_place_piece(","func place_piece(","func clear_completed_lines(","func load_level(","func run_block_puzzle_self_test(")
    missing=[sig for sig in required if sig not in game]
    if missing: raise RuntimeError("DSH_GAME_CONTRACT_MISSING: "+", ".join(missing))
    forbidden=("OS.execute(","JavaScriptBridge","HTTPClient.new(","http://","https://")
    for path,source in ((FILES[0],game),(FILES[1],ui)):
        for term in forbidden:
            if term in source: raise RuntimeError("DISALLOWED_RUNTIME_OR_REMOTE_CODE in "+path+": "+term)
    report={
        "status":"LIVE_DSH_CODEGEN_PASS","harness":"@deepseek-ai/dsh","profile":"headless",
        "coding_provider":"private NVIDIA NIM via LiteLLM","nim_probe":probe,
        "game_source_files_changed":changed,"before_sha256":before,"after_sha256":after,
        "source_contract":"PASS","secrets_logged":False,"skills":skills,
        "cli_response_sha256":hashlib.sha256(output.encode()).hexdigest(),"generated_by_live_api":True
    }
    out=ROOT/"docs/DSH_SKILL_EXECUTION_REPORT.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("[LIVE_DSH_CODEGEN_PASS] NIM live probe succeeded; DSH changed both required game source files.")
    return report

if __name__=="__main__":
    try: print(json.dumps(execute(),indent=2))
    except Exception as exc:
        print("[LIVE_DSH_CODEGEN_FAIL] "+type(exc).__name__+": "+str(exc)[:500])
        sys.exit(1)
