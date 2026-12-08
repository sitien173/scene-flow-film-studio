# AGENTS.md

Engineering rules for contributors and coding agents working on the `film-studio` plugin repository. To direct and produce a film with this plugin, load `skills/film-studio/SKILL.md` instead.

## Overview

`film-studio` is a multi-harness Agent Skills plugin for Antigravity CLI and IDE, Claude Code, Codex, and Pi. It orchestrates end-to-end AI filmmaking on the nov.ai MCP server (`https://nov.ai.vn/api/mcp`) with per-request generation and a VND ledger across Script Breakdown, Directorial Vision, World and Cast Design, Cinematic Language and Shot Selection, 8-slot prompt compilation, gated or `--max-vnd` autonomous generation, temporal QA, and assembly.

## Repository Layout

```text
plugin.json, .claude-plugin/, .codex-plugin/, package.json   multi-harness manifests (version-synced)
mcp_config.json, .mcp.json                                   root nov.ai MCP server configurations
skills/film-studio/SKILL.md                                  7-stage studio orchestrator skill
skills/film-studio/references/                               directorial-vision, world-and-cast, cinematic-language, assembly-and-review
skills/film-studio/scripts/                                  stdlib Python compiler, VND ledger, media index, clip check, project scaffold, review board
agents/                                                      Claude Code role sub-agents (source for Antigravity and Codex copies)
commands/                                                    Claude Code /film-studio:<name> slash commands
convert-agents.py                                            generates Antigravity .md and Codex .toml agents from agents/*.md
install-agy-ide.py                                           stages and installs the Antigravity plugin bundle with mcp_config.json
tests/                                                       offline CI and local verification checks
tests/fixtures/novai/                                        offline nov.ai model catalog fixtures for compiler tests
```

## Invariants

- Keep `skills/film-studio/scripts/*.py` on Python 3.11+ standard library only with zero external package dependencies.
- Keep version numbers identical across `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, and `package.json`.
- Put no literal API key in any MCP config. `.mcp.json` and `mcp_config.json` read the key only from `NOVAI_API_KEY`: `.mcp.json` sets `headers` to `Bearer ${NOVAI_API_KEY}` and `bearer_token_env_var` to `NOVAI_API_KEY`, and `mcp_config.json` sets `headers` to `Bearer ${NOVAI_API_KEY}`.
- Root `agents/*.md` files hold only `name`, `description`, and `model: inherit` in frontmatter, contain no `'''` sequences, and never call nov.ai tools. Root `agents/*.md` is staged for Antigravity via `install-agy-ide.py --stage`.
- Do not recreate `.agents/` at the repository root; workspace overrides duplicate plugin skills and MCP servers.

## Verification Checks

Run all four checks from the repository root before claiming completion:

```bash
python3 tests/spec-check.py
python3 tests/compile-test.py
python3 tests/clip-check-test.py
python3 tests/agent-and-install-test.py
```
