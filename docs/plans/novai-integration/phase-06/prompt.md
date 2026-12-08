# Phase 6: Remove upstream content and switch MCP config to nov.ai

## Goal & Outcome
- Plan Goal: Replace the Google Flow `gflow` backend of the film-studio plugin with the nov.ai MCP server and remove all bundled gflow-cli upstream content.
- Phase Outcome: The repository bundles no gflow content, both MCP configs point to nov.ai with the API key from `NOVAI_API_KEY`, all 5 manifests are version `0.2.0`, and no tracked file outside `docs/plans/` contains the string `gflow` (case-insensitive).

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/novai-integration/phase-06/base`
- Prior State: Phases 2 to 5 replaced all scripts and docs. Remaining gflow content: `skills/gflow-cli/`, `skills/video-production/`, `LICENSE-gflow-cli`, `tests/check-bundled.sh`, `tests/bundled.sha256`, `.mcp.json` and `mcp_config.json` (`gflow mcp run`), descriptions in `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `package.json` (also a `gflow` keyword and `LICENSE-gflow-cli` in `files`), `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `install-agy-ide.py` (`ALLOWLIST` has `LICENSE-gflow-cli`), `tests/spec-check.py` (`EXPECTED_SKILLS`, `check_mcp`), `tests/agent-and-install-test.py` (expects upstream paths; a comment about gflow directives).
- Normative: `docs/plans/novai-integration/spike.md` section 1 and `docs/plans/novai-integration/DESIGN.md` section "Migration".

## Required end state
1. Delete with `git rm -r`: `skills/gflow-cli/`, `skills/video-production/`, `LICENSE-gflow-cli`, `tests/check-bundled.sh`, `tests/bundled.sha256`.
2. `.mcp.json` exactly:
```json
{
  "mcpServers": {
    "novai": {
      "type": "http",
      "url": "https://nov.ai.vn/api/mcp",
      "headers": { "Authorization": "Bearer ${NOVAI_API_KEY}" },
      "bearer_token_env_var": "NOVAI_API_KEY"
    }
  }
}
```
3. `mcp_config.json` exactly:
```json
{
  "mcpServers": {
    "novai": {
      "serverUrl": "https://nov.ai.vn/api/mcp",
      "headers": { "Authorization": "Bearer ${NOVAI_API_KEY}" }
    }
  }
}
```
4. Manifests: version `0.2.0` in `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (plugin entry), `.codex-plugin/plugin.json`, `package.json`. One identical description in all of them: "Direct and produce multi-shot AI films with the nov.ai MCP server: script breakdown, directorial vision, world and cast design, cinematic shot selection, VND spend gates, QA, and assembly." Remove the `gflow` keyword in package.json (add `novai`), and remove `LICENSE-gflow-cli` from `files`. Keep `.codex-plugin/plugin.json` `"mcpServers": "./.mcp.json"`.
5. `THIRD_PARTY_NOTICES.md`: states that the repository bundles no third-party content and that `LICENSE` (Apache License 2.0) covers all content. Do not mention gflow.
6. `install-agy-ide.py`: remove `LICENSE-gflow-cli` from `ALLOWLIST`; no other behavior change.
7. `AGENTS.md` (project instructions for coding agents; keep its structure and style; plain controlled English):
   - Overview: nov.ai MCP server (`https://nov.ai.vn/api/mcp`), per-request generation with a VND ledger.
   - Repository Layout: drop the upstream skills line; describe `.mcp.json`, `mcp_config.json` as nov.ai MCP configs; list `skills/film-studio/scripts/` as stdlib Python compiler, VND ledger, media index, clip check, project scaffold, review board; add `tests/fixtures/novai/`.
   - Invariants: remove the upstream-folder rule and the `gflow mcp run` rule. Add: no literal API key in any MCP config; `.mcp.json` and `mcp_config.json` read the key only from `NOVAI_API_KEY` as in spike.md; root `agents/*.md` never call nov.ai tools (replace "never invoke gflow"); keep the stdlib, version-sync, agents frontmatter, and `.agents/` rules.
   - Verification Checks: exactly `python3 tests/spec-check.py`, `python3 tests/compile-test.py`, `python3 tests/clip-check-test.py`, `python3 tests/agent-and-install-test.py`.
8. `tests/spec-check.py`: `EXPECTED_SKILLS = {"film-studio"}`; `check_mcp` asserts `.mcp.json` and `mcp_config.json` equal the exact objects above (so a literal key fails), and asserts `.mcp.json` has both `headers` and `bearer_token_env_var`; a new check that `git grep -n -i gflow -- . ':!docs/plans'` finds nothing (skip with a printed note if git is unavailable); a check that no tracked file outside `docs/plans/` matches the regex `cmsnt_[A-Za-z0-9]{8,}`.
9. `tests/agent-and-install-test.py`: drop upstream paths and `LICENSE-gflow-cli` from expectations; assert the staged `mcp_config.json` equals the exact object above; reword the gflow comment to nov.ai tools.

## Invariants & Boundaries
- Preserve: `docs/plans/film-studio-plugin/` unchanged; scripts, skill docs, agents, commands, README unchanged except where a gflow string forces an edit (there should be none).
- No literal key anywhere. No network.

## Files
Allowed:
- Delete: `skills/gflow-cli/`, `skills/video-production/`, `LICENSE-gflow-cli`, `tests/check-bundled.sh`, `tests/bundled.sha256`
- Modify: `.mcp.json`, `mcp_config.json`, `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `package.json`, `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `install-agy-ide.py`, `tests/spec-check.py`, `tests/agent-and-install-test.py`

Worker-owned phase records: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-06/notes.md`, `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-06/journal.md`

Read-only / Forbidden: `PLAN.md`, `DESIGN.md`, `spike.md`, `.handover.md`, `prompt.md`, other phases, `docs/plans/film-studio-plugin/`, secrets.

## Tasks
- task-1: RED: update `tests/spec-check.py` and `tests/agent-and-install-test.py`; confirm they fail on the current tree.
- task-2: GREEN: delete the upstream files; switch configs, installer, and package files.
- task-3: manifests version and description, `THIRD_PARTY_NOTICES.md`, `AGENTS.md`.

## Done When
- `git grep -n -i gflow -- . ':!docs/plans'` prints nothing.
- `python3 install-agy-ide.py --stage <tmpdir>` exits 0 (use a fresh temp dir).
- All 5 manifests report version `0.2.0`.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`
  - `python3 tests/compile-test.py`
  - `python3 tests/clip-check-test.py`
  - `python3 tests/agent-and-install-test.py`
  - `! git grep -n -i gflow -- . ':!docs/plans'`

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`; write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-06/`. Leave Coordinator skills and Refract job submission to the Coordinator. Do not commit, stage, reset, or stash.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-06/journal.md`, then return that block and the matching status line from `erp.md`.
