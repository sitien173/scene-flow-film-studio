<!-- refract-shared-version: 4.1.5 -->

# Phase 3 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Added `matches_axis_owner(subject, axis_owner, cast)` and `_base_key` in `compile_film.py`. One helper resolves both sides to a base key under the Phase 2 rule. Phase 4 can reuse it.
- Built `start_prompt` for `composited_i2v` only. It reuses `slot_style`, `slot_geometry`, `slot_cast`, and `slot_avoid`. A shared `setting_core` string removes acoustics from the start-frame setting.
- The `<sid>_start` request now uses `start_prompt`. The video prompt keeps 8 slots.
- Start-frame length error text: `shot '<sid>' start-frame prompt is <n> chars (limit 1400); ...`.
- Updated the old assertion in `test_compile_film_requests_json_modes_and_depends_on` that required the start prompt to equal the video prompt. That assertion encoded the contract that this task replaces.

### Spec deviations
- none

### Tradeoffs accepted
- A start-frame prompt is a subset of the video prompt, so a start-frame overflow always comes with a video-prompt overflow. Both errors appear.

### Assumptions
- A non-string scene `axis_owner` gives no axis phrase in Task 1 code. Task 2 reports it as an error.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 -m unittest tests/compile-test.py -k PromptStagingTest` -> `Ran 7 tests`, `FAILED (failures=6, errors=1)`. Examples: `AssertionError: 'Mara holds screen-left' not found in '... Mara on screen-left, camera fixed ...'`. `AssertionError: 0 != 1` for the missing `start_state` cases. `Regex didn't match: "shot 'ka02' start-frame prompt is ..."`. `AssertionError: "Start state: ..." not found` in the start prompt, which held the video prompt. The hash test failed with `'d5b1...' != 'aec7...'` for `ka02_start`. The one error is `AttributeError` for the missing helper `matches_axis_owner`. The other six are behavioral.
  - GREEN: `python3 -m unittest tests/compile-test.py -k PromptStagingTest` -> `Ran 7 tests`, `OK`. Full `python3 tests/compile-test.py` -> `Ran 58 tests`, `OK`.
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Added `_validate_setup`, `_check_setup_choice`, and `_validate_scenes`. `validate_bible` calls `_validate_setup` for each setup, so `--bible-only` checks setups. Wrong JSON types return a type error and stop the compile before the shot loop.
- Moved the setup `scale` and `optics` checks from the shot loop into `_validate_setup`. This avoids a duplicate error for each shot. The optics message text is unchanged.
- Removed the `"MS"` and `eye_level` defaults. Shot loop uses `.get(..., "")`.
- `_validate_scenes` runs in `_run_compile` after the shot-list check. It names the scene by `scene_id`, or by list index when `scene_id` is missing. `--bible-only` does not read `shots.json`, so it does not check scenes.
- Light journey uses one regex, `LIGHT_JOURNEY_RE`, built from `LIGHT_NOUNS`, `CLAUSE_BREAK_WORDS`, and `LIGHT_TRAVEL_RE.pattern`. Error text: `shot '<sid>' field <field> uses light travel '<match>'; ...`.
- Eyeline error text: `shot '<sid>' setup '<setup_id>' field eyeline must be <screen_left|screen_right> for primary_subject '<key>' at scale <scale>`.
- Optional setup fields treat JSON `null` as absent, the same as `_check_optional_str`.

### Spec deviations
- none

### Tradeoffs accepted
- A scene with an invalid `axis_owner` also triggers the existing setup and scene axis mismatch error in the shot loop. Both errors name the entity.

### Assumptions
- The eyeline check runs only when `primary_subject` is a key in `bible.cast`. An unknown `primary_subject` already has its own error.
- A setup `location` is not cross-checked against `bible.locations` in `validate_bible`. The shot loop keeps that check.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 -m unittest tests/compile-test.py -k PromptStagingTest` after adding the Task 2 tests -> failures in all new Task 2 tests that test behavior. Examples: `AssertionError: "scene 'sc01' field axis_owner must be a non-empty string" not found in "COMPILE ERROR: shot 'ka01' setup 'A_WIDE' breaks 180-degree axis_owner ..."`. `AssertionError: 0 != 1 : scale_missing should fail` and the same for each setup field case. `AssertionError: '. .' unexpectedly found in '... natural skin texture. . Setting: ...'`. `AssertionError: 0 != 1` for each light-journey failing sentence. `AssertionError: 'looking toward screen-left' not found`.
  - GREEN: `python3 -m unittest tests/compile-test.py -k PromptStagingTest` -> `Ran 16 tests`, `OK`. Full `python3 tests/compile-test.py` -> `Ran 67 tests`, `OK`.
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Removed `Mara seated screen-left` from `sample_bible()` geometry. It was the only fixture that named a character in geometry. Moved the position to `A_WIDE` framing: `Mara seated at the bench end nearest the lamp`.
- Added `test_compiled_prompts_are_free_of_blank_axis_and_people_in_geometry` and `test_phase3_docs_describe_setup_schema_and_people_free_geometry`.
- `cinematic-language.md`: added the setup schema table with 8 fields and a JSON example. Added the axis phrase rule, the eyeline rule, the light-journey rule, `start_state` as required, the start-frame prompt contents, the location prefix advice, and the editorial rule note. Replaced "gender-explicit prose" with the D2 adult descriptor wording. Removed the "(default)" note from `eye_level` because `angle` has no default.
- `agents/cinematographer.md` requires all setup fields and adds the beat table and same-setup cut table. `commands/shots.md` step 3 presents both tables at Gate 3. `agents/director.md`, `world-and-cast.md`, and `directorial-vision.md` say that geometry is people-free.

### Spec deviations
- none

### Tradeoffs accepted
- The doc test checks key phrases, not full prose. It cannot prove that the docs read well.

### Assumptions
- `shots.md` has no step 4, so the new text stays inside step 3.

### Follow-ups for human
- Review the new prose in `cinematic-language.md` and `cinematographer.md` for tone.

### Test evidence
- RED -> GREEN:
  - RED: `python3 -m unittest tests/compile-test.py -k test_compiled_prompts_are_free -k test_phase3_docs` -> `Ran 2 tests`, `FAILED (failures=2)`. `AssertionError: Regex matched: 'Mara' matches '\\bMara\\b' in 'oak workbench ... Mara seated screen-left.' : ka01 geometry names cast Mara`. `AssertionError: Regex didn't match: '(?m)^\\|\\s*`location`\\s*\\|'` for the missing schema table.
  - GREEN: `python3 -m unittest tests/compile-test.py -k PromptStagingTest` -> `Ran 18 tests`, `OK`.
- Root cause (bugfix only): none

## Final verification
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 69 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 1

### Changes
- `compile_film.py`: new `_shot_text` reads `start_state` and `action`. Missing or `null` gives an empty string, a string is stripped, other types give `shot '<sid>' field <field> must be a string`.
- `compile_film.py`: `LIGHT_JOURNEY_RE` now requires the light noun to be the subject of the travel verb. Only nothing, up to 2 `-ly` adverbs, or one prepositional phrase (at most 2 words) then up to 2 `-ly` adverbs may sit between them. Clause breaks still stop a match.
- `compile_film.py`: `plate_key` is read as `setup.get("plate_key") or ""`. `optics` and `eyeline` reads already treated `null` as absent.
- `cinematic-language.md`: light journey rule text matches the new regex.
- `tests/compile-test.py`: 3 new tests and 2 extended case lists in `PromptStagingTest`.

### Spec deviations
- none

### Tradeoffs accepted
- A `composited_i2v` shot with a non-string `start_state` reports both the type error and the `is required` error. Both are true.

### Assumptions
- The `optional_missing` and `optional_null` cases check that no compiled prompt contains `None`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py PromptStagingTest` -> `Ran 21 tests`, `FAILED (failures=13)`. Light journey: `From the shadows Mara rises` gave `uses light travel 'shadows Mara rises'`, `The light catches Mara rising from the bench` gave `uses light travel 'light catches Mara rising'`, and `sunlight from the window slowly sweeps across the floor` was accepted (`0 != 1`). Null shot fields: `null`, int, and list in `start_state` and `action` compiled (`0 != 1`), and `start_state: null` on `ka01` gave `Action: None. Mara sets ...`.
  - RED: `python3 tests/compile-test.py PromptStagingTest.test_null_optional_setup_fields_are_absent` -> `FAILED (failures=1)`, `AssertionError: 0 != 1`. A `null` `plate_key` resolved to a plate named `None`.
  - The `t2v` case with `null` `plate_key`, `optics`, and `eyeline` and the `ka02` `start_state` hash test passed before the fix. They are characterization tests that guard the behavior.
  - GREEN: `python3 tests/compile-test.py PromptStagingTest` -> `Ran 21 tests`, `OK`.
- Root cause: `str(...)` on a `None` value gives the text `None`. The light regex allowed any 3 words between noun and verb, so actor motion matched.

### Final verification
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 72 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.

## Fix 2

### Summary
- Replaced `LIGHT_JOURNEY_RE` with `_light_journey_match(text) -> str | None` in `compile_film.py`. The function follows the 6-step algorithm of the fix prompt: clause split, word tokens, light tokens, object-of-preposition skip, forward match (optional prepositional phrase, up to 2 auxiliaries or `ly` tokens, travel verb through `LIGHT_TRAVEL_RE.match`).
- Removed `LIGHT_JOURNEY_RE`, `CLAUSE_BREAK_WORDS`, `_NOT_BREAK_WORD`, `_LY_ADVERBS`, and `_LIGHT_PHRASE`. `LIGHT_TRAVEL_RE` and the `lighting_states` check are unchanged.
- Updated the light journey rule in `cinematic-language.md`: narrow pattern check, light noun as subject of a travel verb, no check after a preposition, authors keep light steady in all prose, 2 failing and 2 passing examples.

### Spec deviations
- none

### Tradeoffs accepted
- The prepositional phrase tries 1 token and 2 tokens, because `a shaft of light travels down the wall` needs 1 token (`light`) and `from the lamp creeps` needs 2. The prompt says "1 or 2 tokens".
- The error text keeps `{match!r}`, so a match with a double quote or an apostrophe could show different quote marks. No table row has that.

### Assumptions
- The prompt table rows are the full acceptance set. The test lists `LIGHT_FAILING` and `LIGHT_PASSING` hold them.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py` with the new table and `test_light_journey_match_unit` before the code change -> `FAILED (failures=8, errors=22)`. Behavioral failures through compile: `In the light of dawn Mara rises` gave `uses light travel 'light of dawn Mara rises'` (`1 != 0`), and `The light is moving across the bench` and `the glow keeps rising` were accepted (`0 != 1`), in `action` and `start_state`. The unit test errors were `AttributeError` because `_light_journey_match` did not exist. Those errors are not behavioral evidence.
  - GREEN: `python3 tests/compile-test.py` -> `Ran 73 tests`, `OK`.
- Root cause: the regex let the forward phrase consume the actor name after `of dawn`, and it did not allow auxiliaries. A regex cannot test whether the light noun is an object of a preposition.

### Final verification
- `python3 tests/spec-check.py` -> exit 0, 83 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py` -> exit 0, `Ran 73 tests`, `OK`.
- `python3 tests/clip-check-test.py` -> exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py` -> exit 0, `Ran 2 tests`, `OK`.
