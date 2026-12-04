#!/usr/bin/env python3
"""Manage sha256 stage gates, pre-submit logs, reroll caps, and credit ceilings."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

GATE_FILES: dict[str, tuple[str, ...]] = {
    "script": ("script.md",),
    "vision": ("script.md", "treatment.md"),
    "shots": ("script.md", "treatment.md", "bible.json", "shots.json"),
    "canary": ("script.md", "treatment.md", "bible.json", "shots.json"),
}
MAX_REROLLS = 2


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_prod(film_dir: Path) -> tuple[Path, dict]:
    prod_path = film_dir.resolve() / "production.json"
    if not prod_path.is_file():
        raise FileNotFoundError(f"missing {prod_path}; run new_film.py first")
    return prod_path, json.loads(prod_path.read_text(encoding="utf-8"))


def save_prod(prod_path: Path, prod: dict) -> None:
    prod_path.write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")


def cmd_approve(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    prod_path, prod = load_prod(film_dir)
    hashes: dict[str, str] = {}
    for rel in GATE_FILES[args.gate]:
        target = film_dir / rel
        if not target.is_file():
            print(f"error: cannot approve gate '{args.gate}': missing {rel}", file=sys.stderr)
            return 1
        hashes[rel] = sha256_file(target)

    if args.gate == "canary":
        passed = [s for s, v in prod.get("qa_verdicts", {}).items() if v.get("status") == "pass"]
        if not passed:
            print("error: cannot approve gate 'canary' without at least one QA-passed shot", file=sys.stderr)
            return 1

    prod.setdefault("gates", {})[args.gate] = {
        "files": hashes,
        "approved_at": now_utc(),
    }
    save_prod(prod_path, prod)
    out = {"gate": args.gate, "status": "approved", "files": hashes}
    print(json.dumps(out, indent=2) if args.as_json else f"approved gate {args.gate}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    _, prod = load_prod(film_dir)
    entry = prod.get("gates", {}).get(args.gate)
    if not entry:
        msg = {"gate": args.gate, "status": "open", "reason": "not yet approved"}
        print(json.dumps(msg, indent=2) if args.as_json else f"gate {args.gate} OPEN: not yet approved", file=sys.stderr if not args.as_json else sys.stdout)
        return 1

    stale: list[str] = []
    for rel, expected in entry.get("files", {}).items():
        target = film_dir / rel
        if not target.is_file() or sha256_file(target) != expected:
            stale.append(rel)

    if stale:
        msg = {"gate": args.gate, "status": "open", "stale_files": stale}
        if args.as_json:
            print(json.dumps(msg, indent=2))
        else:
            print(f"gate {args.gate} OPEN: modified {', '.join(stale)}", file=sys.stderr)
        return 1

    out = {"gate": args.gate, "status": "approved"}
    print(json.dumps(out, indent=2) if args.as_json else f"gate {args.gate} OK")
    return 0


def cmd_log_submit(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    prod_path, prod = load_prod(film_dir)

    rerolls = int(prod.get("rerolls", {}).get(args.shot, 0))
    if rerolls >= MAX_REROLLS:
        print(
            f"error: reroll cap ({MAX_REROLLS}) reached for shot {args.shot}; restage or edit beat instead of retrying",
            file=sys.stderr,
        )
        return 2

    spent = int(prod.get("credits_spent", 0))
    ceiling = prod.get("credit_ceiling")
    if ceiling is not None and spent + args.quoted_credits > int(ceiling):
        print(
            f"error: submit quote ({args.quoted_credits}) exceeds remaining film credit ceiling "
            f"(spent={spent}, ceiling={ceiling})",
            file=sys.stderr,
        )
        return 45

    record = {
        "shot": args.shot,
        "command": args.command,
        "quoted_credits": args.quoted_credits,
        "charged_credits": 0,
        "state": "pending",
        "media_id": "",
        "submitted_at": now_utc(),
        "updated_at": now_utc(),
        "note": "",
    }
    prod.setdefault("submits", []).append(record)
    save_prod(prod_path, prod)
    print(json.dumps(record, indent=2) if args.as_json else f"logged pending submit for {args.shot}")
    return 0


def cmd_record_result(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    prod_path, prod = load_prod(film_dir)
    submits = prod.setdefault("submits", [])

    target_rec = None
    for rec in reversed(submits):
        if rec.get("shot") == args.shot:
            target_rec = rec
            break
    if target_rec is None:
        target_rec = {
            "shot": args.shot,
            "command": "",
            "quoted_credits": args.charged_credits,
            "submitted_at": now_utc(),
        }
        submits.append(target_rec)

    target_rec["state"] = args.state
    target_rec["charged_credits"] = args.charged_credits
    target_rec["updated_at"] = now_utc()
    if args.media_id:
        target_rec["media_id"] = args.media_id
        prod.setdefault("media_ids", {})[args.shot] = args.media_id
    if args.note:
        target_rec["note"] = args.note

    prod["credits_spent"] = int(prod.get("credits_spent", 0)) + args.charged_credits

    if args.qa_status != "unset":
        prod.setdefault("qa_verdicts", {})[args.shot] = {
            "status": args.qa_status,
            "updated_at": now_utc(),
            "note": args.note,
        }

    if args.state == "failed" or args.qa_status == "fail":
        rerolls = prod.setdefault("rerolls", {})
        rerolls[args.shot] = int(rerolls.get(args.shot, 0)) + 1

    save_prod(prod_path, prod)
    out = {
        "shot": args.shot,
        "state": args.state,
        "credits_spent": prod["credits_spent"],
        "rerolls": prod.get("rerolls", {}).get(args.shot, 0),
    }
    print(json.dumps(out, indent=2) if args.as_json else f"recorded {args.state} for {args.shot}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Manage film-studio gates and credit ledger.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("approve")
    pa.add_argument("film_dir", type=Path)
    pa.add_argument("--gate", choices=tuple(GATE_FILES.keys()), required=True)
    pa.add_argument("--json", action="store_true", dest="as_json")
    pa.set_defaults(func=cmd_approve)

    pc = sub.add_parser("check")
    pc.add_argument("film_dir", type=Path)
    pc.add_argument("--gate", choices=tuple(GATE_FILES.keys()), required=True)
    pc.add_argument("--json", action="store_true", dest="as_json")
    pc.set_defaults(func=cmd_check)

    pl = sub.add_parser("log-submit")
    pl.add_argument("film_dir", type=Path)
    pl.add_argument("--shot", required=True)
    pl.add_argument("--command", required=True)
    pl.add_argument("--quoted-credits", type=int, required=True)
    pl.add_argument("--json", action="store_true", dest="as_json")
    pl.set_defaults(func=cmd_log_submit)

    pr = sub.add_parser("record-result")
    pr.add_argument("film_dir", type=Path)
    pr.add_argument("--shot", required=True)
    pr.add_argument("--state", choices=("succeeded", "failed", "timeout_reconcile", "refused"), required=True)
    pr.add_argument("--media-id", default="")
    pr.add_argument("--charged-credits", type=int, default=0)
    pr.add_argument("--qa-status", choices=("unset", "pass", "fail"), default="unset")
    pr.add_argument("--note", default="")
    pr.add_argument("--json", action="store_true", dest="as_json")
    pr.set_defaults(func=cmd_record_result)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
