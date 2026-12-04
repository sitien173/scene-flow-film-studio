#!/usr/bin/env python3
"""Stage and install film-studio into the Antigravity plugin folder from this clone.

  python3 install-agy-ide.py                      ~/.gemini/config/plugins/film-studio
  python3 install-agy-ide.py --project DIR        DIR/.agents/plugins/film-studio
  python3 install-agy-ide.py --uninstall [--project DIR]
  python3 install-agy-ide.py --stage DIR          copies the staged plugin into DIR for agy plugin install

A folder is replaced or removed only when it carries the marker this script writes.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
MARKER = ".film-studio-agy-ide.json"
OWNER = "film-studio"
# plugin.json is copied separately, last, so an interrupted stage never registers an incomplete plugin.
ALLOWLIST = [
    "skills",
    "mcp_config.json",
    "LICENSE",
    "LICENSE-gflow-cli",
    "THIRD_PARTY_NOTICES.md",
    "README.md",
]
IGNORE_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db"}


class Refused(Exception):
    pass


def is_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    if os.name == "nt":
        try:
            return bool(os.lstat(path).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except FileNotFoundError:
            return False
    return False


def has_marker(folder: Path) -> bool:
    marker = folder / MARKER
    if marker.is_symlink() or not marker.is_file():
        return False
    try:
        return json.loads(marker.read_text(encoding="utf-8")).get("owner") == OWNER
    except (OSError, ValueError, AttributeError):
        return False


def ignore(_dirpath: str, names: list[str]) -> set[str]:
    return {n for n in names if n in IGNORE_NAMES or n.endswith(".pyc")}


def _clear_readonly(func, path: str, _) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove(folder: Path) -> None:
    (folder / "plugin.json").unlink(missing_ok=True)
    if sys.version_info >= (3, 12):
        shutil.rmtree(folder, onexc=_clear_readonly)
    else:
        shutil.rmtree(folder, onerror=_clear_readonly)


def clear_leftover(folder: Path) -> None:
    if not os.path.lexists(folder):
        return
    if is_link(folder) or not has_marker(folder):
        raise Refused(f"{folder} exists without a {OWNER} marker; remove it by hand")
    remove(folder)


def check_destination(dst: Path) -> None:
    if is_link(dst):
        raise Refused(f"{dst} is a link")
    if dst.exists() and not has_marker(dst):
        raise Refused(f"{dst} has no {OWNER} marker; it was not installed by this script")


def stage(folder: Path) -> None:
    """Copy plugin assets into folder with converted Antigravity agents and mcp_config.json."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in ALLOWLIST:
        src_item = SRC / name
        if src_item.is_dir():
            shutil.copytree(src_item, folder / name, ignore=ignore)
        else:
            shutil.copy2(src_item, folder / name)
    subprocess.run(
        [sys.executable, str(SRC / "convert-agents.py"), "agy", str(folder / "agents")],
        check=True,
    )
    shutil.copy2(SRC / "plugin.json", folder / "plugin.json")


def install(dst: Path) -> str:
    if SRC == dst or dst in SRC.parents:
        raise Refused(f"source {SRC} is inside {dst}")
    check_destination(dst)
    staging = dst.with_name(dst.name + ".staging")
    old = dst.with_name(dst.name + ".old")
    clear_leftover(staging)
    clear_leftover(old)

    existed = dst.exists()
    staging.mkdir(parents=True)
    (staging / MARKER).write_text(json.dumps({"owner": OWNER}) + "\n", encoding="utf-8")
    stage(staging)

    if existed:
        dst.rename(old)
    try:
        staging.rename(dst)
    except OSError:
        if existed:
            old.rename(dst)
        raise
    if existed:
        remove(old)
    return f"{'updated' if existed else 'installed'} {dst}"


def uninstall(dst: Path) -> str:
    check_destination(dst)
    if not dst.exists():
        return "not installed"
    old = dst.with_name(dst.name + ".old")
    clear_leftover(old)
    dst.rename(old)
    remove(old)
    return f"removed {dst}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install film-studio for Antigravity CLI and IDE.")
    parser.add_argument("--project", metavar="DIR", help="install into DIR/.agents/plugins instead of ~/.gemini/config/plugins")
    parser.add_argument("--uninstall", action="store_true", help="remove an install created by this script")
    parser.add_argument("--stage", metavar="DIR", help="stage the converted plugin into DIR for agy plugin install")
    args = parser.parse_args(argv)

    if args.project is not None:
        parent = Path(args.project).resolve() / ".agents" / "plugins"
    else:
        parent = (Path.home() / ".gemini" / "config" / "plugins").resolve()
    dst = parent / OWNER

    try:
        if args.stage is not None:
            stage(Path(args.stage).resolve())
            return 0
        print(uninstall(dst) if args.uninstall else install(dst))
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError:
        return 1
    except OSError as exc:
        print(f"error: {exc}; close Antigravity and rerun if it is open", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
