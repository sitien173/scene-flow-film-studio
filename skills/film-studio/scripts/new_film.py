#!/usr/bin/env python3
"""Scaffold a new film-studio project directory and initialize production.json."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SUBDIRS = ("plates", "build/prompts", "clips", "qa", "final", "review")
VALID_ASPECTS = ("16:9", "9:16")
VALID_LANES = ("A", "B", "unknown")
VALID_AUDIO = ("native_dialogue", "voiceover_post", "silent_strip")
VALID_CAPTIONS = ("none", "burned_in", "sidecar_srt")
VALID_MODES = ("gated", "autonomous")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Create a film-studio project workspace.")
    p.add_argument("film_dir", type=Path, help="Target directory for the film project.")
    p.add_argument("--title", required=True, help="Human-readable film title.")
    p.add_argument("--aspect", choices=VALID_ASPECTS, default="16:9")
    p.add_argument("--lane", choices=VALID_LANES, default="unknown")
    p.add_argument("--project-id", default="", help="Google Flow project UUID.")
    p.add_argument("--audio-mode", choices=VALID_AUDIO, default="native_dialogue")
    p.add_argument("--captions", choices=VALID_CAPTIONS, default="none")
    p.add_argument("--mode", choices=VALID_MODES, default="gated")
    p.add_argument("--max-credits", type=int, default=None, help="Total film credit ceiling.")
    p.add_argument("--brief", default="", help="Initial creative brief text.")
    p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mode == "autonomous" and (args.max_credits is None or args.max_credits <= 0):
        print(
            "error: --mode autonomous requires an explicit positive --max-credits ceiling",
            file=sys.stderr,
        )
        return 2
    if args.max_credits is not None and args.max_credits <= 0:
        print("error: --max-credits must be greater than zero", file=sys.stderr)
        return 2

    film_dir = args.film_dir.resolve()
    slug = re.sub(r"[^a-z0-9-]+", "-", film_dir.name.lower()).strip("-") or "film"
    for rel in SUBDIRS:
        (film_dir / rel).mkdir(parents=True, exist_ok=True)

    brief_path = film_dir / "brief.md"
    if not brief_path.exists():
        brief_body = args.brief.strip() or "Describe the dramatic premise, tone, target runtime, and audience."
        brief_path.write_text(
            f"# {args.title}\n\n"
            f"- Aspect: `{args.aspect}`\n"
            f"- Audio mode: `{args.audio_mode}`\n"
            f"- Captions: `{args.captions}`\n"
            f"- Execution mode: `{args.mode}`\n\n"
            f"## Creative Brief\n\n{brief_body}\n",
            encoding="utf-8",
        )

    prod_path = film_dir / "production.json"
    if prod_path.exists():
        prod = json.loads(prod_path.read_text(encoding="utf-8"))
    else:
        prod = {
            "slug": slug,
            "title": args.title,
            "aspect": args.aspect,
            "lane": args.lane,
            "project_id": args.project_id,
            "audio_mode": args.audio_mode,
            "captions": args.captions,
            "mode": args.mode,
            "credit_ceiling": args.max_credits,
            "credits_spent": 0,
            "gates": {},
            "compiled_hashes": {},
            "submits": [],
            "media_ids": {},
            "rerolls": {},
            "qa_verdicts": {},
        }
        prod_path.write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")

    if args.as_json:
        print(json.dumps({"film_dir": str(film_dir), "production": prod}, indent=2))
    else:
        print(f"initialized {film_dir} (mode={prod['mode']}, lane={prod['lane']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
