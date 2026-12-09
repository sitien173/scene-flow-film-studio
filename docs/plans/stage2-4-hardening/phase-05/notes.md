<!-- refract-shared-version: 4.1.5 -->

# Phase 5 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Added `_parse_script_dialogue`, `_ScriptConsumer`, and `_check_dialogue_consumption` to `compile_film.py`. The check runs once before the shot loop, over `shots_list` in order, so it needs no per-shot state.
- Removed the old substring check `wds not in script_text`. The ordered check replaces it.
- A dialogue line matches `^Name [ ... ]: words`. `Name` excludes `:`, `[`, and `]`. The bracket part may contain a colon. `script.md` is split on `\n` only, so the 1-based line number is stable.
- The name set is every cast key plus every `base_character` value, compared after NFC.
- Rows with empty `words` are skipped in consumption. Phase 4 already reports them.
- C1 applies: `silent_strip` skips consumption and the unconsumed-line check.
- C2 applies: the first consumption error returns at once, so later rows and the unconsumed-line check add nothing.
- C3 error texts are used exactly. The "expected" text is the remaining part of the current line with its original inner whitespace.
- Fixture changes in existing tests (each so that the test covers only its own subject):
  - `test_compile_film_i2v_start_frame_file_source_and_sha256`: the single shot has no dialogue, so it now writes `NO_DIALOGUE_SCRIPT` (new constant). The default script line would be unconsumed.
  - `test_primary_subject_without_plate_is_an_error_for_r2v_and_composited`: the passing `i2v` case uses `NO_DIALOGUE_SCRIPT` for the same reason.
  - `test_native_dialogue_speaker_must_be_on_screen` and `test_voiceover_post_allows_an_off_screen_speaker`: the script line now names the row speaker (new `_speaker_script` helper). The default `Mara:` line would not match a `Visitor` row.
  - `test_composited_start_frame_prompt_is_staged`: `ka02` repeats the `ka01` words, so the script repeats the line.
  - `test_compile_film_missing_voice_fields_reported_once_per_cast_key`: the script lines are now in shot order (`Mind the tide.` then `Keep the lantern steady.`), because `ka01` row 2 precedes `ka02`.
  - `bad_wps` case: the script is only the 12-word line (the old fixture appended it after the sample line, which no row consumed in order).

### Spec deviations
- none

### Tradeoffs accepted
- An unknown speaker (not in `bible.cast`) can add a consumption error next to the Phase 4 `not in bible.cast` error. Both are true statements about the input.

### Assumptions
- `script.md` has `\n` or `\r\n` line ends. `read_text` already translates `\r\n`.
- A cast key with spaces is a valid `Name`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py DialogueFidelityTest` (18 Task 1 tests) -> `Ran 18 tests ... FAILED (failures=12)`. Examples: `AssertionError: 0 != 1 : ['--check-only']: ` for wrong speaker, skipped text, out-of-order rows, partly consumed line, unconsumed line, and missing script. `AssertionError: "COMPILE ERROR: shot 'ka01' dialogue row 2 has no script.md dialogue line left to consume" not found in "COMPILE ERROR: shot 'ka01' dialogue line not verbatim in script.md: 'One more word.'\n"` for the extra row. The 6 positive cases (split line, repeated line, inventory line, bracket line, base name, `silent_strip`) passed at baseline and guard the new code.
  - GREEN: `python3 tests/compile-test.py DialogueFidelityTest` -> `Ran 18 tests ... OK`.
  - Full suite after the code change showed 5 existing tests with stale fixtures (`Ran 155 tests ... FAILED (failures=5)`). Fixture fixes above. Final full run in Task 3.
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Replaced `count_words` with `count_speech_units`, and removed `count_words`. Nothing else used it. Added `needs_speech_units`, `_is_syllable_char`, and `_is_word_char`.
- Rule order: a CJK ideograph, Hiragana, or Katakana `L*` character counts 1 and ends the open token. Other `L*`, `M*`, `N*` characters form tokens. `'` or `’` joins only when a word token is open and a non-syllable word character follows.
- `speech_units` type check is in `_validate_dialogue_types` (`type(v) is int and v >= 1`). `None`, `bool`, `str`, `float`, 0, and negatives give the C3 type error.
- A Thai, Lao, Khmer, or Myanmar row without `speech_units` adds the C3 error and adds 0 units, so it causes no extra density error.
- The density error uses the C3 text. `bad_wps` expectation changed from `wps` to `units/s`.

### Spec deviations
- none

### Tradeoffs accepted
- A lone apostrophe now counts 0. The old counter counted it as 1 word. No fixture has this input.

### Assumptions
- Chinese and Vietnamese counts in PLAN use case 3 are exact: 11 and 7. Tests assert both.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED (after a first run that raised `AttributeError: module 'compile_film' has no attribute 'count_speech_units'`, which is not a behavioral failure, I added the inert scaffold `count_speech_units = count_words`): `python3 tests/compile-test.py DialogueFidelityTest` -> `Ran 28 tests ... FAILED (failures=23)`. Examples: `AssertionError: 11 != 7` (Vietnamese), `AssertionError: 14 != 11` (Mandarin), `AssertionError: 0 != 4` (Katakana), `AssertionError: 3 != 2` (`Don’t stop.`), `AssertionError: 0 != 1 : ['--check-only']: ` for Thai, Lao, Khmer, Myanmar, and every wrong `speech_units` type, and `"... dialogue density 5.00 units/s exceeds 2.5 units/s (20 speech units in 4s); ..." not found in "... 5.00 wps exceeds 2.5 wps (20 words in 4s); ..."`.
  - Test correction before implementing: my expected count for `Don't stop, it's 3 o'clock.` was 6. The correct count is 5 (the old counter also gave 5). I fixed the test value.
  - GREEN: `python3 tests/compile-test.py DialogueFidelityTest` -> `Ran 28 tests ... OK`.
- Root cause (bugfix only): none

## Task 3

### Decisions made
- The use case 5 test (`test_voiceover_post_video_prompt_keeps_the_spoken_line_and_audio_stays_off`) characterizes existing behavior. It passed at once, so it has no RED. The compiler needed no change for D1.
- Doc tests (RED first) check one shared sentence, `characters speak on camera and move their lips`, in the 5 D1 files. They also check the D1 phrases, a regex that finds no "without on-camera lip-sync" claim in `skills/`, `agents/`, or `commands/`, the Pellegrino citation and the 4 rates, and the D3 and D10 phrases in `cinematic-language.md` and `agents/cinematographer.md`.
- `cinematic-language.md` section 6: item 2 now holds the ceiling, speech unit rules, basis, `speech_units`, and language scope. New item 6 holds the `script.md` line form and ordered consumption.
- `agents/script-breakdown.md` gets one bullet on the `Name` rule.
- `commands/qa.md` and `commands/shoot.md` are outside the file set. They say "visual lip-sync inspection" and make no "no lip-sync" claim, so they stay.

### Spec deviations
- none

### Tradeoffs accepted
- The ceiling text says `18..20` units at 8 s, kept from the old text.

### Assumptions
- none

### Follow-ups for human
- Debt from DESIGN D3 stays: age and format checks are English-only.

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py DialogueFidelityTest` (33 tests) -> `FAILED (failures=4)`: `AssertionError: 'characters speak on camera and move their lips' not found in ...`, `AssertionError: <re.Match object; span=(4250, 4276), match='without on-camera lip-sync'> is not None : skills/film-studio/references/directorial-vision.md`, `AssertionError: 'Pellegrino, Coupé, and Marsico' not found in ...`, `AssertionError: 'support the dialogue language' not found in ...`.
  - A second run failed on `'Stage 6 aligns it to the shot' not found`. I aligned the `directorial-vision.md` wording to D1.
  - GREEN: `python3 tests/compile-test.py DialogueFidelityTest` -> `Ran 33 tests ... OK`.
- Root cause (bugfix only): none

## Final checks (fresh runs, from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 170 tests`, `OK` (137 baseline + 33 new).
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.
- Byte-identity check (script in `/tmp`, outside the repo): the compiler at base `HEAD` and the new compiler wrote the same `build/` files (`requests.json`, 2 prompts, and 1 more file, 4 files) for 4 valid fixtures: `voiceover_post`, `native_dialogue`, and `silent_strip` with `sample_shots`, and a 2-row `voiceover_post` shot. All 4 were identical, so prompts and request hashes did not change.

## Fix 1

### Decisions made
- `speech_units: null` means absent. `_validate_dialogue_types`, the density sum, and the Thai, Lao, Khmer, and Myanmar rule use `row.get("speech_units") is not None`.
- Density compares `spoken_units > MAX_WPS * dur` (exact `int` and `float` comparison). The error text formats `Decimal(spoken_units) / dur` with `.2f`, so no float overflow occurs. `from decimal import Decimal` is the only new import.
- `SCRIPT_DIALOGUE_RE` is replaced by `SCRIPT_LINE_TAIL_RE` (`\s*(?:\[[^\]]*\]\s*)?:\s*(\S.*)`, no touching whitespace parts) plus `_script_names` (NFC cast keys and `base_character` values, longest first) and `_parse_script_line` (`startswith(name)`, then the tail match from `len(name)`). A name ends at the name boundary because the tail must start with whitespace, `[`, or `:`. A name with brackets, such as `Mara [Retired]`, wins over `Mara` by length.
- `_check_dialogue_consumption` checks for any dialogue row before it skips blank `words`, so the C3 missing-script error comes first. The Phase 4 `field words is empty` error stays.
- `_read_script_text` reads with `utf-8-sig`. Bad bytes still give `script.md is not valid UTF-8: ...`.
- `DialogueFidelityTest._run` now asserts that `build/requests.json` exists after a successful writing compile. The voiceover test and the NFD output test skip payload checks only for `--check-only`.
- Docs: `cinematic-language.md` Speaker bullet and `agents/cinematographer.md` Script lines bullet. The Phase 4 validator is unchanged. The dialogue loop still strips outer whitespace from `words` (rejected finding, out of scope).

### Spec deviations
- none

### Tradeoffs accepted
- `Decimal` rounds ties half-even from the exact quotient. `float` `.2f` rounds the binary value. The 2 differ only for quotients with an exact 3-decimal tie that binary floats cannot hold, such as `107/40`, which needs a 40 s shot. Normal values (`2.75`, `5.00`, `2.62`) are unchanged.

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py DialogueFidelityTest.<test>` for 13 tests -> `FAILED (failures=7, errors=1)`:
    - `test_null_speech_units_means_absent`, `..._uses_the_automatic_count`, `test_thai_row_with_null_speech_units_needs_speech_units` -> `COMPILE ERROR: ... field speech_units must be a positive integer`.
    - `test_huge_speech_units_gives_the_density_error_without_overflow` -> `OverflowError: integer division result too large for a float`.
    - `test_bracket_in_a_base_character_name_is_part_of_the_name` -> `[(1, 'Mara', 'Wait.')] != [(1, 'Mara [Retired]', 'Wait.')]`. `test_bracket_base_character_name_accepts_the_costume_cast_key` -> `expected Mara: "Wait."`.
    - `test_blank_words_row_still_reports_the_missing_script` -> missing-script error not found (only `field words is empty`).
    - `test_utf8_bom_does_not_hide_the_first_dialogue_line` -> `has no script.md dialogue line left to consume`.
    - `test_non_dialogue_line_with_long_whitespace_parses_quickly` (line of `Mara`, 20000 spaces, `!`) -> `timeout 20` killed it with no result (cubic time).
    - `test_run_helper_requires_requests_json_after_a_writing_compile`: with the helper condition temporarily set back to `if rc == 0 and req_path.is_file()`, `FAILED (failures=1)`. I then restored the new condition.
    - Guard tests that already passed: `test_density_boundary_is_exact`, `test_script_name_must_end_at_the_name_boundary`, `test_invalid_utf8_script_keeps_the_error`.
  - Existing test `test_speech_units_must_be_a_positive_integer` no longer lists `None` as a bad value.
  - GREEN: `python3 tests/compile-test.py DialogueFidelityTest` -> `Ran 46 tests ... OK`.
- Root cause: `null` was treated as present, float division overflowed on huge ints, the regex had overlapping `\s*` quantifiers, the name match was not longest-first, blank-words rows skipped the missing-script check, the BOM stayed in the first line, and the test helper skipped payload checks when the file was missing.

## Fix 1 final checks (fresh runs, from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 183 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 2
- Scope: bound `speech_units`, exact density comparison, padded names. Files: `compile_film.py`, `tests/compile-test.py`, `cinematic-language.md`, `agents/cinematographer.md`.
- RED command: `python3 tests/compile-test.py DialogueFidelityTest.test_speech_units_upper_bound_is_1000 DialogueFidelityTest.test_speech_units_must_be_a_positive_integer DialogueFidelityTest.test_huge_integer_duration_is_reported_without_overflow DialogueFidelityTest.test_density_error_with_a_large_duration_does_not_use_float DialogueFidelityTest.test_padded_base_character_does_not_replace_the_cast_key_name DialogueFidelityTest.test_padded_base_character_alone_is_not_a_script_name`
  - Result: `Ran 6 tests`, `FAILED (failures=11, errors=1)`.
  - `test_huge_integer_duration_is_reported_without_overflow` -> `OverflowError: int too large to convert to float` (`duration` 10**400).
  - `test_speech_units_upper_bound_is_1000` -> 1001 and `9 * 10**4299` gave the density error, not the bound error.
  - `test_speech_units_must_be_a_positive_integer` (updated text) -> old text `must be a positive integer` for `"5"`, 2.5, True, False, 0, -3, `[3]`.
  - `test_padded_base_character_does_not_replace_the_cast_key_name` -> `[(1, 'Mara ', 'Wait.')] != [(1, 'Mara', 'Wait.')]`.
  - `test_padded_base_character_alone_is_not_a_script_name` -> `[(1, 'Harbor ', 'Wait.')] != []`.
  - `test_density_error_with_a_large_duration_does_not_use_float` passed before the fix. It is a guard test.
- Fix 1: new constant `MAX_SPEECH_UNITS_PER_ROW = 1000`. `_validate_dialogue_types` reports `field speech_units must be an integer from 1 to 1000` for `bool`, non-int, below 1, or above 1000.
- Fix 2: the density check uses `Fraction(spoken_units) > Fraction(MAX_WPS) * dur`. The density text keeps `Decimal`, with no `float`. `MAX_WPS = 2.5` stays the single ceiling. The compile now reports `duration <n>s not in allowed durations` for `duration` 10**400.
- Fix 3: `_script_names` keeps only names that equal their own stripped NFC form. Longest-first matching and the name boundary stay.
- Test change: the old test `test_huge_speech_units_gives_the_density_error_without_overflow` is replaced, because 10**400 `speech_units` is now a type error. The bound test covers that input.
- Docs: `speech_units` rule is "an integer from 1 to 1000" in `cinematic-language.md` and `agents/cinematographer.md`.
- GREEN: same 6-test command -> `Ran 6 tests`, `OK`.

## Fix 2 final checks (fresh runs, from the repository root)
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 187 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.
