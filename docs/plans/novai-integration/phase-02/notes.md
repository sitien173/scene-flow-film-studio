<!-- refract-shared-version: 4.1.4 -->

# Phase 2 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Added `load_novai_fixture`, `build_models_doc`, and `write_models_json` helpers in `tests/compile-test.py` sourcing real fixtures from `tests/fixtures/novai/`.
- Updated `sample_bible()` to drop `rung`, `entity_id`, `rung_blocker`, and `voice`, and added `voice_descriptor` plus `voice_id` values drawn from `tests/fixtures/novai/get_model_audio.json` (`ICL_en_female_erica`, `ICL_en_male_henry1`).
- Added a minimal inert `normalize_model_constraints` stub returning empty constraint fields in `skills/film-studio/scripts/compile_film.py` so the RED normalization test fails on a behavioral `AssertionError` rather than `AttributeError`/`KeyError`.
- Adapted `test_lane_b_degradation_and_review_board_with_clip_qa` to remove Lane B rung mutations and `run.sh`/`movie.toml` checks while preserving its `clip_qa.py` and `build_review.py` checks.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- `sample_shots()` durations `8` and `6` are already valid for `seedance-2.5-3` (`4..30`).

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py` -> `Ran 9 tests in 6.988s — FAILED (failures=15)` (all behavioral `AssertionError`s: `normalize_model_constraints` returned empty durations `[] != [4..30]`, `google-veo-3.1` failed on legacy Rung 4 instead of missing duration, `extend` was not rejected as invalid mode, missing `models.json` was ignored, and model-constraint violation subtests failed on Rung 4 instead of duration/reference/first_frame/unknown model errors).
  - GREEN: pending Task 2.
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Implemented pure `normalize_model_constraints(raw)` in `skills/film-studio/scripts/compile_film.py` matching `spike.md` section 2 plus `image_mode_options` and `voice_options`.
- Determined model kind from `raw.get("output") or raw.get("type")` (necessary because `get_model_audio.json` has `"type": "giong-noi-ai"` and `"output": "audio"`), plus role checks for `defaults.video` and `defaults.image`.
- Auto-filled unset `required_params` from schema `"default"` values when present (such as `resolution: "480p"` on `seedance-2.5-3`), skipped `image_param` when image input is attached, and failed closed with `COMPILE ERROR` for any required param lacking both an explicit value and a schema default.
- Supported unambiguous `list[dict]` and `dict` forms for `combinations` validation and failed closed on any uninterpretable structure.
- Removed `RETIRED_MODELS`, `ACTIVE_VIDEO_MODELS`, `MODEL_REF_CAPS`, `VEOLITE_DURATIONS`, `select_model`, `render_run_sh`, `render_movie_toml`, `toml_str`, `shlex`, `quoted_credits`, `build/run.sh`, `build/movie.toml`, and `build/chain.jsonl`. Dropped `lane`, `rung`, `entity_id`, and `rung_blocker` checks from `validate_bible`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Rejecting `"auto"` as a pinned `server_id` in `models.json` aligns with `DESIGN.md` ("`"server": "auto"`: the server can change between the quote and the create").

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: (from Task 1) `python3 tests/compile-test.py` -> `Ran 9 tests in 6.988s — FAILED (failures=15)`.
  - GREEN: `python3 tests/compile-test.py` -> `Ran 9 tests in 9.786s — OK`.
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Emitted `<film>/build/requests.json` with `{"requests": [...], "rebill_ids": [...]}` covering `video`, `image` (`<id>_start` for `composited_i2v`), and `voice` (`<shot id>-vo<NN>` 01-based for `voiceover_post`) request kinds.
- Inserted verbatim `voice_descriptor` text into `slot_dialogue` (before formatted spoken lines, once per unique speaker per shot) when `audio_mode == "native_dialogue"`, preserving existing spoken-line prompt formatting and staying under `MAX_PROMPT_CHARS`.
- Computed canonical SHA-256 request hashes over `kind`, `model`, `server_id`, `params`, `image_param`, `reference_files` paths and content `sha256` values, `start_frame`, and `depends_on` request hashes; rejected URLs, absolute paths, and film-directory path traversal on reference paths; kept `media.json` completely outside compilation and hashing.
- Keyed `production.json["compiled_hashes"]`, `rebill_count`, and `rebill_ids` on request hashes (both in `--json` stdout and in `build/requests.json`), and ensured `--check-only` leaves build files and `production.json` untouched.
- Added shot-level guard rejecting models without derivable `durations` or `aspect_ratios` if a shot explicitly overrides `"model"` with an image/audio model.

### Spec deviations
- none

### Tradeoffs accepted
- For `i2v` shots using an existing `initial_frame` file on disk, `start_frame` records `{"path": "<initial_frame>", "source": "file", "sha256": "<hex or null>"}` so byte changes in the initial frame propagate into the request hash cleanly alongside `composited_i2v` and `chain`.

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_requests_json_modes_and_depends_on FilmStudioScriptsTest.test_compile_film_voiceover_post_voice_requests_and_validation FilmStudioScriptsTest.test_compile_film_voice_descriptor_insertion_and_requirement FilmStudioScriptsTest.test_compile_film_request_hashes_rebill_and_media_json_invariance FilmStudioScriptsTest.test_compile_film_integer_duration_type_preserved_in_requests` -> `Ran 5 tests in 1.002s — FAILED (failures=3, errors=2)` (`build/requests.json` missing, `voice_descriptor` absent from prompt, `rebill_count` `2 != 3`).
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_requests_json_modes_and_depends_on FilmStudioScriptsTest.test_compile_film_voiceover_post_voice_requests_and_validation FilmStudioScriptsTest.test_compile_film_voice_descriptor_insertion_and_requirement FilmStudioScriptsTest.test_compile_film_request_hashes_rebill_and_media_json_invariance FilmStudioScriptsTest.test_compile_film_integer_duration_type_preserved_in_requests FilmStudioScriptsTest.test_compile_film_fail_closed_video_no_duration` -> `Ran 6 tests in 3.039s — OK`.
- Root cause (bugfix only): none

## Fix 1

### Decisions made
- Updated `_fill_and_validate_params` in `skills/film-studio/scripts/compile_film.py` to accept `req_id` and `defaulted_params`, reject any unset required parameter carrying a truthy `only_if` condition with a `COMPILE ERROR` even when a schema `default` exists, continue filling non-conditional unset required parameters from schema `default`, and return `"defaulted_params"` (`[{"id", "param", "value"}]`) in `compile_project` / `--json` output across video, start-frame image, and voice requests.
- Added `VALID_AUDIO_MODES = {"native_dialogue", "voiceover_post", "silent_strip"}` and validated `production.json` `audio_mode` up front in `compile_project` so invalid values fail with `COMPILE ERROR` regardless of whether shots contain dialogue.
- Kept `start_frame` `source: "file"` with `"sha256"` for `i2v` shots supplied as local files and documented all three `start_frame.source` forms beside `_make_request` and at the `i2v` assignment.
- Added `MAX_NUMERIC_DURATION_RANGE = 1000` and `math.isfinite` bounds in `normalize_model_constraints`; numeric `duration`/`seconds` ranges with `max - min + 1 > 1000` return empty `durations` and `duration_param = None` so video models fail closed.
- Validated `entry["model"] == raw["id"]` and `entry["server_id"] == raw["server_id"]` in `load_and_validate_models`, emitting `COMPILE ERROR` naming both values on mismatch or missing string values; added `"server_id": "sv9"` to the synthetic `num-dur-video` raw fixture in `tests/compile-test.py`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Truthy `spec.get("only_if")` identifies a conditional parameter; omitted or null `only_if` is treated as unconditional.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_defaulted_params_reported_and_only_if_rejected FilmStudioScriptsTest.test_compile_film_audio_mode_validation FilmStudioScriptsTest.test_compile_film_i2v_start_frame_file_source_and_sha256 FilmStudioScriptsTest.test_compile_film_numeric_duration_range_cap FilmStudioScriptsTest.test_compile_film_models_entry_raw_mismatch` -> `Ran 5 tests in 1.244s — FAILED (failures=4)` (`defaulted_params` missing from `--json` output; invalid `audio_mode` exited 0; numeric duration range `1..1001` produced 1001 elements instead of `[]`; `entry["model"] != raw["id"]` exited 0; `i2v` `start_frame` `"file"` characterization test passed).
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_defaulted_params_reported_and_only_if_rejected FilmStudioScriptsTest.test_compile_film_audio_mode_validation FilmStudioScriptsTest.test_compile_film_i2v_start_frame_file_source_and_sha256 FilmStudioScriptsTest.test_compile_film_numeric_duration_range_cap FilmStudioScriptsTest.test_compile_film_models_entry_raw_mismatch` -> `Ran 5 tests in 2.751s — OK`.
  - Full checks: `python3 tests/spec-check.py` (66 OK, exit 0); `bash tests/check-bundled.sh` (OK, exit 0); `python3 tests/compile-test.py` (Ran 19 tests in 16.046s, OK, exit 0); `python3 tests/agent-and-install-test.py` (Ran 2 tests in 1.902s, OK, exit 0); `grep -n -i 'gflow\|omni-1.2\|veo-lite\|toml' skills/film-studio/scripts/compile_film.py` (0 matches, exit 1).
- Root cause (bugfix only): `_fill_and_validate_params` applied schema defaults unconditionally without checking `only_if` or reporting defaults; `audio_mode` was not checked against the allowed set; numeric duration ranges had no upper bound; `load_and_validate_models` trusted `entry["model"]` and `entry["server_id"]` without checking parity against `raw["id"]` and `raw["server_id"]`; the third `i2v` `start_frame` source `"file"` lacked builder documentation and explicit regression assertions.
