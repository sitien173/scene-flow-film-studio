# Phase 4: Shot input validation

## Goal & Outcome
- Plan Goal: Enforce the Stage 2 and Stage 4 contracts of the film-studio plugin and add multilingual dialogue, per DESIGN.md.
- Phase Outcome: Every shot input that would waste a paid call or break a contract fails at compile time with a `COMPILE ERROR` and no traceback. Design decision D9 applies.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/stage2-4-hardening/phase-04/base`
- Design: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/DESIGN.md`. Read the decisions that this phase names. The design is the source of truth for behavior.
- Plan: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/PLAN.md`, section "Phase 4".
- Project rules: `/home/ngosi/projects/scene-flow-film-studio/AGENTS.md`.
- Prior State: Phases 1 to 3 are complete at commit `0f8c93b`. Phase 2 added `_load_json_object` and bible type checks. Phase 3 added setup validation, the start-frame prompt, `matches_axis_owner`, and `_light_journey_match`. `tests/compile-test.py` has 73 tests.
- Code Context:
  - `skills/film-studio/scripts/compile_film.py` (line numbers at the phase base):
    - Line 368: `_resolve_reference_file(film_dir, rel_path, label, errors)` rejects URLs, absolute paths, and paths that escape the film directory. A missing file gives `sha256: None` and no error.
    - Line 571: `_load_json_object(path)` is the single read path for `production.json`, `bible.json`, `models.json`, and `shots.json` in every mode. It has no duplicate-key detection.
    - Line 606: `_base_key(key, cast)` and `matches_axis_owner(subject, axis_owner, cast)`. They resolve a cast key to its `base_character` (exact string, or the cast key when the field is missing or `null`).
    - Line 719: `_validate_scenes` checks scene `axis_owner` only. Line 1118: `scenes_by_id` silently keeps the last of two scenes with one `scene_id` and drops a scene without `scene_id`.
    - Line 1071: `script_path.read_text(encoding="utf-8")` raises `UnicodeDecodeError` as a traceback for invalid UTF-8 in `script.md`.
    - Lines 1202-1243: `primary_subject`, `secondary_cast`, prop sheets, and `image_refs` order: face plate, location plate, prop sheets. `glyph_master` is never attached.
    - Lines 1271-1312: dialogue rows. `d.get` raises `AttributeError` when a row is not an object. Empty `words` passes. Dialogue in `silent_strip` passes. Any cast speaker passes in `native_dialogue`.
    - Lines 1427-1496: `r2v` and `composited_i2v` resolve `image_refs` and check `max_reference_images`. Lines 1497-1509: `i2v` `initial_frame`. Lines 1510-1525: `chain` start frame `plates/<sid>_start.png` with source `clip_last_frame:...`. The `composited_i2v` start frame is `plates/<sid>_start.png` with source `request:<sid>_start`.
    - Lines 1595-1633: `voiceover_post` voice requests per dialogue row.
  - `tests/compile-test.py`: `sample_bible()` names plates `plates/cast_turnaround_01.png`, `plates/cast_turnaround_02.png`, `plates/cast_turnaround_03.png`, `plates/workshop_wide.png`, `plates/workshop_rev.png`, and prop sheet `plates/prop_chronometer.png`. `write_project_fixtures` writes none of these files. Many tests compile the sample project.
  - Docs: `skills/film-studio/references/cinematic-language.md` (mode table, two-handers, dialogue budgeting) and `agents/cinematographer.md` (Cinematography Rules).

## Invariants & Boundaries
- Preserve:
  - Keep the reference order: face plate, location plate, prop sheets, then glyph masters.
  - Do not require files that a later request generates: the `composited_i2v` and `chain` start frames `plates/<sid>_start.png`.
  - Do not change the dialogue verbatim check, word counting, or `MAX_WPS`. Phase 5 owns them.
  - All Phase 1 to 3 behavior stays: `pending_ids`, `request_digest`, the production lock, `--check-only` and `--bible-only` no-write rules, bible and setup validation, the start-frame prompt, the axis phrase, and `_light_journey_match`.
  - `compile_film.py` stays Python 3.11+ standard library only. Root `agents/*.md` frontmatter keeps only `name`, `description`, and `model: inherit`, contains no `'''` sequence, and never calls nov.ai tools.
- Out of Scope:
  - Dialogue units, multilingual counts, NFC normalization, voiceover lip policy, and ordered dialogue consumption. Phase 5 owns them.
  - `gate_state.py`, `SKILL.md`, and every file that the Files list does not name.

## Files
Allowed production and test paths:
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py`
- `/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/cinematic-language.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/cinematographer.md`

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-04/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-04/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `.handover.md`, `prompt.md`, other phases, dependencies, or secrets.
- Do not read or print the `NOVAI_API_KEY` environment variable. Do not call nov.ai MCP tools or any network service.
- Do not commit, stash, reset, or change Git refs. The Coordinator owns Git.

## Tasks
### Task 1: Mode, files, plates, scenes, duplicate keys, and input types (use cases 1 to 4)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Duplicate keys: `_load_json_object` uses an `object_pairs_hook` that rejects a duplicate key in any JSON object at any depth. The error names the file and the key, for example `bible.json is not valid JSON: duplicate key 'Mara'`. It applies to all 4 JSON input files in every mode, including `--bible-only` and the writing compile. Test each file.
3. `script.md`: invalid UTF-8 gives `script.md is not valid UTF-8: ...` as a `COMPILE ERROR`, not a traceback, in `--check-only` and the writing compile.
4. `shots.json` structure: add one validator that runs before the shot loop. A wrong JSON type is a type error that stops the compile before the shot loop, with no traceback. Each error names the shot or scene and the field.
   - `scenes` is a list of objects. `shots` is a list of objects.
   - Each scene has `scene_id` as a non-empty string. A missing `scene_id` and a duplicate `scene_id` are errors. The error for a scene without `scene_id` names its list index.
   - Shot fields: `id`, `scene_id`, `setup`, `mode`, `lighting_state`, `camera_move`, and `move_motivation` are strings when present. `primary_subject`, `initial_frame`, `chain_from`, and `model` are strings or `null` when present. `secondary_cast` and `props` are lists of strings when present. `dialogue` is a list of objects when present. In each dialogue row, `speaker` and `words` are strings, and `delivery` is a string when present. A dialogue row error names the shot and the row number.
5. `t2v`: a `t2v` shot with a non-empty `primary_subject` or a non-empty `secondary_cast` gives `shot '<sid>' mode 't2v' must not name cast (primary_subject, secondary_cast)`.
6. Reference files: `_resolve_reference_file` reports a missing file: `<label> reference '<path>' does not exist`. This covers `r2v` and `composited_i2v` references and the `i2v` `initial_frame`. Exempt a path that equals the start-frame path `plates/<sid>_start.png` of a `composited_i2v` or `chain` shot in the same `shots.json`. Keep the URL, absolute-path, and escape checks.
7. Plates: an `r2v` or `composited_i2v` shot whose `primary_subject` cast entry has an empty or missing `plate` gives `shot '<sid>' primary_subject '<key>' has no plate for mode '<mode>'`.
8. Fixtures: every test fixture that compiles must write each reference file it names. Make `write_project_fixtures` write small placeholder bytes for every plate, sheet, and glyph path in the bible it writes, so existing tests keep passing. Tests that test a missing file delete it on purpose.

### Task 2: Dialogue rows, speaker presence, and glyph masters (use cases 5 to 7)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Empty or whitespace-only dialogue `words` gives `shot '<sid>' dialogue row <n> field words is empty`.
3. `silent_strip`: any dialogue row gives `shot '<sid>' has dialogue but audio_mode is silent_strip`, once per shot.
4. `native_dialogue` speaker presence: each speaker must match the `primary_subject` or a `secondary_cast` entry by base key. Reuse `matches_axis_owner` or `_base_key`. Example: speaker `Mara` passes when `primary_subject` is `Mara_coat` with `base_character` `Mara`. The error names the shot, the row, and the speaker. The same input passes in `voiceover_post`, which allows an off-screen speaker.
5. Glyph masters: when a prop in the shot `props` has `has_text: true`, attach its `glyph_master` path. The reference order is face plate, location plate, all prop sheets, then all glyph masters. Resolve glyph paths with `_resolve_reference_file`, so the URL, absolute-path, escape, and existence checks apply. Glyph masters count toward `max_reference_images` of the video model and of the start-frame image model.

### Task 3: Docs (use case 8)
1. `cinematic-language.md`: state each rule from Tasks 1 and 2: `t2v` names no cast, reference files must exist at compile time except generated start frames, the `primary_subject` plate is required for `r2v` and `composited_i2v`, scene IDs are unique and required, duplicate JSON keys are rejected, dialogue words are non-empty, `silent_strip` has no dialogue, the `native_dialogue` speaker must be on screen, and glyph masters attach after the prop sheets and count toward `max_reference_images`.
2. `agents/cinematographer.md`: add the same rules to "Cinematography Rules" in short form.

## Done When
- New tests cover use cases 1 to 7, the duplicate-key check for all 4 JSON files, the `script.md` UTF-8 error, and the `shots.json` type checks, and all pass.
- Every test fixture that compiles writes the reference files it names.
- Every new error message names the entity and the field.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py` (Baseline: exit 0, 83 `OK` lines, 0 `BAD` lines)
  - `python3 tests/compile-test.py` (Baseline: exit 0, `Ran 73 tests`, `OK`. More tests are expected after this phase.)
  - `python3 tests/clip-check-test.py` (Baseline: exit 0, `Ran 11 tests`, `OK`)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0, `Ran 2 tests`, `OK`)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`. Write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-04/`. Leave Coordinator skills and Refract job submission to the Coordinator.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-04/journal.md`, then return that block and the matching status line from `erp.md`.
