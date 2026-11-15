#!/usr/bin/env python3
"""
DEEP PLAYER REVIEW & MARKET INTELLIGENCE ENGINE (V5.0)
Integrates `replica-entrepreneur` skill rules to classify Play Store reviews
across 10 structured complaint categories, scrub PII, and derive actionable
design improvements. Reads package ID from CLI, `--intel` JSON, or `resolved_job.json`.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List

COMPLAINT_CATEGORIES: Dict[str, List[str]] = {
    "crashes_and_technical_bugs": ["crash", "freeze", "bug", "glitch", "stuck", "black screen", "won't open"],
    "poor_controls_and_gameplay": ["control", "steering", "aim", "laggy input", "unresponsive", "clunky"],
    "repetitive_content": ["repetitive", "boring", "same level", "monotonous", "nothing new"],
    "difficult_or_unfair_levels": ["impossible", "unfair", "too hard", "pay to win", "rigged"],
    "excessive_advertising": ["too many ads", "ad every", "forced ad", "unskippable", "commercials"],
    "expensive_purchases_and_monetization": ["expensive", "greedy", "overpriced", "money grab", "scam"],
    "progression_and_reward_problems": ["no reward", "lost progress", "reset", "save", "coins missing"],
    "performance_battery_and_compatibility": ["lag", "fps", "battery", "overheat", "slow", "drain"],
    "missing_features_and_player_requests": ["wish", "add ", "missing", "need ", "offline", "multiplayer"],
    "ui_accessibility_and_language_issues": ["small text", "button", "cut off", "notch", "hindi", "language", "font"],
}


def scrub_pii(text: str) -> str:
    text = re.sub(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", "[EMAIL_REDACTED]", text)
    text = re.sub(r"\+?\d[\d\s-]{7,}\d", "[PHONE_REDACTED]", text)
    return text


def classify_reviews(reviews_list: List[Dict[str, Any]], source_note: str) -> Dict[str, Any]:
    counts: Counter = Counter()
    positives: List[str] = []
    severity_examples: Dict[str, List[str]] = {k: [] for k in COMPLAINT_CATEGORIES}

    for rev in reviews_list:
        body = scrub_pii(str(rev.get("content", "")))
        score = int(rev.get("score", 3))
        low = body.lower()
        if score >= 4 and len(positives) < 10:
            positives.append(body[:240])
        for cat, keywords in COMPLAINT_CATEGORIES.items():
            if any(kw in low for kw in keywords):
                counts[cat] += 1
                if len(severity_examples[cat]) < 3:
                    severity_examples[cat].append(body[:220])

    return {
        "active_skill": "Jakeschincariol/replica-skill (replica-entrepreneur)",
        "total_reviews_examined": len(reviews_list),
        "source_coverage": source_note,
        "language": "en",
        "pii_scrubbed": True,
        "complaint_frequency_by_category": dict(counts),
        "top_player_loves_samples": positives,
        "complaint_samples": {k: v for k, v in severity_examples.items() if v},
        "confidence": "OBSERVED" if reviews_list else "UNKNOWN",
        "research_limitations": [
            "Platform APIs cap review retrieval to recent accessible batches rather than all historical reviews.",
            "Sentiment/keyword classification reflects observed sample only.",
        ],
    }


def resolve_pkg_id(pos_pkg: str, intel_path: str) -> str:
    if pos_pkg and not pos_pkg.startswith("-"):
        m = re.search(r"id=([a-zA-Z0-9._]+)", pos_pkg)
        return m.group(1) if m else pos_pkg.strip()
    for cand in [intel_path, "docs/game_identity_report.json", "/dev/shm/private_studio_vault/resolved_job.json", "docs/resolved_job.json"]:
        if cand and Path(cand).exists():
            try:
                d = json.loads(Path(cand).read_text(encoding="utf-8"))
                pkg = d.get("package_id") or d.get("identity", {}).get("package_id", {}).get("value") or d.get("ref_link", "")
                if pkg and pkg != "N/A":
                    m = re.search(r"id=([a-zA-Z0-9._]+)", str(pkg))
                    return m.group(1) if m else str(pkg).strip()
            except Exception:
                pass
    return ""


def fetch_and_analyze(pkg_id: str) -> Dict[str, Any]:
    if not pkg_id:
        return classify_reviews([], "No package ID supplied (Clean-Room Original Mode)")
    try:
        from google_play_scraper import Sort, reviews
        revs, _ = reviews(pkg_id, lang="en", country="us", sort=Sort.NEWEST, count=100)
        return classify_reviews(revs, f"Google Play Store US recent sample (n={len(revs)})")
    except Exception as exc:
        return classify_reviews([], f"Offline/unavailable in current environment ({exc})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("pos_pkg", nargs="?", default="")
    parser.add_argument("--intel", default="docs/game_identity_report.json")
    parser.add_argument("--out", default="docs/review_intelligence_report.json")
    args, _ = parser.parse_known_args()

    pkg = resolve_pkg_id(args.pos_pkg, args.intel)
    res = fetch_and_analyze(pkg)
    Path("docs").mkdir(parents=True, exist_ok=True)
    Path("docs/review_intelligence_report.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    if args.out and args.out != "docs/review_intelligence_report.json":
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))
