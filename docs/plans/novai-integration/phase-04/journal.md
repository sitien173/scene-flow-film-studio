<!-- refract-shared-version: 4.1.4 -->

# Phase 4 Journal: clip_check.py replaces clip_qa.py

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/novai-integration/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 44c00428-658e-4941-a01c-5134551230da; fix 21d1958c-7880-4c8e-97f2-f509002614a9
- Review Job: e793cdc0-11db-43a3-ad40-f119b166f0f0
- Started: 2026-12-08T17:52:37+07:00
- Finished: 2026-12-08T18:03:29+07:00

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 4
- Started: 2026-12-08T17:52:37+07:00
- Finished: 2026-12-08T18:03:29+07:00
- Plan dir: docs/plans/novai-integration
## SUMMARY
Implemented first-party stdlib-only `skills/film-studio/scripts/clip_check.py` with synthetic `ffmpeg` tests in `tests/clip-check-test.py`, updated `skills/film-studio/scripts/build_review.py` to read `clip_check.json` without legacy motion/face/sync wording, and replaced the `clip_qa` test in `tests/compile-test.py`.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Created | `skills/film-studio/scripts/clip_check.py` | First-party stdlib `ffprobe`/`ffmpeg` clip QA, 11-key JSON report, `--final` parity gate, and 1 fps 4-column contact strip writer |
| Created | `tests/clip-check-test.py` | Synthetic `ffmpeg` unittest suite covering all 11 keys, black/freeze/aspect/AV-mismatch/silent/audio-only clips, `--final`, `--strip`, schema 2 aspect default, packet fallback, exit codes, and `SKIP: ffmpeg not found` |
| Modified | `skills/film-studio/scripts/build_review.py` | Switched from `motion.json`/`motion_face.json` to `clip_check.json` metrics and removed all motion, face, and sync wording while preserving VND display and schema 2 enforcement |
| Modified | `tests/compile-test.py` | Removed `CLIP_QA` constant and replaced `test_lane_b_degradation_and_review_board_with_clip_qa` with `test_clip_check_and_review_board` |
| Modified | `docs/plans/novai-integration/phase-04/notes.md` | Recorded Task 1, Task 2, and Task 3 decisions, scope note, and RED->GREEN evidence |
| Modified | `docs/plans/novai-integration/phase-04/journal.md` | Filled META and appended Implementation Response |
## NOTES
- `phase-04/notes.md` (`## Task 1`, `## Task 2`, `## Task 3`); fresh checks: `python3 tests/clip-check-test.py` -> 8 OK, 0 skipped; `python3 tests/spec-check.py` -> 66 OK, 0 BAD; `bash tests/check-bundled.sh` -> exit 0; `python3 tests/compile-test.py` -> 30 OK; `python3 tests/agent-and-install-test.py` -> 2 OK; `grep -n 'shell=True' skills/film-studio/scripts/clip_check.py` -> 0 matches; `grep -rn 'clip_qa\|motion_face\|sync_lag' skills/film-studio/scripts tests/*.py` -> 0 matches
## SPEC COMPLIANCE
- Meets Spec? WITH_DEBT: All Phase 4 script and test criteria pass; the broad `grep -rn 'clip_qa\|motion_face\|sync_lag' skills/film-studio tests` matches only out-of-scope Phase 5 docs (`skills/film-studio/SKILL.md`, `skills/film-studio/references/assembly-and-review.md`, `skills/film-studio/references/directorial-vision.md`) and Phase 6 `tests/bundled.sha256`, logged in `phase-04/notes.md`.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 4 (Fix 1)
- Started: 2026-12-08T18:08:05+07:00
- Finished: 2026-12-08T18:13:27+07:00
- Plan dir: docs/plans/novai-integration
## SUMMARY
Fixed all 4 Phase 4 review findings with RED->GREEN regression tests: empty clips directories exit 2 without writing `clip_check.json`, ffmpeg analysis and strip timeouts scale as `max(120, 4 * duration_s + 60)`, review strip paths are URL-encoded before HTML escaping, and 90/270-degree rotated video streams swap `width` and `height` before `aspect_ok`.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/clip_check.py` | Rejected clips directories with no `*.mp4` with one-line error and exit 2; added `ffmpeg_timeout_s` scaling `max(120, 4 * duration_s + 60)` for analysis and strip runs; added `_stream_rotation_degrees` and `resolve_video_dimensions` swapping `width`/`height` on 90/270 rotation before `aspect_ok` |
| Modified | `skills/film-studio/scripts/build_review.py` | Added `_format_strip_src` applying `urllib.parse.quote(strip_rel, safe="/")` before `html.escape` for review strip `<img>` `src` |
| Modified | `tests/clip-check-test.py` | Added regression tests for empty/non-mp4 clips directories, `ffmpeg_timeout_s` scaling and `_run_tool` timeout propagation, and rotated stream dimension swapping before `aspect_ok` |
| Modified | `tests/compile-test.py` | Added `test_build_review_url_encodes_strip_path` covering spaces and `#` in review strip paths and `_format_strip_src` |
| Modified | `docs/plans/novai-integration/phase-04/notes.md` | Appended `## Fix 1` with decisions, root causes, and RED->GREEN evidence |
| Modified | `docs/plans/novai-integration/phase-04/journal.md` | Appended Fix 1 `# EXTERNAL RESPONSE` block |
## NOTES
- `phase-04/notes.md` (`## Fix 1`); fresh checks: `python3 tests/clip-check-test.py -v` -> 11 OK (0 skipped); `python3 tests/spec-check.py` -> 66 OK, 0 BAD; `bash tests/check-bundled.sh` -> exit 0; `python3 tests/compile-test.py` -> 31 OK; `python3 tests/agent-and-install-test.py` -> 2 OK; `grep -n 'shell=True' skills/film-studio/scripts/clip_check.py` -> 0 matches
## SPEC COMPLIANCE
- Meets Spec? YES: All 4 review findings are fixed with behavioral RED->GREEN regression tests and all 6 requested checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, `skills/film-studio/scripts/clip_check.py:458`: A clips directory with no `*.mp4` files writes `{"clips": {}}` and exits 0, because `all([])` is true. I reproduced this on an empty directory. Fix: exit 1 or 2 with a one-line error when `clips_map` is empty, so a missing render does not look like a pass.
  - non-blocking, `skills/film-studio/scripts/clip_check.py:21`: `FFMPEG_TIMEOUT_S = 120` is fixed. A long assembled cut checked with `--final` can exceed it during blackdetect and freezedetect decoding. The script then exits 2 with a timeout error. Fix: scale the timeout with `duration_s`, or allow an override.
  - non-blocking, `skills/film-studio/scripts/build_review.py:149`: The strip `src` is HTML-escaped but not URL-encoded. A shot id with `#`, `?`, or a space gives a broken image link. This pattern existed before this change. Fix: apply `urllib.parse.quote` to `strip_rel` before `html.escape`.
  - non-blocking, `skills/film-studio/scripts/clip_check.py:287`: Width and height ignore the rotation metadata of the stream. A rotated clip gets the wrong `aspect_ok`. Fix: swap the values when ffprobe reports a rotation of 90 or 270, or document the limit.
- Scope checked: `skills/film-studio/scripts/clip_check.py`, `skills/film-studio/scripts/build_review.py`, `tests/clip-check-test.py`, `tests/compile-test.py`, and the `docs/plans/novai-integration/phase-04/` records.

**Facts**
- `clip_check.py` calls ffmpeg and ffprobe with argument lists, a timeout on each call, and no `shell=True`.
- It uses only the standard library.
- It returns exit codes 0, 1, and 2 as the spec requires.
- It returns exactly the 11 per-clip keys.
- The pass rules and the `--final` parity gate follow the spec.
- The aspect default is read only from a schema 2 `production.json`.
- The parser handles `black_start` and `black_end` on one line and on separate lines.
- It handles the `lavfi.freezedetect.` prefix.
- It closes an open black or freeze segment at `duration_s` when the input ends.
- The contact strip works as specified. A 9 s clip gave a 1280 by 540 PNG, which is 4 columns and 3 rows of 320 by 180 cells.
- A clip shorter than 0.5 s goes through a fallback frame path.
- Strip and JSON writes are atomic.
- A line-by-line comparison found no line of more than 30 characters shared with `skills/video-production/clip_qa.py`. The script is first-party.
- `build_review.py` escapes `sid`, the strip path, and the metrics line with `html.escape`.
- It rejects absolute strip paths, `..` segments, and paths outside the clips directory.
- It no longer reads `motion.json` or `motion_face.json`. The VND display and schema refusal are unchanged.
- `tests/compile-test.py` removes the `CLIP_QA` constant. It skips the test, not passes it, when ffmpeg is missing.
- `tests/clip-check-test.py` prints `SKIP: ffmpeg not found` and exits 0 without claiming a pass when ffmpeg is missing.
- The Coordinator's results show the grep checks clean, 8 tests OK in `clip-check-test.py`, and all four repository checks at exit 0.

**Inference**
- The change meets the specification and the acceptance criteria. No correctness or security defect was found.

Coordinator decision: the 4 findings were fixed in 21d1958c with regression tests. They are local logic fixes, so they close without re-review. Fresh checks after the fix: shell=True grep exit 1; clip-check-test 0 (11 tests); spec-check 0; check-bundled 0; compile-test 0 (31 tests); agent-and-install-test 0. Coordinator decision: the plan acceptance grep over all of skills/film-studio was too broad. Doc matches are Phase 5 scope, and tests/bundled.sha256 is Phase 6 scope. The final audit runs the full grep.


## Review Result

- Spec Status: PASS
- Quality Status: PASS
- Debt: none

## Final Checkpoint

- Phase base ref: refs/plans/<slug>/phase-<NN>/base
- Phase implementation ref: refs/plans/<slug>/phase-<NN>/impl
- Plan commit ref: refs/plans/<slug>/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
