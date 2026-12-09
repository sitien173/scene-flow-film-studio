<!-- refract-shared-version: 4.1.5 -->

# Phase 2 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Implemented `_load_json_object` as the single JSON read helper for `production.json` (in `--check-only` and `--bible-only`), `bible.json`, `models.json`, and `shots.json`, formatting `json.JSONDecodeError` as `<file> is not valid JSON: <msg> (line <lineno>, column <colno>)` and catching `UnicodeDecodeError` with `<file> is not valid UTF-8: <exc>`.
- In the writing compile path (`gate_mod.load_prod`), caught `json.JSONDecodeError` and `UnicodeDecodeError` before `ValueError` so `production.json` errors always name the file without editing `gate_state.py`.
- Reused `_parse_audio_mode`, `load_and_validate_models`, and `validate_bible` in `_run_compile` for both `--bible-only` and full/`--check-only` compiles; `--bible-only` returns exact JSON `{"bible_only": true, "location_count": L, "cast_count": C, "prop_count": P}` and plain text `bible ok: <L> locations, <C> cast, <P> props`.
- `validate_bible` returns `bool` (`has_type_error`); `_run_compile` raises `CompileFailure(errors)` before the shot loop whenever any bible type error is found, and optional string fields accept missing keys, `null`, or strings (also guarded `loc.get("description") or ""` against `null` in prompt assembly).

### Spec deviations
- none

### Tradeoffs accepted
- In `test_compile_film_bible_type_checks_no_traceback`, ran 5 representative type cases via subprocess CLI and all 34 type cases across `--bible-only`, `--check-only`, and writing compile via `compile_film.main` in-process to keep test execution fast (~8.6s vs ~29s) without losing coverage.

### Assumptions
- Only `"audio_mode" not in prod` produces `production.json missing audio_mode`; explicit `null`, `""`, or unknown values keep the existing `production.json invalid audio_mode` error.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_bible_only_preflight_no_writes_no_lock FilmStudioScriptsTest.test_compile_film_json_errors_and_missing_audio_mode FilmStudioScriptsTest.test_compile_film_bible_type_checks_no_traceback` -> `FAILED (failures=47)`: `compile_film.py: error: unrecognized arguments: --bible-only`, `'production.json' not found in 'COMPILE ERROR: Expecting property name...'`, and unhandled `json.decoder.JSONDecodeError` tracebacks on malformed `bible.json`/`shots.json`.
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_bible_only_preflight_no_writes_no_lock FilmStudioScriptsTest.test_compile_film_json_errors_and_missing_audio_mode FilmStudioScriptsTest.test_compile_film_bible_type_checks_no_traceback` -> `Ran 3 tests in 8.586s`, `OK`.
- Root cause (bugfix only): `validate_bible` coerced fields with `str(...)` and `.items()` without type checks, `_run_compile` called `json.loads` directly and defaulted missing `audio_mode` to `"native_dialogue"`, and `bible.json` had no preflight mode before `shots.json` existed.

## Task 2

### Decisions made
- Added `letterbox(?:ed)?` to `FORMAT_TRAP_RE` inside the existing `\b(...)\b` whole-word boundary group so `letterbox` and `letterboxed` are rejected across all positive prose fields while `avoid_tokens` is never checked.
- Replaced `GENDER_WORD_RE` with `ADULT_DESCRIPTOR_RE` (`\b(man|woman|male|female|gentleman|lady|adult)\b`, case-insensitive) and checked `face_prompt` and `gender_noun` independently so each error names the exact failing field.
- Extracted `_check_prose_traps` to apply `FORMAT_TRAP_RE` and `AGE_TRAP_RE` across cast (`face_prompt`, `gender_noun`, `body_prompt`, `wardrobe_token`, `voice_descriptor`) and prop (`description`, `scale_anchor`) fields with messages naming entity, field, and matched token while preserving existing location messages.
- Extended `base_character` parity in `validate_bible` to check stripped `voice_id` and `voice_descriptor` (treating missing or `null` as `""`) alongside `face_prompt`, naming both cast keys, `base_character`, and the field.
- Moved `voice_id` enum membership validation into `validate_bible` (gated on `audio_mode == "voiceover_post"` and non-empty `voice_options`) so invalid `voice_id` values are reported once and voice models without enum options accept any non-empty `voice_id`, while the per-speaker loop keeps only presence checks.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Kept `validate_bible` keyword arguments (`audio_mode`, `voice_options`, `voice_model_id`) optional with safe defaults so direct callers passing only `(bible, errors)` remain compatible.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_letterbox_and_cast_prop_prose_checks FilmStudioScriptsTest.test_compile_film_adult_descriptor_and_base_character_voice_parity FilmStudioScriptsTest.test_compile_film_voice_id_membership_and_empty_enum_options` -> `FAILED (failures=3)`: `FORMAT_TRAP_RE.search("classic letterbox crop")` returned `None`, `hasattr(compile_film, "ADULT_DESCRIPTOR_RE")` was `False`, and `--bible-only` exited `0` for invalid `voice_id` `bogus_voice_xyz`.
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_letterbox_and_cast_prop_prose_checks FilmStudioScriptsTest.test_compile_film_adult_descriptor_and_base_character_voice_parity FilmStudioScriptsTest.test_compile_film_voice_id_membership_and_empty_enum_options` -> `Ran 3 tests in 3.202s`, `OK`.
- Root cause (bugfix only): `FORMAT_TRAP_RE` omitted `letterbox`/`letterboxed`, `validate_bible` skipped prose checks on cast wardrobe/body/voice and props, `GENDER_WORD_RE` lacked `adult`, `base_character` parity checked only `face_prompt`, and the per-speaker loop rejected every `voice_id` when `voice_options` was empty.

## Task 3

### Decisions made
- Updated `agents/director.md` with `letterbox` and `letterboxed`, the D2 adult descriptor rule, the English-prose rule for `bible.json`, and a final `## Verification` section ending with `python3 skills/film-studio/scripts/compile_film.py <film> --bible-only` (keeping frontmatter intact and free of `'''`).
- Updated `agents/script-breakdown.md` lines 14 and 21 with the D2 adult descriptor rule and the `a non-binary adult` example.
- Updated `commands/direct.md`, `commands/design.md`, and `skills/film-studio/SKILL.md` (Stage 2 and Stage 3) to run `compile_film.py <film> --bible-only` before Gate 2 approval, before the first paid Stage 3 plate, and after updating `bible.json` with plate paths and voice settings, plus replaced "adult gender nouns" on `SKILL.md` line 153 with the D2 rule.
- Updated `skills/film-studio/references/directorial-vision.md` (added `letterboxed` alongside `letterbox` in the banned-token column, replaced line 60 with D2 and English-prose guidance) and `skills/film-studio/references/world-and-cast.md` (D2 rule with `a non-binary adult`, explicit list of cast and prop fields checked for format and age terms, `base_character` voice parity rejection, empty `voice_options` behavior, English-only prose rule, and `--bible-only` preflight calls).
- Added `test_directorial_vision_banned_tokens_and_director_verification_doc` in `tests/compile-test.py` asserting that every backtick token in the `Banned Tokens (Rejected by compile_film.py)` column matches `compile_film.FORMAT_TRAP_RE` and that `agents/director.md` ends with a `--bible-only` verification command.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Kept Stage 1/2 `voiceover_post` lip-sync wording and Stage 2/3 location `geometry` screen-left phrasing unchanged because Phases 3 and 5 own those updates.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_directorial_vision_banned_tokens_and_director_verification_doc` -> `FAILED (failures=1)`: `AssertionError: '## Verification' not found in ... agents/director.md`.
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_directorial_vision_banned_tokens_and_director_verification_doc` -> `Ran 1 test in 0.001s`, `OK`.
- Root cause (bugfix only): none

## Fix 1

Batch: review findings 1 to 4 of Review 1. Files edited: `skills/film-studio/scripts/compile_film.py`, `tests/compile-test.py`.

### Decisions made
- Finding 1: `_load_json_object` passes `parse_constant` that raises `ValueError`, so `NaN`, `Infinity`, and `-Infinity` give `<file> is not valid JSON: invalid JSON constant <name>`. A generic `ValueError` handler after the `JSONDecodeError` handler converts decoder errors such as the integer digit limit to `<file> is not valid JSON: <message>`.
- Finding 1: the writing path no longer calls `gate_state.load_prod`. It reads `film_dir.resolve() / "production.json"` through `_load_json_object` inside the existing production lock. The resolved path stays available for `gate_mod.save_prod`. One `schema_version` 2 check now serves all modes. `gate_state.py` is unchanged.
- Finding 2: the shared loader reports `production.json must contain a JSON object` for `[]` in the writing path.
- Finding 3: `missing_voice_reported` is a set created once per compile. It holds each cast key whose missing `voice_id` (voiceover_post) or missing `voice_descriptor` (native_dialogue) was already reported.
- Finding 4: non-object entry errors read `bible.locations['<id>']`, `bible.setups['<id>']`, `bible.props['<id>']`, and `bible.cast['<key>']` followed by `must be an object`.
- Updated `test_compile_film_production_lock_serialization_and_check_only_unlocked`. It observed the lock through a `gate_state.load_prod` patch. It now patches `compile_film._load_json_object` for `production.json`, so it still proves that the lock is held during the read and the save.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- The generic decoder `ValueError` message is passed through as the reason text. The integer digit limit message is Python's own text.

### Follow-ups for human
- none

### Test evidence
- RED: `python3 tests/compile-test.py` on the new and changed tests gave `Ran 49 tests`, `FAILED (failures=23)`. Intended assertions:
  - `test_compile_film_rejects_nonstandard_json_constants_and_decoder_value_errors`: 16 `NaN`, `Infinity`, `-Infinity` subtests with `0 != 1` (exit 0 for a malformed file). 4 `digit_limit` subtests with `Traceback` in stderr or a missing `is not valid JSON` message.
  - `test_compile_film_json_errors_and_missing_audio_mode`: `'COMPILE ERROR: production.json must contain a JSON object' not found in 'COMPILE ERROR: unsupported production.json schema_version=None; ...'`.
  - `test_compile_film_missing_voice_fields_reported_once_per_cast_key`: `3 != 1` for `voiceover_post` and for `native_dialogue`.
  - `test_compile_film_bible_type_checks_no_traceback`: `"bible.setups['A_WIDE'] must be an object" not found in "COMPILE ERROR: setup 'A_WIDE' must be an object"`, and the same for locations, props, and cast.
- GREEN: after the fix, one existing test failed: `test_compile_film_production_lock_serialization_and_check_only_unlocked` with `['save'] != ['load', 'save']`. The cause was its `load_prod` patch. After the test update:
  - `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
  - `python3 tests/compile-test.py`: exit 0, `Ran 49 tests`, `OK`.
  - `python3 tests/clip-check-test.py`: exit 0, `Ran 11 tests`, `OK`.
  - `python3 tests/agent-and-install-test.py`: exit 0, `Ran 2 tests`, `OK`.
- Root cause: `_load_json_object` used default `json.loads` and caught only `JSONDecodeError`. The writing path read `production.json` through a second loader with its own handlers. Per-row voice checks had no compile-wide dedup. Entry errors used entity names without the field path.

## Fix 2

### Decisions made
- Finding 1: `_load_json_object` catches `RecursionError` after the `JSONDecodeError` handler and before the `ValueError` handler. It raises `CompileFailure` with `<file> is not valid JSON: nesting is too deep`. Every mode and every input file uses this one helper.
- Finding 2: the group key is `cast_key` when `base_character` is missing or `null`. Otherwise it is the string exactly as written, with no strip. The one key serves the `face_prompt`, `voice_id`, and `voice_descriptor` parity checks. A type error on `base_character` still skips grouping.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- The regression test uses `"[" * 1_000_000`, not 30000. On Python 3.14.4, 30000 unclosed `[` gives `Expecting value (line 1, column 30001)` and 100000 also gives no `RecursionError`. 500000 and 2000000 raise `RecursionError`. The test needs a depth above the interpreter limit to reach the intended branch.

### Follow-ups for human
- none

### Test evidence
- RED: `python3 tests/compile-test.py` gave `Ran 51 tests`, `FAILED (failures=8)`.
  - `test_compile_film_deeply_nested_json_reports_file_without_traceback` (2 subtests, `production.json` and `bible.json`): `'Traceback' unexpectedly found` with `RecursionError: Stack overflow ... while decoding a JSON array from a unicode string`.
  - `test_compile_film_base_character_group_key_is_exact_string`, `empty_group` for `face_prompt`, `voice_id`, `voice_descriptor`: `0 != 1`. Two entries with `"base_character": ""` did not fail.
  - Same test, `unstripped_group` for the 3 fields: `1 != 0` with `share base_character 'Quill'`. `"Quill"` and `" Quill"` were grouped.
- First RED attempt with `"[" * 30000` did not reach the branch: `Expecting value (line 1, column 30001)`. I changed the depth to 1000000 before the fix.
- GREEN, fresh runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
  - `python3 tests/compile-test.py`: exit 0, `Ran 51 tests`, `OK`.
  - `python3 tests/clip-check-test.py`: exit 0, `Ran 11 tests`, `OK`.
  - `python3 tests/agent-and-install-test.py`: exit 0, `Ran 2 tests`, `OK`.
- Root cause 1: the loader caught `JSONDecodeError` and `ValueError`. `RecursionError` is not a `ValueError`, so it escaped.
- Root cause 2: the group key used `strip() or cast_key`. This changed the key for `""` and for padded names.
