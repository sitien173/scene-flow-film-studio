# Phase 4: clip_check.py replaces clip_qa.py

## Goal & Outcome
- Plan Goal: Replace the Google Flow `gflow` backend of the film-studio plugin with nov.ai and remove all bundled gflow-cli upstream content, including `skills/video-production/clip_qa.py`.
- Phase Outcome: A first-party, standard-library-only `skills/film-studio/scripts/clip_check.py` performs mechanical clip QA with `ffprobe` and `ffmpeg`. `build_review.py` and the tests use it. No script or test in `skills/film-studio` or `tests` references `clip_qa`, `motion_face`, or `sync_lag`.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/novai-integration/phase-04/base`
- Prior State: Phases 2 and 3 rewrote `compile_film.py`, `new_film.py` (schema 2), `gate_state.py` (VND ledger), added `media_index.py`, and made `build_review.py` show VND. `build_review.py` still reads `<film>/clips/motion.json` and `<film>/clips/motion_face.json` (clip_qa outputs) and shows `frame_median` and lip-sync numbers per shot. The test `test_lane_b_degradation_and_review_board_with_clip_qa` in `tests/compile-test.py` runs `skills/video-production/clip_qa.py` through a `CLIP_QA` constant.
- Design: `docs/plans/novai-integration/DESIGN.md` section "`clip_check.py` contract". Do not read or copy code or text from `skills/video-production/`: this script must be first-party.
- Environment: `ffmpeg` 8.0.1 and `ffprobe` are at `/bin/`.

## Required end state

### CLI
- `python3 clip_check.py <clips_dir> [--aspect 16:9|9:16|1:1|4:3|3:4] [--json]`: checks every `*.mp4` directly in the directory, writes a 1 fps contact strip for each, and writes `<clips_dir>/clip_check.json` = `{"clips": {"<stem>": {...}}}`. Exit 0 when every clip passes, 1 when any clip fails, 2 on usage or tool errors.
- `python3 clip_check.py <file.mp4> --final [--aspect ...] [--json]`: checks one assembled cut, applies the final-cut parity gate, prints the JSON report, and writes no strip.
- `python3 clip_check.py --strip <clip.mp4|clips_dir>`: writes strips only.
- Aspect default: if `--aspect` is absent, read `aspect` from the `production.json` in the parent of the clips dir (or the parent of the final file's directory) when it exists and has `schema_version == 2`; otherwise `aspect_ok` is null and does not fail the clip.
- `ffmpeg` or `ffprobe` missing: exit 2 with a one-line error.

### Per-clip JSON keys (exactly these 11)
`has_video` (bool), `has_audio` (bool), `duration_s` (float, container duration), `width`, `height` (int), `aspect_ok` (bool or null; |w/h - target| / target <= 0.02), `av_duration_delta_s` (float or null: abs(video stream duration - audio stream duration); null without audio), `black_segments` (list of {"start_s","end_s"} from `blackdetect=d=0.5:pic_th=0.98`), `freeze_segments` (list of {"start_s","end_s"} from `freezedetect=n=0.003:d=1.0`), `strip_path` (relative path of `<stem>_1fps.png`, or null for --final), `pass` (bool).
- Clip `pass` = has_video and aspect_ok is not false and no black segment and no freeze segment.
- `--final` `pass` additionally requires: if has_audio, av_duration_delta_s <= 0.1.
- Stream durations: use stream `duration` from ffprobe; if absent, fall back to decoding packet timestamps with ffprobe. Parse ffmpeg filter output from stderr (`black_start`/`black_end`, `lavfi.freezedetect.freeze_start`/`freeze_end` or the freezedetect log lines); a freeze that runs to the end of the clip without an end marker ends at duration_s.

### Contact strip
`<stem>_1fps.png` beside the clip: one frame per second (`fps=1`), each scaled to 320 px wide, tiled row-major with 4 columns (`tile=4xR`, R = ceil(seconds / 4)), so cell k is second k. The `qa-reviewer` agent reads these.

### Safety
Call `ffprobe` and `ffmpeg` with argument lists, never `shell=True`, each with a timeout. Python 3.11+ standard library only.

### build_review.py
Read `<film>/clips/clip_check.json` instead of motion.json and motion_face.json. Per shot, show duration_s, width x height, aspect_ok, av_duration_delta_s, counts of black and freeze segments, and pass, plus the strip image when present. Remove all motion, face, and sync wording.

## Invariants & Boundaries
- Preserve: build_review.py VND display and schema_version refusal; all other scripts unchanged.
- Out of Scope: do not delete or edit anything under `skills/video-production/` or `skills/gflow-cli/` (Phase 6 deletes them). Docs, agents, commands, manifests are Phase 5 and 6.

## Files
Allowed production and test paths:
- `skills/film-studio/scripts/clip_check.py` (create)
- `tests/clip-check-test.py` (create)
- `skills/film-studio/scripts/build_review.py` (modify)
- `tests/compile-test.py` (modify: replace the clip_qa test)

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-04/notes.md`, `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-04/journal.md`

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `spike.md`, `.handover.md`, `prompt.md`, fixtures, other phases, dependencies, or secrets. No network.

## Tasks
- task-1: RED: write `tests/clip-check-test.py` (unittest, runnable as `python3 tests/clip-check-test.py`). In a temp dir, build synthetic clips with ffmpeg lavfi sources (`testsrc2` plus `sine` audio): a normal 4 s 16:9 clip with audio, a clip with 2 s of black (`color=black`) in the middle, a clip with a 2 s frozen section (for example `tpad=stop_mode=clone` or `loop`), a 9:16 clip checked against 16:9, and a file whose audio stream is 0.5 s shorter than its video. Assert each of the 11 keys, pass values, strip file existence and size, `clip_check.json` contents, exit codes, and the --final parity gate. If `ffmpeg` or `ffprobe` is missing, print `SKIP: ffmpeg not found` and exit 0 without claiming a pass.
- task-2: GREEN: implement `clip_check.py`.
- task-3: replace `test_lane_b_degradation_and_review_board_with_clip_qa` in `tests/compile-test.py` with a test that runs `clip_check.py` on a synthetic clip in a schema 2 film and checks the review board HTML; update `build_review.py`; remove the `CLIP_QA` constant.

## Done When
- The black clip and the frozen clip report `pass: false` with non-empty `black_segments` or `freeze_segments`.
- The mismatched clip checked with `--final` reports `pass: false`.
- `grep -rn 'clip_qa\|motion_face\|sync_lag' skills/film-studio tests` prints nothing.
- `grep -n 'shell=True' skills/film-studio/scripts/clip_check.py` prints nothing.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/clip-check-test.py` (new)
  - `python3 tests/spec-check.py` (Baseline: exit 0)
  - `bash tests/check-bundled.sh` (Baseline: exit 0)
  - `python3 tests/compile-test.py` (Baseline: exit 0)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`; write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-04/`. Leave Coordinator skills and Refract job submission to the Coordinator. Do not commit, stage, reset, or stash.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-04/journal.md`, then return that block and the matching status line from `erp.md`.
