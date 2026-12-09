#!/usr/bin/env python3
"""Index local film media files by content SHA-256 to their nov.ai HTTPS upload URLs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_schema_version(film_dir: Path) -> dict:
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
    return prod


def resolve_film_path(film_dir: Path, rel_path: str) -> tuple[Path, str]:
    cleaned = rel_path.strip()
    if not cleaned:
        raise ValueError("--path must be non-empty")
    p = Path(cleaned)
    if p.is_absolute():
        raise ValueError(f"path '{rel_path}' must be relative to the film directory")
    if ".." in p.parts:
        raise ValueError(f"path '{rel_path}' must not traverse parent directories ('..')")
    film_root = film_dir.resolve()
    resolved = (film_root / p).resolve()
    if not resolved.is_relative_to(film_root) or resolved == film_root:
        raise ValueError(f"path '{rel_path}' resolves outside the film directory")
    return resolved, resolved.relative_to(film_root).as_posix()


def validate_https_url(url: str) -> str:
    if not url or any(ch.isspace() for ch in url):
        raise ValueError(f"url must be a valid https:// URL without whitespace, got {url!r}")
    parsed = urlparse(url)
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("url must not include userinfo (username or password)")
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"url must use https:// with a host, got {url!r}")
    return url


def load_media_index(film_dir: Path) -> tuple[Path, dict]:
    media_path = film_dir.resolve() / "media.json"
    if media_path.is_file():
        doc = json.loads(media_path.read_text(encoding="utf-8"))
        if not isinstance(doc, dict):
            raise ValueError(f"invalid {media_path}: expected JSON object")
        if not isinstance(doc.get("files"), dict):
            doc["files"] = {}
        return media_path, doc
    return media_path, {"files": {}}


def _target_file_mode(path: Path) -> int:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        umask = os.umask(0o077)
        os.umask(umask)
        return 0o644 & ~umask


def save_media_index(media_path: Path, doc: dict) -> None:
    mode = _target_file_mode(media_path)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=media_path.parent,
            prefix=f".{media_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = Path(fh.name)
            fh.write(json.dumps(doc, indent=2) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, media_path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def cmd_add(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    validate_schema_version(film_dir)
    resolved, norm_rel = resolve_film_path(film_dir, args.path)
    url = validate_https_url(args.url)
    if not resolved.is_file():
        print(f"error: file does not exist: {norm_rel}", file=sys.stderr)
        return 1

    digest = sha256_file(resolved)
    media_path, doc = load_media_index(film_dir)
    entry = {
        "path": norm_rel,
        "url": url,
        "uploaded_at": now_utc(),
    }
    doc.setdefault("files", {})[digest] = entry
    save_media_index(media_path, doc)

    out = {"sha256": digest, **entry}
    print(json.dumps(out, indent=2) if args.as_json else f"indexed {norm_rel} ({digest[:12]}) -> {url}")
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    validate_schema_version(film_dir)
    resolved, norm_rel = resolve_film_path(film_dir, args.path)
    if not resolved.is_file():
        print(f"error: file does not exist: {norm_rel}", file=sys.stderr)
        return 1

    digest = sha256_file(resolved)
    _, doc = load_media_index(film_dir)
    entry = doc.get("files", {}).get(digest)
    if not isinstance(entry, dict) or not entry.get("url"):
        if args.as_json:
            print(
                json.dumps(
                    {
                        "hit": False,
                        "path": norm_rel,
                        "sha256": digest,
                        "reason": "no media.json entry for current file sha256",
                    },
                    indent=2,
                )
            )
        else:
            print(f"media cache miss: no entry for {norm_rel} (sha256={digest})", file=sys.stderr)
        return 3

    out = {
        "sha256": digest,
        "path": entry.get("path", norm_rel),
        "url": entry["url"],
        "uploaded_at": entry.get("uploaded_at", ""),
    }
    print(json.dumps(out, indent=2) if args.as_json else entry["url"])
    return 0


def cmd_invalidate(args: argparse.Namespace) -> int:
    film_dir = args.film_dir.resolve()
    validate_schema_version(film_dir)
    resolved, norm_rel = resolve_film_path(film_dir, args.path)
    current_digest = sha256_file(resolved) if resolved.is_file() else None

    media_path, doc = load_media_index(film_dir)
    files: dict[str, dict] = doc.setdefault("files", {})
    to_remove = [
        key
        for key, entry in files.items()
        if key == current_digest or (isinstance(entry, dict) and entry.get("path") == norm_rel)
    ]
    for key in to_remove:
        del files[key]
    if to_remove or media_path.exists():
        save_media_index(media_path, doc)

    out = {"path": norm_rel, "removed": to_remove}
    print(json.dumps(out, indent=2) if args.as_json else f"invalidated {norm_rel} ({len(to_remove)} removed)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Manage local-SHA-256 to nov.ai URL media index.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("add")
    pa.add_argument("film_dir", type=Path)
    pa.add_argument("--path", required=True)
    pa.add_argument("--url", required=True)
    pa.add_argument("--json", action="store_true", dest="as_json")
    pa.set_defaults(func=cmd_add)

    pg = sub.add_parser("get")
    pg.add_argument("film_dir", type=Path)
    pg.add_argument("--path", required=True)
    pg.add_argument("--json", action="store_true", dest="as_json")
    pg.set_defaults(func=cmd_get)

    pi = sub.add_parser("invalidate")
    pi.add_argument("film_dir", type=Path)
    pi.add_argument("--path", required=True)
    pi.add_argument("--json", action="store_true", dest="as_json")
    pi.set_defaults(func=cmd_invalidate)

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
