#!/usr/bin/env python3
"""Scaffold a new film-studio project directory and initialize schema 2 production.json."""
from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
import tempfile
import uuid
from pathlib import Path

SUBDIRS = ("plates", "build/prompts", "clips", "qa", "final", "review")
VALID_ASPECTS = ("16:9", "9:16")
VALID_AUDIO = ("native_dialogue", "voiceover_post", "silent_strip")
VALID_CAPTIONS = ("none", "burned_in", "sidecar_srt")
VALID_MODES = ("gated", "autonomous")


def _target_file_mode(path: Path) -> int:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        umask = os.umask(0o077)
        os.umask(umask)
        return 0o644 & ~umask


def write_json_atomic(path: Path, payload: dict) -> None:
    mode = _target_file_mode(path)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = Path(fh.name)
            fh.write(json.dumps(payload, indent=2) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Create a film-studio project workspace.")
    p.add_argument("film_dir", type=Path, help="Target directory for the film project.")
    p.add_argument("--title", required=True, help="Human-readable film title.")
    p.add_argument("--aspect", choices=VALID_ASPECTS, default="16:9")
    p.add_argument("--audio-mode", choices=VALID_AUDIO, default="voiceover_post")
    p.add_argument("--captions", choices=VALID_CAPTIONS, default="none")
    p.add_argument("--mode", choices=VALID_MODES, default="gated")
    p.add_argument("--max-vnd", type=int, default=None, help="Total film budget ceiling in VND.")
    p.add_argument("--brief", default="", help="Initial creative brief text.")
    p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mode == "autonomous" and (args.max_vnd is None or args.max_vnd <= 0):
        print(
            "error: --mode autonomous requires an explicit positive --max-vnd ceiling",
            file=sys.stderr,
        )
        return 2
    if args.max_vnd is not None and args.max_vnd <= 0:
        print("error: --max-vnd must be greater than zero", file=sys.stderr)
        return 2

    film_dir = args.film_dir.resolve()
    prod_path = film_dir / "production.json"
    if prod_path.exists():
        try:
            prod = json.loads(prod_path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            detail = " ".join(str(exc).splitlines())
            print(f"error: invalid production.json at {prod_path}: {detail}", file=sys.stderr)
            return 1
        schema_version = prod.get("schema_version") if isinstance(prod, dict) else None
        if type(schema_version) is not int or schema_version != 2:
            print(
                f"error: unsupported production.json schema_version={schema_version!r}; "
                "expected schema_version 2; start a new film directory with new_film.py",
                file=sys.stderr,
            )
            return 1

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

    if not prod_path.exists():
        prod = {
            "schema_version": 2,
            "film_uid": uuid.uuid4().hex,
            "slug": slug,
            "title": args.title,
            "aspect": args.aspect,
            "audio_mode": args.audio_mode,
            "captions": args.captions,
            "mode": args.mode,
            "budget_ceiling_vnd": args.max_vnd,
            "spent_vnd": 0,
            "confirmed_estimate_vnd": None,
            "gates": {},
            "compiled_hashes": {},
            "submits": [],
            "rerolls": {},
            "qa_verdicts": {},
        }
        write_json_atomic(prod_path, prod)

    if args.as_json:
        print(json.dumps({"film_dir": str(film_dir), "production": prod}, indent=2))
    else:
        print(f"initialized {film_dir} (mode={prod['mode']}, budget_ceiling_vnd={prod['budget_ceiling_vnd']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
