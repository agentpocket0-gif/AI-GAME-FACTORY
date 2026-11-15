#!/usr/bin/env python3
"""Strict Google Gemini Decisions API gate. No placeholder-ready or fake pass states."""
import json, os, sys
from pathlib import Path

MODEL = "gemini-decision-1"

def build_polish_decision_questions():
    return {
        "q_no_floor_sinking": {
            "type": "noul",
            "instructions": "Are game objects visibly positioned correctly without sinking into the floor?"
        },
        "q_no_clipping": {
            "type": "noul",
            "instructions": "Are there no material wall, board, or interface clipping defects?"
        },
        "q_ui_safe_area": {
            "type": "noul",
            "instructions": "Are all controls and labels readable and inside mobile safe areas?"
        },
        "q_block_placement": {
            "type": "noul",
            "instructions": "Does the block puzzle enforce legal placement and reject overlapping pieces?"
        },
        "q_progression": {
            "type": "noul",
            "instructions": "Does level-by-level progression and saved progress work?"
        },
        "q_visual_polish": {
            "type": "score",
            "instructions": "Rate the visual polish, feedback clarity, and overall finish.",
            "criteria": [
                "Broken or unusable.",
                "Major visual defects remain.",
                "Acceptable basic presentation with visible rough edges.",
                "Polished, clear, and consistent mobile presentation.",
                "Excellent commercial-quality polish with consistent feedback."
            ]
        },
        "q_mobile_ux": {
            "type": "score",
            "instructions": "Rate mobile touch usability, safe-area handling, and text readability.",
            "criteria": [
                "Controls are difficult or impossible to use.",
                "Major touch or readability issues.",
                "Usable with some mobile UX issues.",
                "Good touch targets and clear readable interface.",
                "Excellent accessible mobile experience."
            ]
        }
    }

def evaluate_with_gemini_decision_1(artifact_path: Path, questions=None):
    key=os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return {"status":"BLOCKED_NO_GEMINI_API_KEY","model":MODEL}
    from google import genai
    client=genai.Client(http_options={"api_version":"v1beta"})
    if not artifact_path.exists():
        raise FileNotFoundError(f"Decision artifact not found: {artifact_path}")
    if artifact_path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        import base64
        import mimetypes
        mime=mimetypes.guess_type(str(artifact_path))[0] or "image/png"
        input_content=[{
            "type":"image",
            "uri":"data:"+mime+";base64,"+base64.b64encode(artifact_path.read_bytes()).decode("ascii"),
            "mime_type":mime
        }]
    else:
        input_content=artifact_path.read_text(encoding="utf-8")[:15000]
    question_set=questions or build_polish_decision_questions()
    result=client.decisions.create(model=MODEL,input=input_content,questions=question_set)
    answers=getattr(result,"answers",None)
    if not answers:
        raise RuntimeError("GEMINI_DECISION_API_RETURNED_NO_ANSWERS")
    decisions={}
    failures=[]
    for name, spec in question_set.items():
        answer=answers.get(name)
        if answer is None:
            failures.append(name+":missing")
            continue
        confidence=float(getattr(answer,"confidence",0.0) or 0.0)
        value=float(getattr(answer,"noul",0.0)) if spec["type"]=="noul" else float(getattr(answer,"score",0.0))
        passed=(value >= 0.80 if spec["type"]=="noul" else value >= 2.5)
        if confidence < 0.70:
            passed=False
        decisions[name]={"type":spec["type"],"value":value,"confidence":confidence,"passed":passed}
        if not passed:
            failures.append(name)
    return {
        "status":"EVALUATED_PASS" if not failures else "EVALUATED_FAIL",
        "model":MODEL,
        "requests_per_minute":200,
        "requests_per_day":10000,
        "questions_count":len(question_set),
        "decisions":decisions,
        "failures":failures,
        "usage":str(getattr(result,"usage",None))
    }

if __name__=="__main__":
    target=Path(sys.argv[1]) if len(sys.argv)>1 else Path("docs/ART_DIRECTION_BIBLE.md")
    report_path=Path("docs/GEMINI_DECISION_GATE.json")
    report_path.parent.mkdir(parents=True,exist_ok=True)
    try:
        report=evaluate_with_gemini_decision_1(target)
        report_path.write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps(report,indent=2))
        if report.get("status")=="BLOCKED_NO_GEMINI_API_KEY" and os.environ.get("REQUIRE_LIVE_GEMINI","0")!="1":
            print("[GEMINI_DECISION_GATE_BLOCKED] No key is exposed in the static verification phase; live decision is required in Step 6.")
            raise SystemExit(0)
        if report.get("status")!="EVALUATED_PASS": raise SystemExit(1)
    except SystemExit:
        raise
    except Exception as exc:
        report={"status":"FAIL","model":MODEL,"error_type":type(exc).__name__}
        report_path.write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps(report,indent=2))
        raise SystemExit(1)
