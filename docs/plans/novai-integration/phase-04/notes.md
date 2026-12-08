<!-- refract-shared-version: 4.1.4 -->

# Phase 4 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Created `tests/clip-check-test.py` covering all 11 per-clip JSON keys, normal 16:9 4 s and silent 5 s clips (1-row and 2-row 4-column strips), 2 s middle black segment, 2 s end-of-clip freeze (verifying end-at-`duration_s`), 9:16 vs 16:9 aspect check, 0.5 s AV duration mismatch in directory mode vs `--final` parity gate, `--strip` single-file and directory modes, default aspect lookup from schema 2 `production.json` (and null fallback when absent or schema 1), packet-timestamp duration fallback, exit code 2 for usage/missing tools, and top-level `SKIP: ffmpeg not found` guard.
- Created a minimal inert stub of `skills/film-studio/scripts/clip_check.py` so Task 1 RED fails on behavioral assertions rather than `FileNotFoundError`/`ImportError`.

### Spec deviations
- none

### Tradeoffs accepted
- Synthetic clips use portable `libx264` + `aac` at `320x180` / `180x320` (24 fps) so tests run deterministically across platforms in ~5 s without GPU dependencies.

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/clip-check-test.py` -> `Ran 7 tests in 5.557s; FAILED (failures=5, errors=2)` (`AssertionError: 1 != 0 : error: clip_check.py not yet implemented`, `AssertionError: unexpectedly None`, `AssertionError: 1 != 2`, `FileNotFoundError` for `clip_check.json`, `JSONDecodeError` on empty stdout)
  - GREEN: completed in Task 2 below
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Implemented `skills/film-studio/scripts/clip_check.py` using Python 3.11+ standard library only (`argparse`, `json`, `math`, `os`, `re`, `shutil`, `stat`, `subprocess`, `sys`, `tempfile`, `pathlib`).
- Chained `blackdetect=d=0.5:pic_th=0.98,freezedetect=n=0.003:d=1.0` in a single `ffmpeg` analysis pass with `-an -f null -` and `-loglevel info`; closes open freeze (or black) segments at `duration_s` when no end marker appears before EOF.
- Used `ffprobe -show_format -show_streams` with packet-timestamp fallback (`-show_entries packet=pts_time,dts_time,duration_time`) when a stream omits `duration`.
- Generated 1 fps contact strips (`<stem>_1fps.png`) atomically using `fps=1,scale=320:-2,tile=4xR` (`R = max(1, ceil(duration_s / 4))`), with a first-frame `scale=320:-2,tile=4x1` fallback for clips shorter than 0.5 s where `fps=1` outputs zero frames.
- Wrote `<clips_dir>/clip_check.json` atomically preserving file mode / umask (`0o644 & ~umask`).
- All `ffprobe` and `ffmpeg` calls use argument lists with explicit timeouts (`FFPROBE_TIMEOUT_S = 60`, `FFMPEG_TIMEOUT_S = 120`) and never `shell=True`.

### Spec deviations
- none

### Tradeoffs accepted
- In `write_contact_strip`, leaving the newly created `NamedTemporaryFile` in place for `ffmpeg -y` avoids a temp-file unlink TOCTOU race while still detecting zero-frame runs via `st_size == 0`.

### Assumptions
- Relative `strip_path` is `<stem>_1fps.png` (relative to `<clips_dir>`, beside `clip_check.json`).

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/clip-check-test.py` -> `Ran 7 tests in 5.557s; FAILED (failures=5, errors=2)` (recorded in Task 1)
  - GREEN: `python3 tests/clip-check-test.py -v` -> `Ran 8 tests in 18.977s; OK` (0 skipped); plus `env PATH=/nonexistent /usr/bin/python3 tests/clip-check-test.py` -> `SKIP: ffmpeg not found` (exit 0)
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Removed `CLIP_QA` constant and replaced `test_lane_b_degradation_and_review_board_with_clip_qa` with `test_clip_check_and_review_board` in `tests/compile-test.py`, synthesizing both a passing 16:9 clip (`ka01.mp4`) and a failing 9:16 clip (`ka02.mp4`), running `clip_check.py` without `--aspect` (exercising schema 2 `production.json` aspect inheritance), and asserting all new review metrics and absence of legacy wording.
- Updated `skills/film-studio/scripts/build_review.py` to read `<film>/clips/clip_check.json` instead of `motion.json` and `motion_face.json`, format `duration_s`, `width x height`, `aspect_ok`, `av_duration_delta_s`, `black` count, `freeze` count, and `pass`, resolve `strip_path` safely inside `<film>/clips/`, and remove all `motion`, `face`, and `sync` wording while preserving VND display and `schema_version == 2` refusal.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- `build_review.py` validates `strip_path` from `clip_check.json` stays within `<film>/clips/` and falls back to `<sid>_1fps.png` when present (e.g., after `--strip`).

### Follow-ups for human
- The `Done When` grep `grep -rn 'clip_qa\|motion_face\|sync_lag' skills/film-studio tests` still matches out-of-scope Phase 5 documentation (`skills/film-studio/SKILL.md`, `skills/film-studio/references/assembly-and-review.md`, `skills/film-studio/references/directorial-vision.md`) and Phase 6 upstream checksum manifest (`tests/bundled.sha256`, required by `bash tests/check-bundled.sh`). Across all scripts and test code (`skills/film-studio/scripts` and `tests/*.py`), the grep returns zero matches.

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_clip_check_and_review_board` -> `Ran 1 test in 0.925s; FAILED (failures=1)` (`AssertionError: '320x180' not found` while legacy `frame_median`/`face_p10`/`sync_lag` appeared in HTML)
  - GREEN: `python3 tests/compile-test.py -v FilmStudioScriptsTest.test_clip_check_and_review_board FilmStudioScriptsTest.test_build_review_vnd_display_and_schema_refusal` -> `Ran 2 tests in 2.156s; OK`
- Root cause (bugfix only): none

## Fix 1

### Decisions made
- Finding 1 (`skills/film-studio/scripts/clip_check.py`): in `run_cli`, check `clip_paths = sorted(p for p in target.glob("*.mp4") if p.is_file())` and raise `UsageError` when empty for both default directory check mode and `--strip` directory mode, printing a one-line error to stderr, exiting `2`, and never writing `clip_check.json`.
- Finding 2 (`skills/film-studio/scripts/clip_check.py`): added `ffmpeg_timeout_s(duration_s)` returning `max(float(FFMPEG_TIMEOUT_S), 4.0 * duration_s + 60.0)` with safe fallback to `120.0` for negative/non-finite inputs, updated `_run_tool` timeout annotation to `int | float`, and wired `ffmpeg_timeout_s(duration_s)` into `detect_black_and_freeze` and both `write_contact_strip` calls.
- Finding 3 (`skills/film-studio/scripts/build_review.py`): added `_format_strip_src(strip_rel)` applying `urllib.parse.quote(strip_rel, safe="/")` before `html.escape` and used it for the review board strip `<img>` `src` attribute.
- Finding 4 (`skills/film-studio/scripts/clip_check.py`): added `_stream_rotation_degrees(stream)` and `resolve_video_dimensions(video_stream)` reading `side_data_list` `"rotation"` first then `tags` `"rotate"` (case-insensitive) and swapping `width` and `height` whenever rotation modulo 180 equals 90 (90, -90, 270, -270) before computing `aspect_ok`.

### Spec deviations
- none

### Tradeoffs accepted
- In `tests/compile-test.py`, because `compile_film.py` enforces `SHOT_ID_RE = ^[a-z]{2}\d{2}$` (no spaces), `test_build_review_url_encodes_strip_path` exercises `build_review.py` end-to-end with both a valid shot id (`ka01`) referencing a space/`#` `strip_path` in `clip_check.json` and a space-containing shot id (`ka 02`) in `shots.json` plus direct unit assertions on `build_review._format_strip_src`.

### Assumptions
- When `side_data_list` explicitly specifies `"rotation": 0`, it takes precedence over a stale `tags.rotate` entry, matching ffmpeg display-matrix precedence.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - Finding 1 RED: `python3 tests/clip-check-test.py ClipCheckTest.test_empty_clips_directory_exits_two_without_writing_json` -> `Ran 1 test in 0.140s; FAILED (failures=1)` (`AssertionError: 0 != 2 : expected exit 2, got 0:`)
  - Finding 1 GREEN: `python3 tests/clip-check-test.py -v ClipCheckTest.test_empty_clips_directory_exits_two_without_writing_json` -> `Ran 1 test in 0.323s; OK`
  - Finding 2 RED: `python3 tests/clip-check-test.py ClipCheckTest.test_ffmpeg_timeout_scales_with_duration` -> `Ran 1 test in 0.012s; FAILED (failures=1)` (`AssertionError: 120.0 != 124.0`)
  - Finding 2 GREEN: `python3 tests/clip-check-test.py -v ClipCheckTest.test_ffmpeg_timeout_scales_with_duration` -> `Ran 1 test in 0.012s; OK`
  - Finding 3 RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_build_review_url_encodes_strip_path` -> `Ran 1 test in 0.178s; FAILED (failures=1)` (`AssertionError: 'src="../clips/sub%20dir/ka01%20take%201%232_1fps.png"' not found` while unencoded spaces appeared in HTML)
  - Finding 3 GREEN: `python3 tests/compile-test.py -v FilmStudioScriptsTest.test_build_review_url_encodes_strip_path` -> `Ran 1 test in 0.185s; OK`
  - Finding 4 RED: `python3 tests/clip-check-test.py ClipCheckTest.test_video_rotation_swaps_dimensions_before_aspect_check` -> `Ran 1 test in 0.009s; FAILED (failures=1)` (`AssertionError: Tuples differ: (1920, 1080) != (1080, 1920) : expected swap for side_data_list rotation=90`)
  - Finding 4 GREEN: `python3 tests/clip-check-test.py -v ClipCheckTest.test_video_rotation_swaps_dimensions_before_aspect_check` -> `Ran 1 test in 0.008s; OK`
  - Full checks: `python3 tests/clip-check-test.py -v` -> `Ran 11 tests in 15.001s; OK`; `python3 tests/spec-check.py` -> 66 OK, 0 BAD; `bash tests/check-bundled.sh` -> exit 0; `python3 tests/compile-test.py` -> `Ran 31 tests in 21.929s; OK`; `python3 tests/agent-and-install-test.py` -> `Ran 2 tests in 0.743s; OK`; `grep -n 'shell=True' skills/film-studio/scripts/clip_check.py` -> 0 matches.
- Root cause (bugfix only):
  - Finding 1: `run_cli` iterated `target.glob("*.mp4")` without guarding an empty list, writing an empty `clip_check.json` and returning `0` via vacuously true `all(...)`.
  - Finding 2: `detect_black_and_freeze` and `write_contact_strip` hardcoded `timeout=FFMPEG_TIMEOUT_S` (120 s) regardless of clip length.
  - Finding 3: `render_review_html` passed `strip_rel` only to `html.escape`, leaving spaces and URI delimiters unencoded in the `<img>` `src` attribute.
  - Finding 4: `check_clip` read raw stream `width`/`height` without checking `side_data_list` `"rotation"` or `tags.rotate` for 90/270-degree orientation metadata.
