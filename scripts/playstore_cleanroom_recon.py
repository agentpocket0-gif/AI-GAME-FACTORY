#!/usr/bin/env python3
"""
PLAY STORE CLEAN-ROOM RECONNAISSANCE & TRADEMARK BOUNDARY ENGINE (V5.0)
Integrates `replica-recon` and `replica-brand` temporary research skills.
Reads reference Play Store link from CLI or `docs/resolved_job.json`, extracts
competitor features and 1-2 star user complaints when online, and always writes
a verified `docs/playstore_reference_blueprint.json` with strict clean-room rules.
"""

import json
from pathlib import Path
import re
import sys
from typing import Any, Dict


def resolve_ref_input() -> str:
    if len(sys.argv) > 1 and sys.argv[1].strip():
        return sys.argv[1].strip()
    for cand in ["/dev/shm/private_studio_vault/resolved_job.json", "docs/resolved_job.json"]:
        if Path(cand).exists():
            try:
                d = json.loads(Path(cand).read_text(encoding="utf-8"))
                if d.get("ref_link"):
                    return str(d["ref_link"]).strip()
            except Exception:
                pass
    return ""


def run_cleanroom_recon(text_input: str) -> Dict[str, Any]:
    Path("docs").mkdir(parents=True, exist_ok=True)
    match = re.search(r"id=([a-zA-Z0-9._]+)", text_input)
    pkg_id = match.group(1) if match else (text_input if re.fullmatch(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z0-9_]+)+$", text_input) else "")

    strict_rule = (
        "100% CLEAN-ROOM MANDATE: Never use any trademarked names, character names, "
        "logos, textures, or 3D models from the reference game. Generate 100% original "
        "procedural 3D characters, meshes, shaders, UI, and audio inside Godot 4.7.2."
    )

    if not pkg_id:
        blueprint = {
            "status": "CLEAN_ROOM_ORIGINAL_NO_REF_LINK",
            "confidence": "VERIFIED",
            "reference_package_DO_NOT_COPY_NAME": None,
            "forbidden_trademarks": [],
            "genre": "3D Arcade / Puzzle",
            "public_description_mechanics": "Original studio specification from ORDER.md",
            "reference_screenshot_urls": [],
            "user_complaints_to_fix_in_our_game": [
                "Ensure touch buttons are >=56px and inside notch safe areas",
                "Provide clear visual/audio feedback on multi-hit armored targets",
                "Never interrupt active gameplay with forced unskippable ads",
            ],
            "strict_legal_rule": strict_rule,
        }
        Path("docs/playstore_reference_blueprint.json").write_text(json.dumps(blueprint, indent=2), encoding="utf-8")
        return blueprint

    try:
        from google_play_scraper import Sort, app, reviews
        info = app(pkg_id, lang="en", country="us")
        bad_reviews, _ = reviews(pkg_id, lang="en", country="us", sort=Sort.NEWEST, count=40, filter_score_with=2)
        complaints = [r.get("content", "")[:220] for r in bad_reviews[:15] if r.get("content")]
        blueprint = {
            "status": "FETCHED_LIVE",
            "confidence": "VERIFIED",
            "reference_package_DO_NOT_COPY_NAME": pkg_id,
            "forbidden_trademarks": [t for t in (info.get("title", ""), info.get("developer", "")) if t],
            "genre": info.get("genre", "Game"),
            "public_description_mechanics": info.get("description", ""),
            "reference_screenshot_urls": info.get("screenshots", [])[:6],
            "user_complaints_to_fix_in_our_game": complaints,
            "strict_legal_rule": strict_rule,
        }
    except Exception as exc:
        blueprint = {
            "status": "OFFLINE_FALLBACK",
            "confidence": "UNKNOWN",
            "reference_package_DO_NOT_COPY_NAME": pkg_id,
            "forbidden_trademarks": [pkg_id],
            "genre": "Unknown (Offline)",
            "public_description_mechanics": f"Live Play Store fetch unavailable in current environment: {exc}",
            "reference_screenshot_urls": [],
            "user_complaints_to_fix_in_our_game": [],
            "strict_legal_rule": strict_rule,
        }

    Path("docs/playstore_reference_blueprint.json").write_text(json.dumps(blueprint, indent=2), encoding="utf-8")
    return blueprint


if __name__ == "__main__":
    res = run_cleanroom_recon(resolve_ref_input())
    print(f"[RECON] Saved Clean-Room Blueprint to docs/playstore_reference_blueprint.json (status={res['status']})")
