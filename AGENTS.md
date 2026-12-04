# AGENTS.md

Engineering rules for contributors and coding agents working on the `film-studio` plugin repository. To direct and produce a film with this plugin, load `skills/film-studio/SKILL.md` instead.

## Overview

`film-studio` is a multi-harness Agent Skills plugin for Antigravity CLI and IDE, Claude Code, Codex, and Pi. It orchestrates end-to-end AI filmmaking on Google Flow (`gflow` MCP server and CLI) across Script Breakdown, Directorial Vision, World and Cast Design, Cinematic Language and Shot Selection, 8-slot prompt compilation, gated or `--max-credits` autonomous generation, temporal QA, and assembly.

## Repository Layout

```text
plugin.json, .claude-plugin/, .codex-plugin/, package.json   multi-harness manifests (version-synced)
mcp_config.json, .mcp.json                                   root gflow MCP server configurations
skills/film-studio/SKILL.md                                  7-stage studio orchestrator skill
skills/film-studio/references/                               directorial-vision, world-and-cast, cinematic-language, assembly-and-review
skills/film-studio/scripts/                                  stdlib Python compiler, gate ledger, project scaffold, review board
skills/gflow-cli/, skills/video-production/                  checksummed MIT upstream skills from ffroliva/gflow-cli
agents/                                                      Claude Code role sub-agents (source for Antigravity and Codex copies)
commands/                                                    Claude Code /film-studio:<name> slash commands
convert-agents.py                                            generates Antigravity .md and Codex .toml agents from agents/*.md
install-agy-ide.py                                           stages and installs the Antigravity plugin bundle with mcp_config.json
tests/                                                       offline CI and local verification checks
```

## Invariants

- Do not edit files inside `skills/gflow-cli/` or `skills/video-production/` except during an intentional upstream sync recorded in `THIRD_PARTY_NOTICES.md` and `bash tests/check-bundled.sh --update`. `tests/check-bundled.sh` enforces SHA-256 parity.
- Keep `skills/film-studio/scripts/*.py` on Python 3.11+ standard library only with zero external package dependencies.
- Keep version numbers identical across `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, and `package.json`.
- Keep `mcp_config.json` and `.mcp.json` running `gflow mcp run` without `--no-spend`; studio project workflows enforce foreground CLI execution in `skills/film-studio/SKILL.md`.
- Root `agents/*.md` files hold only `name`, `description`, and `model: inherit` in frontmatter, contain no `'''` sequences, and never invoke `gflow`. Root `agents/*.md` is staged for Antigravity via `install-agy-ide.py --stage`.
- Do not recreate `.agents/` at the repository root; workspace overrides duplicate plugin skills and MCP servers.

## Verification Checks

Run all four checks from the repository root before claiming completion:

```bash
python3 tests/spec-check.py
bash tests/check-bundled.sh
python3 tests/compile-test.py
python3 tests/agent-and-install-test.py
```
