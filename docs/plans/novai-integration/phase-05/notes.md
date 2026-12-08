<!-- refract-shared-version: 4.1.4 -->

# Phase 5 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Updated `tests/spec-check.py` to add `media_index.py` and `clip_check.py` to `EXPECTED_SCRIPTS`, replace the `omni-1.2`/`veo-lite` check with `create_generation` and `models.json` in `SKILL.md`, and replace `--max-credits` with `--max-vnd` in `commands/run.md`.
- Left `EXPECTED_SKILLS` and `check_mcp` unchanged for Phase 6 as specified.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/spec-check.py` -> exit 1 (`BAD film-studio/SKILL.md documents create_generation and models.json`; `BAD commands/run.md requires --max-vnd`)
  - GREEN: deferred to Task 2 and Task 3 (docs rewrite)
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Rewrote `skills/film-studio/SKILL.md` and all four references (`directorial-vision.md`, `world-and-cast.md`, `cinematic-language.md`, `assembly-and-review.md`) as first-party nov.ai documentation with no links or references to upstream bundled skills.
- Documented exact CLI flags verified from `--help` and script implementations (`new_film.py`, `gate_state.py`, `compile_film.py`, `media_index.py`, `clip_check.py`, `build_review.py`), including `<film>/build/requests.json`, `<film>/build/model_constraints.json`, and calling `gate_state.py record-result --state succeeded --qa-status pass|fail` once per video attempt after clip QA because `record-result` closes an attempt into a final state.
- Retained the single explicit note in `SKILL.md` that the `extend` mode is not supported.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- MCP tool parameter names remain unverified without a live `NOVAI_API_KEY`, so `SKILL.md` explicitly instructs agents to inspect each tool's input schema from the harness before the first call.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/spec-check.py` -> exit 1 (`BAD film-studio/SKILL.md documents create_generation and models.json`; `BAD commands/run.md requires --max-vnd`)
  - GREEN (Task 2 target): `python3 tests/spec-check.py` -> `OK film-studio/SKILL.md documents create_generation and models.json` and all 29 `skills/film-studio/` link checks `OK` (only `commands/run.md` remains for Task 3); `grep -rn -i 'gflow\|google flow\|lane [ab]\|omni-1.2\|veo-lite\|clip_qa\|motion_face\|credit\|video-production\|gflow-cli' skills/film-studio` -> empty output (0 matches)
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Rewrote all 4 agents (`agents/script-breakdown.md`, `agents/director.md`, `agents/cinematographer.md`, `agents/qa-reviewer.md`) preserving exact frontmatter (`name`, `description`, `model: inherit`), zero `'''` sequences, explicit no-nov.ai-tool-call rule, and `clip_check.json` + 1 fps strip + visual lip-sync QA protocol.
- Rewrote all 9 commands (`commands/new.md`, `script.md`, `direct.md`, `design.md`, `shots.md`, `shoot.md`, `qa.md`, `assemble.md`, `run.md`) preserving `description` and `argument-hint` frontmatter and switching `commands/run.md` to `--max-vnd` with mandatory human `confirm-estimate`.
- Rewrote `README.md` with nov.ai requirements, `NOVAI_API_KEY` setup, exact `.mcp.json` (Claude Code + Codex) and `mcp_config.json` (Antigravity 1.4.0+) configs from `spike.md`, OAuth 2.1 alternative, VND billing notice, and `schema_version` 1 incompatibility notice.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/spec-check.py` -> exit 1 (`BAD commands/run.md requires --max-vnd`)
  - GREEN: `python3 tests/spec-check.py` -> exit 0 (all 72 checks `OK`); legacy-term `grep` -> empty output (0 matches); `grep -rnw 'extend'` -> only read-only `compile_film.py:729` (`image_refs.extend(prop_refs)`) and the single explicit statement in `SKILL.md:83` that `extend` is not supported.
- Root cause (bugfix only): none

## Fix 1

### Decisions made
- `skills/film-studio/SKILL.md` (Step 6): kept `"up to 50 seconds per call"` for `wait_generation` and attributed it `"per the nov.ai MCP page https://nov.ai.vn/api-docs/mcp"`.
- `skills/film-studio/SKILL.md` (Step 7): replaced `"before URL expiry"` with `"Per the nov.ai API docs (https://nov.ai.vn/api-docs), output files on the server may be removed after some time, so download at once."`
- `skills/film-studio/SKILL.md` (Stage 0 `models.json` block): added one sentence stating `` `compile_film.py` derives constraints from `raw` into `build/model_constraints.json`, so do not add a `constraints` key to `models.json`. ``
- `README.md` (Requirements): replaced the versioned `ffmpeg` / `ffprobe` requirement with `` **`ffmpeg` and `ffprobe`** on `PATH`. Burned-in captions need an `ffmpeg` build with `libass`. `` without stating a minimum version.
- `README.md` (Antigravity section): retained `"Antigravity 1.4.0 or later"` and added the source `"(per the Antigravity CLI CHANGELOG entry for 1.4.0; tested with 1.5.26)"`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: documentation-only review findings (5 wording and attribution fixes in `skills/film-studio/SKILL.md` and `README.md`).
  - GREEN:
    - `python3 tests/clip-check-test.py` -> 11/11 OK
    - `python3 tests/spec-check.py` -> 72/72 OK
    - `bash tests/check-bundled.sh` -> OK
    - `python3 tests/compile-test.py` -> 31/31 OK
    - `python3 tests/agent-and-install-test.py` -> 2/2 OK
    - `grep -rn -i 'gflow\|google flow\|lane [ab]\|omni-1.2\|veo-lite\|clip_qa\|motion_face\|credit\|video-production\|gflow-cli' skills/film-studio agents commands README.md` -> empty output (0 matches)
- Root cause (bugfix only): none
