<!-- refract-shared-version: 4.1.5 -->

# Phase 4 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- `_load_json_object` uses `object_pairs_hook=_reject_duplicate_keys`. The hook raises `ValueError("duplicate key 'K'")`. The existing `except ValueError` branch gives `<file> is not valid JSON: duplicate key 'K'`.
- `_validate_shots_doc` runs once before the shot loop. A wrong JSON type raises `CompileFailure` with the errors so far. A missing, empty, or duplicate `scene_id` is an error but not a type error, so the loop still runs.
- Error entity names: `shot '<id>'`, or `shot at index <n>` when `id` is missing or not a string. `scene at index <n>` for a scene. `shots.json field <name>` or `shots.json <name> item <n>` for the two top-level lists.
- `_resolve_reference_file` takes a `generated_paths` frozenset. `_generated_start_frames` builds it from `composited_i2v` and `chain` shots: `plates/<id>_start.png`. Comparison is exact string equality.
- `primary_subject` read as `shot.get("primary_subject") or ""` so a JSON `null` does not become the text `None`.
- `write_project_fixtures` writes placeholder bytes `placeholder:<path>` for every `anchor_plate`, location plate, cast `plate`, prop `sheet`, and prop `glyph_master`. It skips URL, absolute, and escaping paths and wrong-typed bible sections.

### Spec deviations
- none

### Tradeoffs accepted
- A `null` value for `id`, `scene_id`, `setup`, `mode`, `lighting_state`, `camera_move`, `move_motivation`, `secondary_cast`, `props`, or `dialogue` is a type error. The prompt lists these as "when present" and names `null` only for `primary_subject`, `initial_frame`, `chain_from`, and `model`.
- A dialogue row without `speaker` or `words` is a type error (`must be a string`). The prompt says both are strings.

### Assumptions
- A path that is a directory, not a file, reports `does not exist`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 15 tests`, `FAILED (failures=60)`. All failures are `AssertionError` on the intended behavior, for example `0 != 1` (no error raised), `-1 != 1 : TRACEBACK AttributeError: 'str' object has no attribute 'get'`, `-1 != 1 : TRACEBACK UnicodeDecodeError`, and `"COMPILE ERROR: shot 'ka01' field setup must be a string" not found`. `test_fixtures_write_every_reference_file_the_bible_names` passed, because the fixture change came first.
  - GREEN: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 15 tests`, `OK`.
  - Existing tests changed: `test_compile_film_requests_json_modes_and_depends_on` asserted `sha256 is None` for fixture references and now expects a 64-character digest. `test_compile_film_i2v_start_frame_file_source_and_sha256` now expects the placeholder digest on the first compile. `test_compile_film_bible_type_checks_no_traceback` now expects the new plate error for a `null` Mara plate in the full check.
- Root cause (bugfix only): none

## Task 2

### Decisions made
- The `silent_strip` error is appended once per shot before the row loop, when `dialogue_rows` is non-empty.
- The speaker presence check runs only in `native_dialogue` and only when the speaker is a cast key. An unknown speaker gets the existing `not in bible.cast` error only. The check reuses `matches_axis_owner` against `[primary_key] + secondary_keys`.
- An empty `words` row adds the error and `continue`s, so the verbatim check, word count, and dialogue line skip that row. The row number comes from `enumerate(dialogue_rows, start=1)`.
- A glyph master attaches only when `has_text is True` and `glyph_master` is non-blank. The paths go through the same `_resolve_reference_file` call as the other references, so URL, absolute, escape, and existence checks apply. The limits in the r2v and composited_i2v branches already use `len(resolved_refs)`, so no limit code changed.

### Spec deviations
- none

### Tradeoffs accepted
- `owns_axis` still builds its own on-screen key list. I did not refactor it, to keep the diff on the request.

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 24 tests`, `FAILED (failures=8)`. Failures: `AssertionError: 0 != 1` for empty words (3), the `silent_strip` test, and the off-screen `native_dialogue` speaker test. `AssertionError: Lists differ: [... 'plates/prop_ledger.png'] != [... 'plates/chronometer_glyph.png', ...]` for glyph order. `0 != 1` for the glyph limit and glyph path tests. Tests for `voiceover_post` off-screen speaker, unknown speaker, and no glyph without `has_text` passed before the change and guard existing behavior.
  - GREEN: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 24 tests`, `OK`.
  - Existing tests changed: `test_compile_film_audio_mode_validation` and `test_compile_film_voice_id_membership_and_empty_enum_options` used `silent_strip` with dialogue. They now clear the dialogue of `ka01`, because D9 makes that input an error.
- Root cause (bugfix only): none

## Task 3

### Decisions made
- `cinematic-language.md` gets a "Shot input rules (compile time)" list at the end of section 5. It covers every rule from Tasks 1 and 2.
- `agents/cinematographer.md` gets a short "Compile-time input rules" sub-list in "Cinematography Rules". Frontmatter is unchanged.
- One test checks the same 11 phrases in both files.

### Spec deviations
- none

### Tradeoffs accepted
- The doc test checks phrases, not meaning, like the Phase 3 docs test.

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py ShotInputValidationTest.test_phase4_docs_state_the_shot_input_rules` -> `AssertionError: '`t2v` names no cast' not found in '# Cinematic Language and Shot Selection ...'`, `Ran 1 test`, `FAILED (failures=1)`. A later run showed the same test failing on `reference files must exist at compile time` in `agents/cinematographer.md` until the wording matched.
  - GREEN: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 25 tests`, `OK`.
- Root cause (bugfix only): none

## Final verification (fresh runs from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 98 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 1

### Decisions made
- `_generated_start_frames` now maps each generated path to `(shot index, shot id, producer request)`. The producer is `<P>_start` for `composited_i2v` and `<P>` for `chain`.
- `_resolve_reference_file` keeps only the URL, absolute, escape, validity, and existence checks. A new `_resolve_shot_reference` applies the generated-path rule: valid only when the producer shot index is lower than the consumer shot index. A generated path always gets `sha256: None`, whether or not the file exists, so the request hash does not change after generation.
- Dependencies: `r2v` video `depends_on` is the producer list. `composited_i2v` start request `depends_on` is the producer list and its video `depends_on` is `[<sid>_start, *producers]`. An `i2v` generated `initial_frame` uses `{"path", "source": "request:<producer>"}` and `depends_on` `[producer]`.
- Each reference carries a `(path, label)` pair. Labels: `shot '<sid>' cast '<key>' field plate`, `location '<id>' field plates['<key>']`, `prop '<id>' field sheet`, `prop '<id>' field glyph_master`, and `field initial_frame`.
- Scene `location` check is `_validate_scene_locations`, called from `_validate_shots_doc`. A present non-string value is a type error that stops the compile. A missing or blank string gives the same message without a type stop.
- `camera_move` and `move_motivation` move to `SHOT_TEXT_FIELDS`: `null` is absent, other non-strings keep the message `must be a string`. `secondary_cast`, `props`, and `dialogue` accept `null`.

### Spec deviations
- none

### Tradeoffs accepted
- A `chain` shot attaches no reference files, so the self-reference test uses a `composited_i2v` shot.
- `_resolve_reference_file` catches only `ValueError` and `OSError`, as the task states.

### Assumptions
- `scenes: null` stays absent, per the coordinator decision.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 39 tests`, `FAILED (failures=43)`. Behavioral failures: `AssertionError: 0 != 1` for self-reference, later-shot reference, and `scene location` missing or blank cases. `TRACEBACK ValueError: lstat: embedded null character in path` for the NUL cases (4). `TRACEBACK TypeError: cannot use 'list' as a dict key` and the `dict` equivalent for scene `location` (4). Label assertions failed on the old text `shot 'ka01' reference ...`. The `i2v` consumer tests failed on `depends_on` `[]` and source `file`. The null tests failed on the old `must be a string` type error.
  - GREEN: `python3 tests/compile-test.py ShotInputValidationTest` -> `Ran 39 tests`, `OK`.
  - Fixture: `bad_i2v_without_first_frame` now uses `plates/workshop_wide.png`. The case now asserts exactly one `COMPILE ERROR`, the `first_frame` support error. No RED run exists for this item. The fixture and the assertion changed together, and the case passed in the first run. The old fixture gave two errors, as the review reported.
- Root cause (bugfix only): the generated-frame exemption keyed on the path name only. It did not record the producer or the order. Reference labels used the shot ID only. Path resolution had no error handling. Scene `location` had no type check. Optional shot fields rejected `null`.

## Fix 1 final verification (fresh runs from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 112 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 2

### Decisions made
- `_safe_reference_path` holds the URL, absolute-path, escape, and invalid-path checks. It catches `ValueError`, `OSError`, and `RuntimeError`. `_resolve_reference_file` calls it and then checks existence. `_resolve_shot_reference` calls it for a generated start frame before the producer-order check. A safe generated path keeps `sha256: null` and the producer dependency.
- `_load_json_object` calls `_find_surrogate_path` after the object check. The walk is iterative and follows document order, with each object key before its value. A lone surrogate gives `<file> is not valid JSON: unpaired Unicode surrogate at <path>`.
- Path format: a key that matches `[a-z_][a-z0-9_]*` uses dot form (`shots[0].action`, `face_prompt`). Any other key uses `['<key>']` with `repr`, so `cast['Mara']` and an escaped `['\ud800']` key print safely.
- The test at the old line 5578 now passes the `bible` fixture. It asserts that stderr holds exactly the 2 missing-sheet errors, one for `ka01` and one for `ka02`, because both shots name `chronometer`.
- Docs: `cinematic-language.md` and `agents/cinematographer.md` state the generated start frame rule and the speaker rule. The frontmatter of `agents/cinematographer.md` is unchanged.

### Spec deviations
- none

### Tradeoffs accepted
- The real symlink loop test accepts `is not a valid path:` or `does not exist`. On Python 3.14.4, `Path.resolve()` returns a loop path without an error, so the file does not exist. A mock test forces `RuntimeError` from `Path.resolve()` and pins the `is not a valid path:` message.
- The stderr assertion for the missing sheet lists 2 lines, not 1, for the reason above.

### Assumptions
- A lowercase cast key such as `ledger` prints in dot form. The path stays unambiguous enough for a user to find the field.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED (from a full run and targeted runs before the fix):
    - `test_generated_start_frame_symlink_outside_the_film_dir_is_an_escape`: `AssertionError: 0 != 1` in both modes.
    - `test_unpaired_surrogate_in_json_input_is_a_compile_error`: `TRACEBACK UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800'` for `shots.json` in both modes. `AssertionError: 0 != 1` for `bible.json` in the 3 modes with a face_prompt surrogate and in the 3 modes with a surrogate key.
    - `test_runtime_error_from_path_resolution_is_a_compile_error`: first run failed in the fixture writer because the patch covered fixture setup. That was not a behavioral failure. I moved the patch into the `mutate` step. A second run with `RuntimeError` removed from the `except` tuple gave `TRACEBACK RuntimeError: Symlink loop` in both modes. I then restored the fix.
    - `test_phase4_docs_state_the_shot_input_rules`: `AssertionError` for the missing phrase `plates/<P>_start.png` is valid only when shot `P` is earlier.
    - `test_symlink_loop_reference_is_a_compile_error` (real symlink): no RED. It passes on Python 3.14.4 before and after the fix.
    - `test_reference_labels_name_the_source_field`: this is a test isolation change with no new behavior, so no RED run exists. The first version of the assertion failed with 2 errors where I expected 1. I corrected the assertion to the 2 expected lines.
  - GREEN: targeted run of the 8 changed or new tests -> `OK`. Full `python3 tests/compile-test.py` -> `Ran 118 tests`, `OK`.
- Root cause: path safety lived only in `_resolve_reference_file`, so the generated-path exemption skipped it. `_load_json_object` did not check string content. Path resolution did not catch `RuntimeError`.

## Fix 2 final verification (fresh runs from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 118 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 3

### Spec deviations
- none

### Tradeoffs accepted
- `_safe_reference_path` resolves strictly first. A `FileNotFoundError` falls back to non-strict resolution, so a missing generated frame stays allowed. A dangling symlink that points outside the film directory still reports an escape.
- The existing real symlink loop test for a cast `plate` keeps its `is not a valid path:` or `does not exist` regex. With strict resolution it now gives `is not a valid path:`.

### Assumptions
- A top-level non-object value uses the root path `$`. A value inside an object keeps the existing path format with no `$` prefix.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED command: `python3 tests/compile-test.py ShotInputValidationTest.test_generated_start_frame_symlink_loop_is_a_compile_error ShotInputValidationTest.test_generated_reference_resolver_returns_null_hash_when_the_file_exists ShotInputValidationTest.test_unpaired_surrogate_in_top_level_non_object_json_names_the_root_path ShotInputValidationTest.test_top_level_non_object_json_without_surrogate_still_needs_an_object`
  - RED result: `test_generated_start_frame_symlink_loop_is_a_compile_error` gave `AssertionError: 0 != 1` in both modes. `test_unpaired_surrogate_in_top_level_non_object_json_names_the_root_path` gave `'COMPILE ERROR: <file> is not valid JSON: unpaired Unicode surrogate at $' not found in 'COMPILE ERROR: <file> must contain a JSON object'` for `bible.json` (3 modes, `$` and `$[0]`) and `shots.json` (2 modes, `$`, `$[0]`, `$[0].a`).
  - No RED for `test_generated_reference_resolver_returns_null_hash_when_the_file_exists`. This is the non-blocking boundary assertion, and the resolver already returned `sha256: None`. The test pins that behavior for a missing file and an existing file.
  - No RED for `test_top_level_non_object_json_without_surrogate_still_needs_an_object`. It is a control that keeps the existing object-type error.
  - GREEN command: same 4 tests after the fix -> `Ran 4 tests`, `OK`.
- Root cause 1: `_safe_reference_path` used non-strict `Path.resolve()`. On Python 3.14.4 that call returns a loop path without an error.
- Root cause 2: `_load_json_object` checked the object type before it scanned for surrogates.

## Fix 3 final verification (fresh runs from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 122 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 3 completion

### Spec deviations
- none

### Tradeoffs accepted
- `_safe_reference_path` classifies a path by `os.stat`. A success uses `resolve(strict=True)`. A `FileNotFoundError` goes to `_resolve_missing_reference`. That helper reports a broken symlink when `os.path.lexists(target)` is true. Otherwise it checks the nearest existing ancestor (stat, directory, strict resolve inside the film root) and then uses non-strict `target.resolve()`.
- An ancestor outside the film root returns its own resolved path, so the existing `escapes the film directory` check reports it. A dangling symlink that points outside the film directory now gives `is a broken symlink`, not an escape error. No file outside the film directory is read.
- Any other `OSError`, `ValueError`, or `RuntimeError` gives `is not a valid path: <reason>`. This includes `ELOOP`, `EACCES`, and `ENOTDIR`.

### Assumptions
- Python 3.11 is not installed on this machine (installed: 3.10, 3.12, 3.13, 3.14). The new tests were run on 3.12.13, 3.13.14, and 3.14.4. They use only `os`, `pathlib`, and `unittest`, with no version-specific call.
- The unreadable-directory test uses an empty directory with mode 000, so the temporary directory removal succeeds. The test restores the mode in `addCleanup` and skips for `os.geteuid() == 0`. The user ID in this run was 1000.

### Follow-ups for human
- Python 3.11 was not run. Run the 4 checks once on 3.11 in CI.

### Test evidence
- RED -> GREEN:
  - RED command (6 new tests in `ShotInputValidationTest`): `python3 tests/compile-test.py <the 6 test ids>`, repeated with Python 3.13 and `python3.12`.
  - RED, Python 3.14.4: `Ran 6 tests`, `FAILED (failures=4)`. `test_generated_start_frame_symlink_with_hidden_loop_is_a_compile_error` (Case A) and `test_broken_symlink_at_a_generated_start_frame_is_a_compile_error` each gave `AssertionError: 0 != 1` in both modes. The old code compiled both inputs.
  - RED, Python 3.13.14: same result, `FAILED (failures=4)`, `AssertionError: 0 != 1`.
  - RED, Python 3.12.13: `FAILED (failures=5)`. The Case A and broken symlink tests failed in both modes: Case A gave the old `is not a valid path: Symlink loop from ...` text where the new `is a broken symlink` text is expected, and the broken symlink test gave `0 != 1`. `test_reference_through_a_regular_file_is_a_compile_error` (Case B) failed with `0 != 1`.
  - No RED on Python 3.14 and 3.13 for Case B (`test_reference_through_a_regular_file_is_a_compile_error`). The old code already gave an error there.
  - No RED for `test_reference_under_an_unreadable_directory_is_a_compile_error` on any version. The old strict resolve already raised `PermissionError` for this input. The test pins the behavior.
  - No RED for `test_missing_reference_in_a_missing_directory_does_not_exist` and `test_missing_reference_under_a_symlinked_directory_that_escapes_is_an_escape`. They pin existing behavior that the new code must keep.
  - Existing tests cover a missing generated start frame with no file (`test_i2v_consumer_of_a_composited_start_frame_depends_on_its_producer`, `test_safe_generated_start_frame_keeps_null_hash_and_producer_dependency`) and an escaping generated symlink (`test_generated_start_frame_symlink_outside_the_film_dir_is_an_escape`). They stay green.
  - GREEN: the same 6 tests -> `Ran 6 tests`, `OK` on 3.12.13, 3.13.14, and 3.14.4. Full `compile-test.py` -> `Ran 128 tests`, `OK` on all 3 versions.
- Root cause: `Path.resolve()` emulates the kernel in Python. The `FileNotFoundError` fallback to non-strict `resolve()` hid symlink loops and permission errors behind the first `ENOENT`. On Python 3.12, `resolve()` removed `..` after a regular file, which hides `ENOTDIR`.

## Fix 3 completion final verification (fresh runs from the repository root, Python 3.14.4)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 128 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 3 destination check

### Spec deviations
- none

### Tradeoffs accepted
- New helper `_check_start_frame_destination(film_dir, sid, errors)` in `compile_film.py`. It calls `_safe_reference_path` with the label `shot '<sid>' start frame destination` and returns `plates/<sid>_start.png`. The `composited_i2v` and `chain` branches call it once each, so the check runs once per shot.
- The helper does not hash the destination. `vid_start_frame`, `depends_on`, and the request hash are unchanged for a valid destination.

### Assumptions
- A later consumer shot keeps its own check through `_resolve_shot_reference`. The new check adds no consumer behavior.
- Python 3.11 is not installed on this machine. The checks ran on Python 3.14.4.

### Follow-ups for human
- Run the 4 checks once on Python 3.11 in CI.

### Test evidence
- New tests in `ShotInputValidationTest` (helper `_destination_shots` builds a `chain` shot `ka03` from `ka02`, or uses the `composited_i2v` shot `ka02`, with no later consumer):
  - `test_generated_start_frame_destination_symlink_outside_the_film_dir_is_an_escape`
  - `test_generated_start_frame_destination_broken_symlink_is_a_compile_error`
  - `test_generated_start_frame_destination_missing_or_regular_file_compiles`
  - `test_generated_start_frame_destination_hash_ignores_the_destination_file`
- RED command: `python3 tests/compile-test.py` with the 4 test ids above, before the production change.
  - Result: `Ran 4 tests`, `FAILED (failures=8)`.
  - The escape test failed for `chain` and `composited_i2v` in both modes (4 failures) with `AssertionError: 0 != 1`.
  - The broken symlink test failed for `chain` and `composited_i2v` in both modes (4 failures) with `AssertionError: 0 != 1`.
  - The old code compiled each input and emitted the destination without a check.
  - The missing, regular file, and hash tests passed in RED. They pin behavior that must stay unchanged.
- GREEN: the same 4 tests -> `Ran 4 tests`, `OK`.

## Fix 3 destination check final verification (fresh runs from the repository root, Python 3.14.4)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> `Ran 132 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> `Ran 2 tests`, `OK`.

## Fix 3 chain source check
### Tradeoffs accepted
- The `chain` branch in `compile_film.py` calls `_safe_reference_path(film_dir, f"clips/{chain_from}.mp4", f"shot '{sid}' chain source", errors)` when `chain_from` names an earlier shot. The call sits in the `else` of the existing `chain_from` checks, so an empty or unknown `chain_from` keeps its current single error.
- The check does not hash the clip. `vid_start_frame`, `depends_on`, and the request hash are unchanged for a valid project.
- No change to `_check_start_frame_destination`. One direct call is smaller than a generalized helper.

### Assumptions
- A missing upstream clip is valid, because the upstream clip can be pending.
- Python 3.11 is not installed on this machine. The checks ran on Python 3.14.4. The new tests also ran on Python 3.12.13.

### Follow-ups for human
- Run the 4 checks once on Python 3.11 in CI.

### Test evidence
- New tests in `ShotInputValidationTest` (helpers `_chain_shots` and `_make_clip` build a `chain` shot `ka03` from `ka02` and prepare `clips/ka02.mp4`):
  - `test_chain_source_clip_symlink_outside_the_film_dir_is_an_escape`
  - `test_chain_source_clip_symlink_loop_is_a_compile_error`
  - `test_chain_source_clip_broken_symlink_is_a_compile_error`
  - `test_chain_source_clip_missing_or_regular_file_compiles`
  - `test_chain_source_clip_hash_ignores_the_clip_file`
- RED command: `python3 tests/compile-test.py` with the 5 test ids above, before the production change.
  - Result: `Ran 5 tests`, `FAILED (failures=6)`.
  - The escape, loop, and broken symlink tests each failed in both modes (6 failures) with `AssertionError: 0 != 1`. The old code compiled each input and emitted the source without a check.
  - The missing, regular file, and hash tests passed in RED. They pin behavior that must stay unchanged.
- GREEN: the same 5 tests -> `Ran 5 tests`, `OK` on Python 3.14.4.
- Python 3.12.13: the same 5 tests, including the symlink loop test -> `Ran 5 tests`, `OK`. The loop gives a `COMPILE ERROR` and no traceback.

## Fix 3 chain source check final verification (fresh runs from the repository root, Python 3.14.4)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> `Ran 137 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> `Ran 2 tests`, `OK`.
