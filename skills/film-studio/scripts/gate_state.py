#!/usr/bin/env python3
"""Manage sha256 stage gates, VND spend ledger, idempotency keys, and reroll caps."""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

GATE_FILES: dict[str, tuple[str, ...]] = {
    "script": ("script.md",),
    "vision": ("script.md", "treatment.md"),
    "shots": ("script.md", "treatment.md", "bible.json", "shots.json", "models.json"),
    "canary": ("script.md", "treatment.md", "bible.json", "shots.json", "models.json"),
}
MAX_REROLLS = 2
ACTIVE_SUBMIT_STATES = ("pending", "created", "timeout_reconcile")
VALID_KINDS = ("video", "image", "voice", "plate")
VALID_RESULT_STATES = ("succeeded", "failed", "cancelled", "timeout_reconcile")
HEX_RE = re.compile(r"^[0-9a-fA-F]+$")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_prod(film_dir: Path) -> tuple[Path, dict]:
    prod_path = film_dir.resolve() / "production.json"
    if not prod_path.is_file():
        raise FileNotFoundError(f"missing {prod_path}; run new_film.py first")
    prod = json.loads(prod_path.read_text(encoding="utf-8"))
    schema_version = prod.get("schema_version") if isinstance(prod, dict) else None
    if type(schema_version) is not int or schema_version != 2:
        raise ValueError(
            f"unsupported production.json schema_version={schema_version!r}; "
            "expected schema_version 2; start a new film directory with new_film.py"
        )
    return prod_path, prod


def _target_file_mode(path: Path) -> int:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        umask = os.umask(0o077)
        os.umask(umask)
        return 0o644 & ~umask


def save_prod(prod_path: Path, prod: dict) -> None:
    mode = _target_file_mode(prod_path)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=prod_path.parent,
            prefix=f".{prod_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = Path(fh.name)
            fh.write(json.dumps(prod, indent=2) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, prod_path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


@contextmanager
def production_lock(film_dir: Path) -> Iterator[None]:
    film_root = film_dir.resolve()
    if not film_root.is_dir():
        raise FileNotFoundError(f"missing {film_root / 'production.json'}; run new_film.py first")
    lock_path = film_root / ".production.lock"
    with open(lock_path, "a+b") as fh:
        if os.name == "nt":
            while True:
                fh.seek(0)
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EDEADLK, errno.EACCES):
                        raise
            try:
                yield
            finally:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _normalize_req_id(raw_id: str) -> str | None:
    req_id = raw_id.strip()
    if not req_id or any(ch.isspace() for ch in req_id):
        return None
    return req_id


def _latest_submit(submits: list[dict], req_id: str) -> dict | None:
    for rec in reversed(submits):
        if rec.get("id") == req_id:
            return rec
    return None


def cmd_approve(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    with production_lock(film_dir):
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
        print(
            json.dumps(msg, indent=2) if args.as_json else f"gate {args.gate} OPEN: not yet approved",
            file=sys.stderr if not args.as_json else sys.stdout,
        )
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


def cmd_confirm_estimate(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    with production_lock(film_dir):
        prod_path, prod = load_prod(film_dir)

        if args.total_vnd <= 0:
            print("error: --total-vnd must be a positive integer", file=sys.stderr)
            return 2

        ceiling = prod.get("budget_ceiling_vnd")
        if ceiling is not None and args.total_vnd > int(ceiling):
            print(
                f"error: confirmed estimate ({args.total_vnd} VND) exceeds budget_ceiling_vnd ({ceiling} VND)",
                file=sys.stderr,
            )
            return 45

        prod["confirmed_estimate_vnd"] = args.total_vnd
        save_prod(prod_path, prod)
    out = {"confirmed_estimate_vnd": args.total_vnd, "budget_ceiling_vnd": ceiling}
    print(json.dumps(out, indent=2) if args.as_json else f"confirmed estimate {args.total_vnd} VND")
    return 0


def cmd_log_submit(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    with production_lock(film_dir):
        prod_path, prod = load_prod(film_dir)

        req_id = _normalize_req_id(args.req_id)
        if req_id is None:
            print("error: --id must be non-empty and contain no whitespace", file=sys.stderr)
            return 2
        if not HEX_RE.fullmatch(args.request_hash):
            print("error: --request-hash must be a non-empty hex string", file=sys.stderr)
            return 2
        if args.quoted_vnd < 0:
            print("error: --quoted-vnd must be non-negative", file=sys.stderr)
            return 2

        film_uid = str(prod.get("film_uid") or "").strip()
        if not film_uid:
            print("error: production.json missing film_uid", file=sys.stderr)
            return 1

        submits: list[dict] = prod.get("submits") or []
        id_submits = [rec for rec in submits if rec.get("id") == req_id]

        for rec in id_submits:
            state = rec.get("state")
            if state in ACTIVE_SUBMIT_STATES:
                print(
                    f"error: request {req_id} already has an active submit in state '{state}'; "
                    "resolve it before submitting again",
                    file=sys.stderr,
                )
                return 2

        succeeded_count = sum(1 for rec in id_submits if rec.get("state") == "succeeded")
        if succeeded_count >= MAX_REROLLS:
            print(
                f"error: reroll cap ({MAX_REROLLS}) reached for request {req_id}; "
                "restage or edit beat instead of retrying",
                file=sys.stderr,
            )
            return 2

        spent = int(prod.get("spent_vnd", 0))
        open_pending = sum(int(rec.get("quoted_vnd", 0)) for rec in submits if rec.get("state") == "pending")
        projected = spent + open_pending + args.quoted_vnd

        ceiling = prod.get("budget_ceiling_vnd")
        if ceiling is not None and projected > int(ceiling):
            print(
                f"error: submit quote ({args.quoted_vnd} VND) plus spent ({spent} VND) and open pending "
                f"({open_pending} VND) exceeds budget_ceiling_vnd ({ceiling} VND)",
                file=sys.stderr,
            )
            return 45

        confirmed = prod.get("confirmed_estimate_vnd")
        if prod.get("mode") == "autonomous" and confirmed is None:
            print(
                "error: autonomous mode requires confirmed_estimate_vnd; run gate_state.py confirm-estimate first",
                file=sys.stderr,
            )
            return 45
        if confirmed is not None and projected > int(confirmed):
            print(
                f"error: submit quote ({args.quoted_vnd} VND) plus spent ({spent} VND) and open pending "
                f"({open_pending} VND) exceeds confirmed_estimate_vnd ({confirmed} VND); "
                "a new human confirmation via confirm-estimate is needed",
                file=sys.stderr,
            )
            return 45

        attempt = len(id_submits)
        idempotency_key = f"{film_uid}-{req_id}-{args.request_hash[:12]}-a{attempt}"
        record = {
            "id": req_id,
            "kind": args.kind,
            "attempt": attempt,
            "request_hash": args.request_hash,
            "idempotency_key": idempotency_key,
            "quoted_vnd": args.quoted_vnd,
            "charged_vnd": 0,
            "state": "pending",
            "generation_id": "",
            "refunded": False,
            "submitted_at": now_utc(),
        }
        prod.setdefault("submits", []).append(record)
        save_prod(prod_path, prod)
    print(json.dumps(record, indent=2) if args.as_json else idempotency_key)
    return 0


def cmd_record_create(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    with production_lock(film_dir):
        prod_path, prod = load_prod(film_dir)

        req_id = _normalize_req_id(args.req_id)
        if req_id is None:
            print("error: --id must be non-empty and contain no whitespace", file=sys.stderr)
            return 2
        if args.cost_vnd < 0:
            print("error: --cost-vnd must be non-negative", file=sys.stderr)
            return 2
        gen_id = args.generation_id.strip()
        if not gen_id:
            print("error: --generation-id must be non-empty", file=sys.stderr)
            return 2

        submits: list[dict] = prod.get("submits") or []
        target_rec = _latest_submit(submits, req_id)
        if target_rec is None:
            print(f"error: no submit found for id {req_id}", file=sys.stderr)
            return 1
        if target_rec.get("state") != "pending":
            print(
                f"error: latest submit for id {req_id} is in state '{target_rec.get('state')}', expected 'pending'",
                file=sys.stderr,
            )
            return 1

        target_rec["state"] = "created"
        target_rec["charged_vnd"] = args.cost_vnd
        target_rec["generation_id"] = gen_id
        target_rec["updated_at"] = now_utc()
        prod["spent_vnd"] = int(prod.get("spent_vnd", 0)) + args.cost_vnd

        save_prod(prod_path, prod)
        out = {
            "id": req_id,
            "state": "created",
            "generation_id": gen_id,
            "charged_vnd": args.cost_vnd,
            "spent_vnd": prod["spent_vnd"],
            "idempotency_key": target_rec.get("idempotency_key", ""),
        }
    print(
        json.dumps(out, indent=2)
        if args.as_json
        else f"recorded create for {req_id} (generation_id={gen_id}, cost_vnd={args.cost_vnd}, spent_vnd={out['spent_vnd']})"
    )
    return 0


def cmd_record_result(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    with production_lock(film_dir):
        prod_path, prod = load_prod(film_dir)

        req_id = _normalize_req_id(args.req_id)
        if req_id is None:
            print("error: --id must be non-empty and contain no whitespace", file=sys.stderr)
            return 2

        submits: list[dict] = prod.get("submits") or []
        target_rec = _latest_submit(submits, req_id)
        if target_rec is None:
            print(f"error: no submit found for id {req_id}", file=sys.stderr)
            return 1

        prev_state = target_rec.get("state")
        if prev_state not in ("created", "timeout_reconcile", "pending"):
            print(
                f"error: latest submit for id {req_id} is in final state '{prev_state}'; "
                "cannot record another result",
                file=sys.stderr,
            )
            return 1

        if args.refunded and args.state in ("timeout_reconcile", "succeeded"):
            print(
                f"error: --refunded is only allowed with failed or cancelled state, not '{args.state}'",
                file=sys.stderr,
            )
            return 2

        if prev_state == "pending":
            target_rec["charged_vnd"] = 0

        if args.refunded:
            refund_amount = int(target_rec.get("charged_vnd", 0))
            prod["spent_vnd"] = int(prod.get("spent_vnd", 0)) - refund_amount
            target_rec["charged_vnd"] = 0
            target_rec["refunded"] = True

        target_rec["state"] = args.state
        target_rec["updated_at"] = now_utc()
        if args.generation_id:
            target_rec["generation_id"] = args.generation_id
        if args.output_path:
            target_rec["output_path"] = args.output_path
        if args.note:
            target_rec["note"] = args.note

        if args.qa_status != "unset":
            prod.setdefault("qa_verdicts", {})[req_id] = {
                "status": args.qa_status,
                "updated_at": now_utc(),
                "note": args.note,
            }

        succeeded_count = sum(1 for rec in submits if rec.get("id") == req_id and rec.get("state") == "succeeded")
        prod.setdefault("rerolls", {})[req_id] = succeeded_count

        save_prod(prod_path, prod)
        out = {
            "id": req_id,
            "state": args.state,
            "charged_vnd": target_rec["charged_vnd"],
            "refunded": bool(target_rec.get("refunded", False)),
            "spent_vnd": prod["spent_vnd"],
            "rerolls": succeeded_count,
        }
    print(
        json.dumps(out, indent=2)
        if args.as_json
        else f"recorded {args.state} for {req_id} (spent_vnd={out['spent_vnd']})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Manage film-studio gates and VND ledger.")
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

    pe = sub.add_parser("confirm-estimate")
    pe.add_argument("film_dir", type=Path)
    pe.add_argument("--total-vnd", type=int, required=True)
    pe.add_argument("--json", action="store_true", dest="as_json")
    pe.set_defaults(func=cmd_confirm_estimate)

    pl = sub.add_parser("log-submit")
    pl.add_argument("film_dir", type=Path)
    pl.add_argument("--id", dest="req_id", required=True)
    pl.add_argument("--kind", choices=VALID_KINDS, required=True)
    pl.add_argument("--request-hash", required=True)
    pl.add_argument("--quoted-vnd", type=int, required=True)
    pl.add_argument("--json", action="store_true", dest="as_json")
    pl.set_defaults(func=cmd_log_submit)

    pcr = sub.add_parser("record-create")
    pcr.add_argument("film_dir", type=Path)
    pcr.add_argument("--id", dest="req_id", required=True)
    pcr.add_argument("--cost-vnd", type=int, required=True)
    pcr.add_argument("--generation-id", required=True)
    pcr.add_argument("--json", action="store_true", dest="as_json")
    pcr.set_defaults(func=cmd_record_create)

    pr = sub.add_parser("record-result")
    pr.add_argument("film_dir", type=Path)
    pr.add_argument("--id", dest="req_id", required=True)
    pr.add_argument("--state", choices=VALID_RESULT_STATES, required=True)
    pr.add_argument("--refunded", action="store_true")
    pr.add_argument("--generation-id", default="")
    pr.add_argument("--output-path", default="")
    pr.add_argument("--qa-status", choices=("unset", "pass", "fail"), default="unset")
    pr.add_argument("--note", default="")
    pr.add_argument("--json", action="store_true", dest="as_json")
    pr.set_defaults(func=cmd_record_result)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
