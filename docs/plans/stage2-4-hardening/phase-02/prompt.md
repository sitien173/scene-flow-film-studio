# Phase 2: Bible preflight and canon validation

## Goal & Outcome
- Plan Goal: Enforce the Stage 2 and Stage 4 contracts of the film-studio plugin and add multilingual dialogue, per DESIGN.md.
- Phase Outcome: No invalid `bible.json` content can reach a paid Stage 3 plate or a compiled prompt. `compile_film.py <film> --bible-only [--json]` validates production, models, and bible without `shots.json`. Design decisions D2 and D7 apply.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/stage2-4-hardening/phase-02/base`
- Design: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/DESIGN.md`. Read the decisions that this phase names. The design is the source of truth for behavior.
- Plan: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/PLAN.md`, section "Phase 2".
- Project rules: `/home/ngosi/projects/scene-flow-film-studio/AGENTS.md`.
- Prior State: Phase 1 is complete at commit `8525085`. It added ledger-based `pending_ids`, `request_digest` gates, prerequisite gates, and the production lock for writing compiles. `tests/compile-test.py` now has 40 tests.
- Code Context:
  - `skills/film-studio/scripts/compile_film.py`:
    - Lines 14-17: `FORMAT_TRAP_RE`. Lines 22-25: `AGE_TRAP_RE`. Line 27: `GENDER_WORD_RE` (used only at line 535).
    - Lines 170-173: `voice_options` comes from the enum options of the voice model `voice` param. It is an empty list when the param has no enum options.
    - Lines 391-440: `load_and_validate_models(models_doc, audio_mode, errors)`. It already requires `defaults.voice` for `voiceover_post`.
    - Lines 497-547: `validate_bible(bible, errors)`. It reads fields with `str(...)` and `.items()`, so a wrong JSON type either passes silently or raises a traceback.
    - Lines 619-671: `_run_compile`. Line 635 and lines 649-651 call `json.loads` with no error handling. Lines 630-633 call `gate_mod.load_prod`, which raises `json.JSONDecodeError` (a `ValueError` subclass) with a message that does not name the file. Line 656 defaults a missing `audio_mode` to `"native_dialogue"`.
    - Lines 674-685: bible maps and the default `avoid_list`, which contains `"letterbox bars"`.
    - Line 737: `FORMAT_TRAP_RE` on setup `optics`. Lines 816-822: format, age, and vanish checks on shot `start_state` and `action`.
    - Lines 836-861: per-speaker voice checks. Line 858 rejects every `voice_id` when `voice_options` is empty.
    - Line 876: `bible['style_tokens'].strip()` raises `AttributeError` when `style_tokens` is a list.
    - Lines 1203-1249: `_compile_project_with_requests`, `compile_project`, `build_parser`, and `main`. The `--check-only` path uses `gate_mod=None` and takes no lock.
  - `tests/compile-test.py`: helpers `run_py` (line 105), `sample_bible` (line 114), `sample_shots` (line 207), `write_project_fixtures` (line 266). The test module imports `compile_film` directly.
  - `skills/film-studio/scripts/gate_state.py` line 53: `load_prod`. Do not edit `gate_state.py`.

## Invariants & Boundaries
- Preserve:
  - `--check-only` keeps its meaning and still requires `shots.json`.
  - `FORMAT_TRAP_RE` never applies to `avoid_tokens`. The default `avoid_list` keeps `"letterbox bars"`.
  - Keep the field name `gender_noun`. Keep `AGE_TRAP_RE` unchanged.
  - Do not change gate file sets or `gate_state.py`.
  - `compile_film.py` stays Python 3.11+ standard library only.
  - Root `agents/*.md` frontmatter keeps only `name`, `description`, and `model: inherit`, contains no `'''` sequence, and never calls nov.ai tools.
  - All Phase 1 behavior stays: `pending_ids`, `request_digest`, the production lock for writing compiles, and the `--check-only` no-write rule.
- Out of Scope:
  - Setup field validation, axis phrase, eyeline, start-frame prompt, and people-free geometry. Phase 3 owns them.
  - Shot input validation, reference file existence, duplicate JSON keys, and `silent_strip` dialogue. Phase 4 owns them.
  - Dialogue units, multilingual word counts, and voiceover lip policy. Phase 5 owns them.
  - `skills/film-studio/references/cinematic-language.md`, `new_film.py`, `gate_state.py`, and every file that the Files list does not name.

## Files
Allowed production and test paths:
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py`
- `/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py`
- `/home/ngosi/projects/scene-flow-film-studio/agents/director.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/script-breakdown.md`
- `/home/ngosi/projects/scene-flow-film-studio/commands/direct.md`
- `/home/ngosi/projects/scene-flow-film-studio/commands/design.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/SKILL.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/directorial-vision.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/world-and-cast.md`

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-02/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-02/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `.handover.md`, `prompt.md`, other phases, dependencies, or secrets.
- Do not read or print the `NOVAI_API_KEY` environment variable. Do not call nov.ai MCP tools or any network service.
- Do not commit, stash, reset, or change Git refs. The Coordinator owns Git.

## Tasks
### Task 1: `--bible-only`, JSON loading, type checks, and `audio_mode` (use cases 1 and 2)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Add the flag `--bible-only` to `build_parser`. Make it mutually exclusive with `--check-only`.
3. The `--bible-only` path has these rules:
   - It reads `production.json`, `models.json`, and `bible.json` only. It never reads `shots.json` or `script.md`. It runs when `shots.json` does not exist.
   - It takes no lock, does not import `gate_state`, and writes no file. Do not create `build/`.
   - It validates `production.json` `schema_version` 2 and `audio_mode`, calls `load_and_validate_models`, and calls `validate_bible`. Reuse the same loader and the same `audio_mode` parser as the full compile. Do not duplicate validation logic.
   - It does not check that plate, sheet, or anchor files exist. Stage 2 runs it before any plate exists.
   - On success it prints `bible ok: <L> locations, <C> cast, <P> props` and exits 0. With `--json` it prints `{"bible_only": true, "location_count": L, "cast_count": C, "prop_count": P}` and exits 0.
   - On failure it prints each error as `COMPILE ERROR: <message>` on stderr and exits 1. It reports every bible error in one run.
4. Read every input JSON file through one helper: `production.json`, `bible.json`, `shots.json`, and `models.json`. The helper converts `json.JSONDecodeError` and `UnicodeDecodeError` to a `CompileFailure` that names the file, for example `bible.json is not valid JSON: Expecting value (line 1, column 1)`. It rejects a top-level value that is not a JSON object with `<file> must contain a JSON object`. Phase 4 will add duplicate-key detection to this helper, so keep it as the single read path.
5. In the writing path, `gate_mod.load_prod` reads `production.json`. Catch `json.JSONDecodeError` before the existing `ValueError` handler and report it with the file name. Do not edit `gate_state.py`.
6. Remove the `"native_dialogue"` default for `audio_mode`. A missing `audio_mode` gives `production.json missing audio_mode (allowed: [...])`. An invalid value keeps the existing error.
7. Add type checks to `validate_bible`:
   - The bible top level is an object.
   - `style_tokens` is a required non-empty string.
   - `avoid_tokens` is optional. When present it is a list of non-empty strings.
   - `locations` is a required non-empty object of objects. Each location has a non-empty string `geometry`, an optional string `description`, an optional string `anchor_plate`, an optional object `lighting_states` of strings, and an optional object `plates` of strings.
   - `setups` is optional. When present it is an object of objects. Phase 3 validates setup fields.
   - `cast` is optional. When present it is an object of objects. `face_prompt`, `gender_noun`, and `wardrobe_token` are required non-empty strings. `body_prompt`, `voice_descriptor`, `voice_id`, `plate`, and `base_character` are optional strings. An optional string field accepts a missing key, `null`, or a string.
   - `props` is optional. When present it is an object of objects. `scale_anchor` is a required non-empty string. `description`, `sheet`, and `glyph_master` are optional strings. `has_text` is an optional boolean.
   - Each type error names the entity and the field, for example `cast 'Mara' field body_prompt must be a string`.
   - A type error on a field skips the content checks for that field.
8. If `validate_bible` reports any type error, raise `CompileFailure` with all errors collected so far before the shot loop starts. No code after that point may see a wrong type, so no traceback occurs.

### Task 2: Prose checks, adult descriptor, voice parity, and voice enum rule (use cases 3, 4, and 5)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Add `letterbox` and `letterboxed` as whole words to `FORMAT_TRAP_RE`. This also applies to every existing positive prose check. Never apply `FORMAT_TRAP_RE` to `avoid_tokens`.
3. Run `FORMAT_TRAP_RE` and `AGE_TRAP_RE` on each of these fields:
   - cast `face_prompt`, `gender_noun`, `body_prompt`, `wardrobe_token`, and `voice_descriptor`.
   - prop `description` and `scale_anchor`.
   Each error names the entity, the field, and the matched text, for example `cast 'Mara' field wardrobe_token contains banned format token 'film grain'` or `prop 'key' field description contains banned age phrasing 'child'`. You may replace the existing cast age message with these per-field messages. Keep the existing location messages.
4. D2: Replace `GENDER_WORD_RE` with `ADULT_DESCRIPTOR_RE` = whole words `man`, `woman`, `male`, `female`, `gentleman`, `lady`, `adult`, case-insensitive. `gender_noun` and `face_prompt` must each match it. Check each field separately and name the failing field in the error. Whole-word matching is mandatory: `adulthood`, `adults`, and `human` do not count. Test that `a non-binary adult` with a `face_prompt` that contains `adult` passes, and that a `face_prompt` with only `adulthood` fails.
5. `base_character` parity: all cast entries with the same `base_character` must have equal `voice_id` and equal `voice_descriptor` after strip. A missing value equals an empty string. The error names both cast keys, the `base_character`, and the field. Keep the existing `face_prompt` parity check.
6. Voice fields per `audio_mode`. Pass `audio_mode` and the default voice model options into `validate_bible`.
   - `voiceover_post`: a non-empty `voice_id` must be in the voice model `voice_options` only when that list is non-empty. When the list is empty, accept any non-empty `voice_id`.
   - `native_dialogue` and `silent_strip`: no `voice_id` membership check.
   - The bible check owns `voice_id` membership. The per-speaker loop at lines 836-861 keeps only the presence rules: a speaker needs a non-empty `voice_id` in `voiceover_post` and a non-empty `voice_descriptor` in `native_dialogue`. Report each invalid `voice_id` once.
   - Test use case 5 with a voice model whose `voice` param has no enum options: a speaker with a non-empty `voice_id` compiles, and a speaker with an empty `voice_id` gives a `COMPILE ERROR`.

### Task 3: Docs (use cases 6 and 7)
1. `agents/director.md`:
   - Add `letterbox` to the "Never write" list in "Zero format or letterbox traps".
   - In Outputs item 2, replace "adult `gender_noun`, gender-explicit `face_prompt` with zero age words" with the D2 rule: `gender_noun` and `face_prompt` each contain an adult descriptor word (`man`, `woman`, `male`, `female`, `gentleman`, `lady`, or `adult`) and zero age words.
   - State that every `bible.json` prose field is written in English.
   - Move the final "Report ..." line before a new last section `## Verification`. That section tells the director to run `python3 skills/film-studio/scripts/compile_film.py <film> --bible-only`, fix every `COMPILE ERROR` in `bible.json`, and rerun until it exits 0 before returning. The file must end with that command.
2. `agents/script-breakdown.md` lines 14 and 21: replace "explicit adult gender words" and "adult gender noun" with the D2 adult descriptor rule. Give `a non-binary adult` as the example for a character without a stated binary gender.
3. `commands/direct.md`: before the sign-off step, run `compile_film.py <film> --bible-only` and fix every error. Run `gate_state.py approve <film> --gate vision` only after it exits 0.
4. `commands/design.md`: run `compile_film.py <film> --bible-only` and require exit 0 before the first paid plate. Rerun it after the plate paths and voice settings are recorded in `bible.json`.
5. `skills/film-studio/SKILL.md`: Stage 2 runs `--bible-only` before Gate 2 approval. Stage 3 runs it before the first paid plate and after `bible.json` is updated. On line 153, replace "adult gender nouns" with the D2 adult descriptor rule.
6. `skills/film-studio/references/directorial-vision.md`:
   - The column "Banned Tokens (Rejected by `compile_film.py`)" must list only tokens that `FORMAT_TRAP_RE` matches after this phase.
   - Line 60: use the D2 rule instead of "adult `gender_noun`, gender-explicit `face_prompt`".
   - State that bible prose fields stay in English.
7. `skills/film-studio/references/world-and-cast.md`:
   - Line 25: the D2 rule, the word list with `adult`, and the example `a non-binary adult`.
   - List the fields that the compiler checks for format and age terms: cast `face_prompt`, `gender_noun`, `body_prompt`, `wardrobe_token`, `voice_descriptor`, and prop `description` and `scale_anchor`.
   - Line 28: state that `compile_film.py` rejects entries with one `base_character` and different `voice_id` or `voice_descriptor`.
   - Line 30: state that any non-empty `voice_id` is accepted when the pinned voice model lists no voice options.
   - State that every `bible.json` prose field stays in English, because the compiler checks only English terms.
8. Add a test in `tests/compile-test.py` that reads `directorial-vision.md`, takes every backtick token in the "Banned Tokens (Rejected by `compile_film.py`)" column, and asserts that `compile_film.FORMAT_TRAP_RE` matches each token.

## Done When
- New tests cover use cases 1 to 5 and the directorial-vision banned-token test, and all pass.
- `--bible-only` writes no file and takes no lock. A test proves that `build/` does not exist after a `--bible-only` run and that no `.production.lock` file appears.
- Every new error message names the entity and the field.
- `agents/director.md` ends with a verification command that uses `--bible-only`.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py` (Baseline: exit 0, 82 `OK` lines, 0 `BAD` lines)
  - `python3 tests/compile-test.py` (Baseline: exit 0, `Ran 40 tests`, `OK`. More tests are expected after this phase.)
  - `python3 tests/clip-check-test.py` (Baseline: exit 0, `Ran 11 tests`, `OK`)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0, `Ran 2 tests`, `OK`)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`. Write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-02/`. Leave Coordinator skills and Refract job submission to the Coordinator.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-02/journal.md`, then return that block and the matching status line from `erp.md`.
