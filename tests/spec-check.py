#!/usr/bin/env python3
"""Validate film-studio manifests, MCP configs, skills, links, agents, and commands."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_SKILLS = {"film-studio"}
EXPECTED_MCP_JSON = {
    "mcpServers": {
        "novai": {
            "type": "http",
            "url": "https://nov.ai.vn/api/mcp",
            "headers": {"Authorization": "Bearer ${NOVAI_API_KEY}"},
            "bearer_token_env_var": "NOVAI_API_KEY",
        }
    }
}
EXPECTED_MCP_CONFIG_JSON = {
    "mcpServers": {
        "novai": {
            "serverUrl": "https://nov.ai.vn/api/mcp",
            "headers": {"Authorization": "Bearer ${NOVAI_API_KEY}"},
        }
    }
}
LEGACY_TOKEN = "g" + "flow"
NOVAI_KEY_PATTERN = r"cmsnt_[A-Za-z0-9]{8,}"
EXPECTED_REFS = {
    "directorial-vision.md",
    "world-and-cast.md",
    "cinematic-language.md",
    "assembly-and-review.md",
}
EXPECTED_SCRIPTS = {
    "new_film.py",
    "gate_state.py",
    "compile_film.py",
    "media_index.py",
    "clip_check.py",
    "build_review.py",
}
EXPECTED_AGENTS = {
    "script-breakdown.md",
    "director.md",
    "cinematographer.md",
    "qa-reviewer.md",
}
EXPECTED_COMMANDS = {
    "new.md",
    "script.md",
    "direct.md",
    "design.md",
    "shots.md",
    "shoot.md",
    "qa.md",
    "assemble.md",
    "run.md",
}

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#?\s]+)(?:#[^)\s]*)?\)")


def check(cond: bool, label: str, errors: list[str]) -> None:
    if cond:
        print(f"OK  {label}")
    else:
        print(f"BAD {label}")
        errors.append(label)


def load_json(rel: str, errors: list[str]) -> dict | None:
    path = ROOT / rel
    if not path.is_file():
        check(False, f"exists {rel}", errors)
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        check(False, f"json {rel}: {exc}", errors)
        return None


def check_manifests(errors: list[str]) -> None:
    p_agy = load_json("plugin.json", errors)
    p_cc = load_json(".claude-plugin/plugin.json", errors)
    p_mkt = load_json(".claude-plugin/marketplace.json", errors)
    p_cx = load_json(".codex-plugin/plugin.json", errors)
    pkg = load_json("package.json", errors)
    if not all([p_agy, p_cc, p_mkt, p_cx, pkg]):
        return

    versions = {
        "plugin.json": p_agy.get("version"),
        ".claude-plugin/plugin.json": p_cc.get("version"),
        ".claude-plugin/marketplace.json": (p_mkt.get("plugins") or [{}])[0].get("version"),
        ".codex-plugin/plugin.json": p_cx.get("version"),
        "package.json": pkg.get("version"),
    }
    names = {
        "plugin.json": p_agy.get("name"),
        ".claude-plugin/plugin.json": p_cc.get("name"),
        ".claude-plugin/marketplace.json": (p_mkt.get("plugins") or [{}])[0].get("name"),
        ".codex-plugin/plugin.json": p_cx.get("name"),
        "package.json": pkg.get("name"),
    }
    check(all(n == "film-studio" for n in names.values()), f"manifest names == film-studio ({names})", errors)
    ver_set = set(versions.values())
    check(len(ver_set) == 1 and bool(next(iter(ver_set))), f"manifest version parity ({versions})", errors)
    descriptions = {
        "plugin.json": p_agy.get("description"),
        ".claude-plugin/plugin.json": p_cc.get("description"),
        ".claude-plugin/marketplace.json": (p_mkt.get("plugins") or [{}])[0].get("description"),
        ".codex-plugin/plugin.json": p_cx.get("description"),
        "package.json": pkg.get("description"),
    }
    desc_set = set(descriptions.values())
    check(len(desc_set) == 1 and bool(next(iter(desc_set))), "manifest description parity", errors)
    for rel_entry in pkg.get("files") or []:
        check((ROOT / rel_entry).exists(), f"package.json files entry exists: {rel_entry}", errors)
    check(p_cx.get("skills") == "./skills/", ".codex-plugin skills == ./skills/", errors)
    check(p_cx.get("mcpServers") == "./.mcp.json", ".codex-plugin mcpServers == ./.mcp.json", errors)


def check_mcp(errors: list[str]) -> None:
    m1 = load_json("mcp_config.json", errors)
    m2 = load_json(".mcp.json", errors)
    if not (m1 and m2):
        return
    check(
        m1 == EXPECTED_MCP_CONFIG_JSON,
        "mcp_config.json matches nov.ai MCP config using NOVAI_API_KEY",
        errors,
    )
    check(
        m2 == EXPECTED_MCP_JSON,
        ".mcp.json matches nov.ai MCP config using NOVAI_API_KEY",
        errors,
    )
    novai_entry = (m2.get("mcpServers") or {}).get("novai")
    has_both_auth_fields = (
        isinstance(novai_entry, dict)
        and "headers" in novai_entry
        and "bearer_token_env_var" in novai_entry
    )
    check(
        has_both_auth_fields,
        ".mcp.json novai entry declares both headers and bearer_token_env_var",
        errors,
    )
    if shutil.which("git") is None:
        print("SKIP git unavailable; skipping .mcp.json git check-ignore")
    else:
        ign = subprocess.run(["git", "check-ignore", "-q", ".mcp.json"], cwd=ROOT)
        check(ign.returncode != 0, ".mcp.json is not git-ignored", errors)


def check_tracked_hygiene(errors: list[str]) -> None:
    if shutil.which("git") is None:
        print("SKIP git unavailable; skipping tracked-file grep checks")
        return
    in_repo = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if in_repo.returncode != 0:
        print("SKIP not inside a git work tree; skipping tracked-file grep checks")
        return

    legacy = subprocess.run(
        ["git", "grep", "-n", "-i", LEGACY_TOKEN, "--", ".", ":!docs/plans"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    legacy_ok = legacy.returncode == 1 and not legacy.stdout.strip()
    legacy_detail = ""
    if not legacy_ok:
        match_count = len([line for line in legacy.stdout.splitlines() if line.strip()])
        legacy_detail = f" ({match_count} match(es), rc={legacy.returncode})"
    check(
        legacy_ok,
        f"no tracked file outside docs/plans/ contains {LEGACY_TOKEN}{legacy_detail}",
        errors,
    )

    secrets = subprocess.run(
        ["git", "grep", "-l", "-E", NOVAI_KEY_PATTERN, "--", ".", ":!docs/plans"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    secrets_ok = secrets.returncode == 1 and not secrets.stdout.strip()
    secrets_detail = ""
    if not secrets_ok:
        matched_files = [line.strip() for line in secrets.stdout.splitlines() if line.strip()]
        secrets_detail = f" ({matched_files}, rc={secrets.returncode})"
    check(
        secrets_ok,
        f"no tracked file outside docs/plans/ matches {NOVAI_KEY_PATTERN}{secrets_detail}",
        errors,
    )


def check_skills(errors: list[str]) -> None:
    skill_files = sorted((ROOT / "skills").glob("*/SKILL.md")) if (ROOT / "skills").is_dir() else []
    found_names = {p.parent.name for p in skill_files}
    check(found_names == EXPECTED_SKILLS, f"skills set == {sorted(EXPECTED_SKILLS)}", errors)

    for p in skill_files:
        raw = p.read_text(encoding="utf-8")
        parts = raw.split("---", 2)
        fm = yaml.safe_load(parts[1]) if len(parts) >= 3 and raw.startswith("---") else {}
        d = p.parent.name
        ok = (
            isinstance(fm, dict)
            and fm.get("name") == d
            and bool(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", d))
            and len(d) <= 64
            and isinstance(fm.get("description"), str)
            and 0 < len(fm["description"]) <= 1024
        )
        check(ok, f"frontmatter skills/{d}/SKILL.md", errors)

    fs_dir = ROOT / "skills" / "film-studio"
    refs_dir = fs_dir / "references"
    scripts_dir = fs_dir / "scripts"
    found_refs = {p.name for p in refs_dir.glob("*.md")} if refs_dir.is_dir() else set()
    found_scripts = {p.name for p in scripts_dir.glob("*.py")} if scripts_dir.is_dir() else set()
    check(EXPECTED_REFS.issubset(found_refs), f"film-studio references present ({sorted(EXPECTED_REFS)})", errors)
    check(EXPECTED_SCRIPTS.issubset(found_scripts), f"film-studio scripts present ({sorted(EXPECTED_SCRIPTS)})", errors)

    fs_skill = fs_dir / "SKILL.md"
    if fs_skill.is_file():
        text = fs_skill.read_text(encoding="utf-8")
        for stage in range(7):
            check(f"Stage {stage}" in text, f"film-studio/SKILL.md documents Stage {stage}", errors)
        check(
            "create_generation" in text and "models.json" in text,
            "film-studio/SKILL.md documents create_generation and models.json",
            errors,
        )
        check("agents/" in text, "film-studio/SKILL.md documents standalone agents/ fallback", errors)

    md_docs = [fs_skill] + sorted(refs_dir.glob("*.md")) if refs_dir.is_dir() else ([fs_skill] if fs_skill.is_file() else [])
    for doc in md_docs:
        if not doc.is_file():
            continue
        body = doc.read_text(encoding="utf-8")
        for target in LINK_RE.findall(body):
            if target.startswith(("http://", "https://", "mailto:", "file://")):
                continue
            resolved = (doc.parent / target).resolve()
            check(resolved.exists(), f"link in {doc.relative_to(ROOT)} -> {target}", errors)


def check_agents_and_commands(errors: list[str]) -> None:
    agents_dir = ROOT / "agents"
    found_agents = {p.name for p in agents_dir.glob("*.md")} if agents_dir.is_dir() else set()
    check(found_agents == EXPECTED_AGENTS, f"agents/*.md == {sorted(EXPECTED_AGENTS)}", errors)
    for name in sorted(found_agents):
        p = agents_dir / name
        text = p.read_text(encoding="utf-8")
        has_fm = text.startswith("---\n") and "\n---\n" in text
        check(has_fm, f"agent frontmatter delimiter {name}", errors)
        if not has_fm:
            continue
        head, _, body = text[len("---\n") :].partition("\n---\n")
        meta = yaml.safe_load(head) or {}
        ok = (
            set(meta.keys()) == {"name", "description", "model"}
            and meta.get("name") == p.stem
            and isinstance(meta.get("description"), str)
            and len(meta["description"]) > 0
            and meta.get("model") == "inherit"
            and "'''" not in body
        )
        check(ok, f"agent contract {name}", errors)

    cmds_dir = ROOT / "commands"
    found_cmds = {p.name for p in cmds_dir.glob("*.md")} if cmds_dir.is_dir() else set()
    check(found_cmds == EXPECTED_COMMANDS, f"commands/*.md == {sorted(EXPECTED_COMMANDS)}", errors)
    for cname in sorted(found_cmds):
        cp = cmds_dir / cname
        ctext = cp.read_text(encoding="utf-8")
        has_cfm = ctext.startswith("---\n") and "\n---\n" in ctext
        if has_cfm:
            chead, _, _ = ctext[len("---\n") :].partition("\n---\n")
            try:
                cmeta = yaml.safe_load(chead) or {}
                ok_cmd = (
                    isinstance(cmeta.get("description"), str)
                    and len(cmeta["description"]) > 0
                    and isinstance(cmeta.get("argument-hint"), str)
                )
                check(ok_cmd, f"command yaml {cname}", errors)
            except yaml.YAMLError as exc:
                check(False, f"command yaml {cname}: {exc}", errors)
        else:
            check(False, f"command frontmatter {cname}", errors)
    run_cmd = cmds_dir / "run.md"
    if run_cmd.is_file():
        check("--max-vnd" in run_cmd.read_text(encoding="utf-8"), "commands/run.md requires --max-vnd", errors)


def main() -> int:
    errors: list[str] = []
    check(not (ROOT / ".agents").exists(), ".agents workspace override absent", errors)
    check_manifests(errors)
    check_mcp(errors)
    check_skills(errors)
    check_agents_and_commands(errors)
    check_tracked_hygiene(errors)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
