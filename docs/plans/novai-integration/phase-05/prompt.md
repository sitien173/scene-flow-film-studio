# Phase 5: Skill, references, agents, commands, and README for nov.ai

## Goal & Outcome
- Plan Goal: Replace the Google Flow `gflow` backend of the film-studio plugin with the nov.ai MCP server at `https://nov.ai.vn/api/mcp` and remove all bundled gflow-cli upstream content.
- Phase Outcome: All user-facing and agent-facing documentation describes the nov.ai pipeline. No file in `skills/film-studio`, `agents`, `commands`, or `README.md` mentions gflow, Google Flow, Lane A/B, character entities, `extend`, credits, `clip_qa.py`, or the upstream skills.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/novai-integration/phase-05/base`
- Normative sources, read all before writing:
  - `docs/plans/novai-integration/DESIGN.md` (whole file; it defines the stages, paid request flow, spend approval, error table, models.json contract, clip_check contract, voice policy, chain mode).
  - `docs/plans/novai-integration/spike.md` (MCP config per harness, model schema, constraints mapping, MCP tool names and documented inputs; the MCP tool input schemas are unverified, so docs must tell the agent to read each tool's schema from the harness before the first call).
  - The current scripts and their `--help`: `skills/film-studio/scripts/new_film.py`, `gate_state.py` (log-submit, record-create, record-result, confirm-estimate, approve, check), `compile_film.py` (writes build/requests.json, build/model_constraints.json, build/prompts/, --json output incl. rebill and defaulted_params), `media_index.py` (add, get, invalidate), `clip_check.py` (dir mode, --final, --strip; 11 keys), `build_review.py`. Run each with `--help` and document the real flags only.
- Current docs to rewrite: `skills/film-studio/SKILL.md`, `skills/film-studio/references/{directorial-vision,world-and-cast,cinematic-language,assembly-and-review}.md`, `agents/{script-breakdown,director,cinematographer,qa-reviewer}.md`, `commands/{assemble,design,direct,new,qa,run,script,shoot,shots}.md`, `README.md`. Keep the creative content (dramatic thesis, lighting states, 180-degree axis, shot scales, camera moves, prompt slot structure, temporal defect classes) where it is engine-independent.

## Required content
- SKILL.md frontmatter: `name: film-studio`, a `description` (<= 1024 chars) that names nov.ai and the 7 stages. Body documents "Stage 0" through "Stage 6" (spec-check requires each literal), the standalone `agents/` fallback (spec-check requires the text `agents/`), and:
  - MCP server `novai` with tools `list_models`, `get_model`, `estimate_price`, `upload_media`, `create_generation`, `get_generation`, `wait_generation`, `list_generations`, `get_balance`, `stitch_videos`. Tool name prefixes differ by harness. Read each tool's input schema before first use.
  - Stage 0: `get_balance`, choose models, `get_model` per model with pinned `server_id`, write `<film>/models.json` in the exact shape that compile_film.py reads (defaults.video, defaults.image, defaults.voice; models.<id>.model, server_id, version_hash, raw), then `new_film.py`.
  - The paid request flow from DESIGN.md exactly (8 steps), with the real gate_state and media_index commands, `strict: true`, the idempotency key from log-submit, the 20-minute total wait limit per request, immediate download, refunds, and `timeout_reconcile` -> `list_generations`, never a blind resubmit.
  - Stage 3 plates as paid requests through the same ledger (ids like `plate-<name>`, kind `plate`).
  - Spend approval in autonomous mode: show total quote, `--max-vnd` ceiling, and `get_balance`; a human confirms; then `gate_state.py confirm-estimate`; a reroll above the confirmed estimate stops for a new confirmation.
  - Rules: never call nov.ai tools inside a sub-agent; never run two paid calls at once; never ask for or print the API key; never upload sensitive personal data as reference media.
  - The error table from DESIGN.md.
  - Voice policy: `voiceover_post` default with a nov.ai voice model; `native_dialogue` allowed with identical voice descriptors and a drift warning; `silent_strip`.
  - Modes `t2v`, `r2v`, `i2v`, `composited_i2v`, `chain` (chain = ffmpeg last frame of the `chain_from` clip, then i2v). No `extend`.
  - Before Stage 5, call `get_model` again; a changed `version_hash` means capture again, which reopens Gate 3.
  - Stage 6: `clip_check.py`, local ffmpeg assembly (`-r 24 -fps_mode cfr`, QSV/VAAPI if available, libx264 fallback), `clip_check.py <final> --final`, `build_review.py`; `stitch_videos` only for a preview cut or when ffmpeg is missing.
- References: first-party text only. Do not read, copy, or paraphrase files under `skills/gflow-cli/` or `skills/video-production/`, and do not link to them.
- Agents: frontmatter keys exactly `name`, `description`, `model: inherit`; no `'''` anywhere; each agent says it never calls nov.ai tools. `qa-reviewer` reads `<film>/clips/clip_check.json` and `<id>_1fps.png` strips (4 columns, row-major, cell k = second k) and checks lip sync by eye.
- Commands: keep each file's frontmatter keys `description` and `argument-hint`. `commands/run.md` documents `--max-vnd`.
- README.md: what the plugin does; requirements (Python 3.11+, ffmpeg and ffprobe, a nov.ai account and API key); set `NOVAI_API_KEY` in the shell environment; per-harness config exactly as in spike.md section 1 (Claude Code and Codex share `.mcp.json` with `headers` plus `bearer_token_env_var`; Antigravity `mcp_config.json` with `serverUrl` and `headers`, Antigravity 1.4.0 or later); OAuth 2.1 alternative where the harness supports it; costs are in VND and a paid service bills the account; projects from version 0.1.0 (`schema_version` 1) are not supported.
- tests/spec-check.py: remove the `omni-1.2`/`veo-lite` check; replace the `--max-credits` check with `--max-vnd`; add `media_index.py` and `clip_check.py` to EXPECTED_SCRIPTS; add a check that SKILL.md mentions `create_generation` and `models.json`. Leave EXPECTED_SKILLS and check_mcp unchanged in this phase (Phase 6 changes them).

## Invariants & Boundaries
- Preserve: agent frontmatter invariant; command frontmatter; scripts unchanged.
- Out of Scope: `.mcp.json`, `mcp_config.json`, manifests, `AGENTS.md`, `THIRD_PARTY_NOTICES.md`, `install-agy-ide.py`, deletion of upstream folders (Phase 6). Do not edit any script under `skills/film-studio/scripts/`.

## Files
Allowed:
- `skills/film-studio/SKILL.md`, `skills/film-studio/references/directorial-vision.md`, `skills/film-studio/references/world-and-cast.md`, `skills/film-studio/references/cinematic-language.md`, `skills/film-studio/references/assembly-and-review.md`
- `agents/script-breakdown.md`, `agents/director.md`, `agents/cinematographer.md`, `agents/qa-reviewer.md`
- `commands/assemble.md`, `commands/design.md`, `commands/direct.md`, `commands/new.md`, `commands/qa.md`, `commands/run.md`, `commands/script.md`, `commands/shoot.md`, `commands/shots.md`
- `README.md`, `tests/spec-check.py`

Worker-owned phase records: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-05/notes.md`, `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-05/journal.md`

Read-only / Forbidden: `PLAN.md`, `DESIGN.md`, `spike.md`, `.handover.md`, `prompt.md`, scripts, fixtures, other phases, secrets. No network.

## Tasks
- task-1: RED: update `tests/spec-check.py` as above and confirm it fails on the current docs.
- task-2: GREEN: rewrite SKILL.md and the 4 references.
- task-3: rewrite the 4 agents, the 9 commands, and README.md.

## Done When
- `grep -rn -i 'gflow\|google flow\|lane [ab]\|omni-1.2\|veo-lite\|clip_qa\|motion_face\|credit\|video-production\|gflow-cli' skills/film-studio agents commands README.md` prints nothing.
- `grep -rnw 'extend' skills/film-studio agents commands README.md` prints nothing except a sentence that says `extend` is not supported, if any.
- SKILL.md and reference links resolve (spec-check).
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/clip-check-test.py`
  - `python3 tests/spec-check.py`
  - `bash tests/check-bundled.sh`
  - `python3 tests/compile-test.py`
  - `python3 tests/agent-and-install-test.py`

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`; write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-05/`. Leave Coordinator skills and Refract job submission to the Coordinator. Do not commit, stage, reset, or stash.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-05/journal.md`, then return that block and the matching status line from `erp.md`.
