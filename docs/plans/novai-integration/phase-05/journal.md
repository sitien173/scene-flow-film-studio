<!-- refract-shared-version: 4.1.4 -->

# Phase 5 Journal: Skill, references, agents, commands, and README for nov.ai

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/novai-integration/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: a1767c6b-91d7-4d42-9907-67794234e561; fix 3e8dd9a4-1dea-455b-a8a5-461380a7ae8d
- Review Job: 4c96330f-922c-43f1-9440-fbc2830e909d
- Started: 2026-12-08T18:16:47+07:00
- Finished: 2026-12-08T18:28:32+07:00

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 5
- Started: 2026-12-08T18:16:47+07:00
- Finished: 2026-12-08T18:28:32+07:00
- Plan dir: docs/plans/novai-integration
## SUMMARY
Rewrote `skills/film-studio/SKILL.md`, all four reference modules, all four agents, all nine commands, `README.md`, and `tests/spec-check.py` for the nov.ai MCP pipeline with zero legacy backend terms remaining in phase scope.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| modified | `tests/spec-check.py` | Added `media_index.py` and `clip_check.py` to `EXPECTED_SCRIPTS`, checked `create_generation` and `models.json` in `SKILL.md`, and switched `commands/run.md` check to `--max-vnd` |
| modified | `skills/film-studio/SKILL.md` | Rewrote 7-stage studio orchestrator for nov.ai MCP tools, `models.json`, 8-step VND paid request flow, spend confirmation, error table, voice policy, shot modes, and `clip_check.py` + `ffmpeg` Stage 6 |
| modified | `skills/film-studio/references/directorial-vision.md` | Updated duration guidance to pinned `models.json` and acoustic strategy to `voiceover_post` default plus `native_dialogue` drift warning |
| modified | `skills/film-studio/references/world-and-cast.md` | Rewrote Stage 3 plate generation as paid nov.ai ledger calls, `media_index.py` indexing, turnaround plates, anchor-chained locations, prop sheets, and `bible.json` layout |
| modified | `skills/film-studio/references/cinematic-language.md` | Updated shot mode routing (`t2v`, `r2v`, `i2v`, `composited_i2v`, `chain`), `ffmpeg` chain frame extraction, `models.json` validation, `shots.json` schema, and `build/requests.json` outputs |
| modified | `skills/film-studio/references/assembly-and-review.md` | Rewrote Stage 5/6 QA for `clip_check.py` (11 keys, `--final`, `--strip`), 7-class 1 fps strip + visual lip-sync review, local `ffmpeg` CFR concat assembly, `stitch_videos` fallback, and `build_review.py` |
| modified | `agents/script-breakdown.md` | Updated Stage 1 agent for nov.ai constraints (`models.json`, `voiceover_post`/`native_dialogue`/`silent_strip`, no nov.ai tool calls) |
| modified | `agents/director.md` | Updated Stage 2 agent for nov.ai voice strategy, `models.json`, and `native_dialogue` drift warning (no nov.ai tool calls) |
| modified | `agents/cinematographer.md` | Updated Stage 4 agent for nov.ai mode routing and `models.json` validation via `compile_film.py --check-only` (no nov.ai tool calls) |
| modified | `agents/qa-reviewer.md` | Updated QA agent to read `clips/clip_check.json` and 4-column `<id>_1fps.png` strips and check lip sync by eye (no nov.ai tool calls) |
| modified | `commands/new.md` | Updated Stage 0 command for `get_balance`, `list_models`, `get_model`, `models.json`, and `new_film.py` (`--max-vnd`) |
| modified | `commands/script.md` | Aligned Stage 1 command with standalone `agents/script-breakdown.md` fallback |
| modified | `commands/direct.md` | Updated Stage 2 command for nov.ai voice strategy and `native_dialogue` drift warning |
| modified | `commands/design.md` | Updated Stage 3 command for sequential main-session paid plate generation, `media_index.py`, and VND ledger |
| modified | `commands/shots.md` | Updated Stage 4 command for nov.ai mode routing, `defaulted_params`, and `build/requests.json` compilation |
| modified | `commands/shoot.md` | Updated Stage 5 command for `get_model` drift check, spend confirmation, canary `clip_check.py` + `qa-reviewer`, sequential batch, and `timeout_reconcile` |
| modified | `commands/qa.md` | Updated QA command to invoke `clip_check.py` and `qa-reviewer` with visual lip-sync checks |
| modified | `commands/assemble.md` | Updated Stage 6 command for local `ffmpeg` CFR concat, `stitch_videos` fallback, `clip_check.py --final`, and `build_review.py` |
| modified | `commands/run.md` | Updated autonomous end-to-end command for mandatory `--max-vnd`, human `confirm-estimate`, and fail-fast VND ledger rules |
| modified | `README.md` | Rewrote README for nov.ai requirements, `NOVAI_API_KEY`, `.mcp.json` and Antigravity 1.4.0+ `mcp_config.json`, OAuth 2.1 alternative, VND billing, and `schema_version` 1 incompatibility |
| modified | `docs/plans/novai-integration/phase-05/notes.md` | Recorded Task 1, Task 2, and Task 3 decisions and RED to GREEN evidence |
| modified | `docs/plans/novai-integration/phase-05/journal.md` | Filled META and appended Implementation Response |
## NOTES
- `phase-05/notes.md` (`## Task 1`, `## Task 2`, `## Task 3`)
- Fresh checks: legacy-term `grep` 0 matches; `extend` grep 1 doc sentence stating `extend` is not supported (+ 1 read-only script line `compile_film.py:729`); `python3 tests/clip-check-test.py` 11/11 OK; `python3 tests/spec-check.py` 72/72 OK; `bash tests/check-bundled.sh` OK; `python3 tests/compile-test.py` 31/31 OK; `python3 tests/agent-and-install-test.py` 2/2 OK
## SPEC COMPLIANCE
- Meets Spec? YES: All docs in scope describe the nov.ai pipeline with verified script flags, zero legacy backend terms remain, all links resolve, and all 5 test suites pass fresh.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 5 (Fix 1)
- Started: 2026-12-08T18:32:17+07:00
- Finished: 2026-12-08T18:34:38+07:00
- Plan dir: docs/plans/novai-integration
## SUMMARY
Applied all five Phase 5 review fixes to `skills/film-studio/SKILL.md` and `README.md` with explicit source attributions, `models.json` constraints guidance, and unversioned `ffmpeg` requirements, and verified all checks pass.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| modified | `skills/film-studio/SKILL.md` | Attributed `wait_generation` 50-second timeout to `https://nov.ai.vn/api-docs/mcp`, cited `https://nov.ai.vn/api-docs` on server output file removal in Step 7, and added the `compile_film.py` constraints derivation sentence to Stage 0 `models.json` |
| modified | `README.md` | Replaced versioned `ffmpeg`/`ffprobe` requirement with unversioned `PATH` + `libass` wording and attributed Antigravity 1.4.0 or later to the Antigravity CLI CHANGELOG entry for 1.4.0 (tested with 1.5.26) |
| modified | `docs/plans/novai-integration/phase-05/notes.md` | Appended `## Fix 1` decisions and fresh check evidence |
| modified | `docs/plans/novai-integration/phase-05/journal.md` | Appended Fix 1 `# EXTERNAL RESPONSE` block under `## Implementation Response` |
## NOTES
- `phase-05/notes.md` (`## Fix 1`)
- Fresh checks: `python3 tests/clip-check-test.py` 11/11 OK; `python3 tests/spec-check.py` 72/72 OK; `bash tests/check-bundled.sh` OK; `python3 tests/compile-test.py` 31/31 OK; `python3 tests/agent-and-install-test.py` 2/2 OK; legacy-term `grep` 0 matches
## SPEC COMPLIANCE
- Meets Spec? YES: All five review findings are applied in `skills/film-studio/SKILL.md` and `README.md`, only allowed files were edited, all five test suites pass fresh, and the legacy-term grep prints nothing.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, `skills/film-studio/SKILL.md`, line 61: The text says `wait_generation` polls "up to ~50 s per call". I did not find this limit in DESIGN.md or in any script. Fix: remove the number, or cite the nov.ai source.
  - non-blocking, `skills/film-studio/SKILL.md`, Stage 0 step 4 (`models.json` block): DESIGN.md lists a `constraints` object per model. The SKILL block omits it. `compile_film.py:471` derives constraints from `raw` and never reads a stored `constraints` key, so the block is correct for the compiler. Fix: add one sentence saying the compiler derives constraints from `raw`, so authors do not add them.
  - non-blocking, `README.md`, Requirements section: "`ffmpeg` and `ffprobe` 5.0+ (with `libass` and `libfreetype`)" is not verified in this repository. Fix: cite a source, or state "not verified".
  - non-blocking, `README.md`, line 67: The Antigravity "1.4.0 or later" claim rests on CHANGELOG 1.4.0 in spike.md section 1. The spike tested only 1.5.26. Fix: keep the claim and cite the changelog.
  - non-blocking, `skills/film-studio/SKILL.md`, line 64 (step 7): "before URL expiry" assumes output URLs expire. Fix: soften the claim, or cite the nov.ai doc.
- Scope checked: `skills/film-studio/SKILL.md`, `skills/film-studio/references/*.md` (diffed, with a targeted grep for `stitch_videos`, version claims, and `wait_generation`), `agents/*.md`, `commands/*.md` (diff stat only, no line-level read), `README.md`, `tests/spec-check.py` (not read, only the Coordinator's pass result used). I also checked the script `--help` output, `gate_state.py`, `media_index.py`, `compile_film.py`, `clip_check.py`, DESIGN.md, and spike.md section 1.

I found no blocking defects.

**Facts**
- Every documented script flag and subcommand exists in the `--help` output:
  - `new_film.py`: `--title`, `--aspect`, `--audio-mode`, `--captions`, `--mode`, `--max-vnd`.
  - `gate_state.py`: `approve`, `check`, `confirm-estimate`, `log-submit`, `record-create`, `record-result`, with the documented flags.
  - `media_index.py`: `add`, `get`, `invalidate`, each with `--path` and `--url` where documented.
  - `compile_film.py`: `--json`, `--check-only`.
  - `clip_check.py`: `--final`.
  - `build_review.py`: `--json`.
- Exit codes match: `media_index.py get` returns `3` on a miss (line 161), and `log-submit` returns `45` (`gate_state.py` lines 209 to 288).
- `clip_check.py` writes `clips/clip_check.json` (line 582).
- The paid request flow in SKILL.md has the same 8 steps in the same order as DESIGN.md. It includes `strict: true`, the idempotency key format, the 20-minute limit with `timeout_reconcile`, and `--refunded`.
- The `models.json` block matches the keys `compile_film.py` reads: `defaults.video`, `defaults.image`, `defaults.voice`, and per entry `model`, `server_id`, `version_hash`, `raw`. It also matches the checks that `model` equals `raw.id`, that `server_id` equals `raw.server_id`, and that `server_id` is not `auto`.
- The spend approval rule matches DESIGN.md "Spend approval". It covers the total quote, the ceiling, `get_balance`, human confirmation, a re-ask when spend exceeds the confirmed estimate, and `gated` mode.
- The safety rules are all present:
  - No nov.ai calls in sub-agents.
  - One paid call at a time.
  - No request, read, or print of the API key.
  - No sensitive personal data, beneficiary data, or PHI as reference media.
  - No `server: auto`.
- All 4 agent files have frontmatter with only `name`, `description`, and `model: inherit`. Each has a `'''` count of 0, and each says never to call nov.ai tools.
- The README `.mcp.json` and `mcp_config.json` blocks match spike.md section 1 exactly.

**Inferences**
- The reference text looks first-party. I saw no copied upstream wording in the references diff, but I did not diff it against the deleted upstream files.

**Specification**
The change meets the Phase 5 specification, based on the checks above and the Coordinator's fresh results.

Coordinator decision: all 5 documentation findings were fixed in 3e8dd9a4. They are documentation fixes, so they close without re-review. Fresh checks: legacy grep exit 1; clip-check-test, spec-check, check-bundled, compile-test, and agent-and-install-test all exit 0.


## Review Result

- Spec Status: PASS
- Quality Status: PASS
- Debt: none

## Final Checkpoint

- Phase base ref: refs/plans/novai-integration/phase-05/base
- Phase implementation ref: refs/plans/novai-integration/phase-05/impl
- Plan commit ref: refs/plans/novai-integration/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
