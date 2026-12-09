<!-- refract-shared-version: 4.1.4 -->

# Phase 2 Journal: Compiler validates against models.json and emits requests.json

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/novai-integration/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 3f5e8f3b-8160-4f4d-8152-6f209c549804; fix b61d1892-b783-4a4d-b53c-3fbce6f09fa5
- Review Job: 68ec356e-9d96-4c40-89c7-701297e9bea4
- Started: 2026-12-08T16:51:44+07:00
- Finished: 2026-12-08T17:12:00+07:00

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 2
- Started: 2026-12-08T16:51:44+07:00
- Finished: 2026-12-08T17:12:00+07:00
- Plan dir: docs/plans/novai-integration
## SUMMARY
Rewrote `skills/film-studio/scripts/compile_film.py` to normalize and validate models and shots strictly against `<film>/models.json`, emit `<film>/build/model_constraints.json` and `<film>/build/requests.json` with canonical SHA-256 request hashes, insert verbatim voice descriptors, and remove all hardcoded models and gflow/TOML emitters, with full offline test coverage in `tests/compile-test.py`.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| modified | skills/film-studio/scripts/compile_film.py | Implemented `normalize_model_constraints`, `models.json` loading and fail-closed validation, updated `validate_bible`, mode/constraint/combinations checks, `build/model_constraints.json` and `build/requests.json` output, canonical request hashing and rebill diffs, and voice descriptor insertion; removed hardcoded models and shell/TOML emitters. |
| modified | tests/compile-test.py | Added nov.ai fixture helpers (`write_models_json`), updated `sample_bible`, added constraint normalization, fail-closed, `extend`, model-constraint violation, `requests.json` mode/voice/chain, voice descriptor, request hash/media.json invariance, and rebill tests. |
| modified | docs/plans/novai-integration/phase-02/notes.md | Recorded Task 1, Task 2, and Task 3 decisions and RED -> GREEN test evidence. |
| modified | docs/plans/novai-integration/phase-02/journal.md | Filled META and appended `# EXTERNAL RESPONSE` under `## Implementation Response`. |
## NOTES
- docs/plans/novai-integration/phase-02/notes.md (`## Task 1`, `## Task 2`, `## Task 3`)
- Fresh verification counts: `grep` 0 matches; `tests/spec-check.py` 66 OK / 0 BAD; `tests/check-bundled.sh` exit 0; `tests/compile-test.py` 14 passed / 0 failed; `tests/agent-and-install-test.py` 2 passed / 0 failed.
## SPEC COMPLIANCE
- Meets Spec? YES: All Phase 2 requirements, invariants, RED -> GREEN task evidence, and `Done When` verification checks pass with zero hardcoded models or gflow/TOML references in `compile_film.py`.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 2 (Fix 1)
- Started: 2026-12-08T17:14:45+07:00
- Finished: 2026-12-08T17:22:12+07:00
- Plan dir: docs/plans/novai-integration
## SUMMARY
Fixed all five Phase 2 review findings in `skills/film-studio/scripts/compile_film.py` and added five regression tests in `tests/compile-test.py`, with all verification checks green.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| modified | skills/film-studio/scripts/compile_film.py | Blocked default-filling for `only_if` required params and added `"defaulted_params"` to `--json` output; enforced `VALID_AUDIO_MODES`; documented `i2v` `start_frame` `"file"` source beside `_make_request` and `i2v` builder; capped numeric duration ranges at `max - min + 1 <= 1000`; enforced `entry["model"] == raw["id"]` and `entry["server_id"] == raw["server_id"]`. |
| modified | tests/compile-test.py | Added five regression tests covering `defaulted_params`/`only_if`, `audio_mode` validation, `i2v` `start_frame` `"file"` source and `sha256`, numeric duration range cap at 1000, and `models.json` entry vs `raw` mismatch; added `"server_id": "sv9"` to the synthetic `num-dur-video` raw fixture. |
| modified | docs/plans/novai-integration/phase-02/notes.md | Appended `## Fix 1` with decisions, root causes, and RED to GREEN evidence. |
| modified | docs/plans/novai-integration/phase-02/journal.md | Appended Fix 1 `# EXTERNAL RESPONSE` block under `## Implementation Response`. |
## NOTES
- docs/plans/novai-integration/phase-02/notes.md (`## Fix 1`)
- Fresh verification counts: `python3 tests/spec-check.py` 66 OK / 0 BAD; `bash tests/check-bundled.sh` OK; `python3 tests/compile-test.py` 19 passed / 0 failed; `python3 tests/agent-and-install-test.py` 2 passed / 0 failed; `grep -n -i 'gflow\|omni-1.2\|veo-lite\|toml' skills/film-studio/scripts/compile_film.py` 0 matches.
## SPEC COMPLIANCE
- Meets Spec? YES: All five review findings are fixed with regression tests, behavioral RED to GREEN evidence, and fresh passing verification checks.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, skills/film-studio/scripts/compile_film.py, line 276 to 277: `_fill_and_validate_params` fills an unset required param from the schema default. For `seedance-2.5-3`, an unset `resolution` becomes `480p` without a user choice. The value enters the hash, so rebill stays correct. The spec says "every required_params entry must be set". Fix: write this behavior in notes.md and in SKILL.md, or require an explicit value. If you keep the fill, skip it for any param that has `only_if`.
  - non-blocking, skills/film-studio/scripts/compile_film.py, line 703 to 724: the code validates only `native_dialogue` and `voiceover_post`. Any other `audio_mode` value skips voice validation and creates no voice requests. Fix: add an `else` branch that reports a COMPILE ERROR for an unknown `audio_mode`.
  - non-blocking, skills/film-studio/scripts/compile_film.py, line 893: the `i2v` `start_frame` has the extra keys `source: "file"` and `sha256`. The spec lists only `path` and `source` with the values `request:<id>_start` or `clip_last_frame:...`. Fix: document the `file` source in notes.md before Phase 3 reads it.
  - non-blocking, skills/film-studio/scripts/compile_film.py, line 115: `range(ceil(lo), floor(hi) + 1)` has no upper bound. A large `max` value in a model schema allocates a large list. Fix: cap the span, for example at 1000 values, and treat a larger span as non-derivable.
  - non-blocking, skills/film-studio/scripts/compile_film.py, line 428: `entry["model"]` is not compared with `raw["id"]`. A mismatch sends a wrong model id into requests. Fix: report a COMPILE ERROR on mismatch.
- Scope checked: skills/film-studio/scripts/compile_film.py, tests/compile-test.py, docs/plans/novai-integration/phase-02/{notes,journal}.md, docs/plans/novai-integration/.handover.md (bookkeeping only)

**Facts**
- I read the full compiler at HEAD. I did not run any test. No suspected blocking defect needed a reproduction.
- The compiler is fail-closed on constraints. A video model without a derivable duration or aspect ratio produces a COMPILE ERROR that names the model. The same rule applies to an image model without an aspect ratio. Unparseable `combinations` also produce a COMPILE ERROR.
- The hash covers kind, model, server_id, params, image_param, reference paths with sha256, start_frame, and the hashes of `depends_on`. The code never reads `media.json`, so URLs cannot enter the hash.
- Reference paths reject URLs, absolute paths, and paths that leave the film directory. The check resolves symlinks first.
- The cinematography lint rules are still present: format trap, light journey, age trap, vanish trap, words per second, axis owner, shot id format, prompt length, valid moves, and valid scales.
- The compiler uses only the standard library and makes no network call.
- The removed symbols are gone. The grep acceptance check returns no output.

**Worker decisions**
- Rejecting `server_id` "auto": accepted. It is consistent with `strict: true` and the pinned `svN` form in the spec.
- Model kind from `raw.output` or `raw.type`: accepted. All 4 fixtures give a correct kind through either field. A video model in models.json that no shot uses still fails the compile if it lacks a duration. This is strict but fail-closed.
- Auto-fill of required params: see the first finding.

**Spec conformance**
The change meets the Phase 2 spec and all 3 acceptance criteria. The 5 findings are debt items and do not block the phase.

Coordinator decision: all 5 non-blocking findings fixed in FIX job b61d1892 with regression tests. Each is a local logic fix or documentation, so they close without re-review per review.md. Fresh checks after fix: grep exit 1 (no match); spec-check 0; check-bundled 0; compile-test 0 (19 tests); agent-and-install-test 0.


## Review Result

- Spec Status: PASS
- Quality Status: PASS
- Debt: none

## Final Checkpoint

- Phase base ref: refs/plans/novai-integration/phase-02/base
- Phase implementation ref: refs/plans/novai-integration/phase-02/impl
- Plan commit ref: refs/plans/novai-integration/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
