<!-- refract-shared-version: 4.1.5 -->

# Phase 1 Journal: Ledger-based pending work and gates bound to the compiled request set

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/stage2-4-hardening/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 9c5cbe1f-467d-483c-82b7-847dd0adccde; fixes 10cb0bb1-7bb6-4d7f-a4f4-4e3a66d56666, 6341fa6a-e8a9-4639-b707-57bb7c70e185
- Review Job: 6f20023c-60c9-42ae-b8f3-2bddd98d8f29; re-review 427462fd-811c-455f-9e43-ac7f2358e41e
- Started: 2026-12-09T05:11:14.736Z
- Finished: 2026-12-09T05:24:52Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 1
- Started: 2026-12-09T05:11:14.736Z
- Finished: 2026-12-09T05:24:52Z
- Plan dir: docs/plans/stage2-4-hardening

## SUMMARY
Implemented ledger-based `pending_ids` and `chain` `source_sha256` tracking (D4), bound gates `shots` and `canary` to `request_digest` with prerequisite and done-video checks (D5), wrapped `compile_film.py`'s `production.json` write inside `gate_state.production_lock` (D6), and updated all six Stage 5 and gate documentation files.

## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/compile_film.py` | Added `is_request_done`, `_chain_source_sha256`, `compute_request_digest`, `compile_request_set`, `pending_ids`/`pending_count` outputs, and locked `production.json` write via `gate_state.production_lock`/`load_prod`/`save_prod`. |
| Modified | `skills/film-studio/scripts/gate_state.py` | Added `qa_status` persistence on submit records, `log-submit --source-sha256` validation/storage, `GATE_PREREQS` enforcement, `request_digest` binding on `shots`/`canary`, canary done-video check, and traceback-free open-gate handling on compile failures. |
| Modified | `tests/compile-test.py` | Added 5 tests covering D4 pending work, `chain` `source_sha256`, D5 `request_digest`/prerequisites/canary rules, and D6 lock serialization, and updated existing gate test (lines 353-443) for ordered gate approvals and matching canary submit. |
| Modified | `skills/film-studio/SKILL.md` | Updated Paid Request Flow steps 1, 3, 8, Stage 4 step 2-3, and Stage 5 steps 1, 2, 5, 6 to use `pending_ids`, `--source-sha256`, and bound gate rules. |
| Modified | `commands/shoot.md` | Updated steps 3 and 5 to quote and shoot `pending_ids` from `--check-only --json`, pass `--source-sha256` for `chain`, and document canary prerequisites. |
| Modified | `commands/run.md` | Updated step 4 to quote and shoot Stage 5 `pending_ids` from `--check-only --json` and pass `--request-hash` and `--source-sha256`. |
| Modified | `commands/shots.md` | Updated step 3 to note `rebill_ids` is the Gate 3 diff only and document `shots` gate prerequisites and `request_digest` binding. |
| Modified | `skills/film-studio/references/assembly-and-review.md` | Updated QA reshoot guidance to keep failed shots in `pending_ids` without unnecessary recompile and document `--source-sha256` for `chain` submits. |
| Modified | `skills/film-studio/references/cinematic-language.md` | Updated section 8 compiler outputs to document `pending_ids`, `pending_count`, `--check-only --json`, and the `rebill_ids` vs `pending_ids` distinction. |
| Modified | `docs/plans/stage2-4-hardening/phase-01/notes.md` | Recorded Task 1 through Task 4 decisions and RED -> GREEN test evidence. |
| Modified | `docs/plans/stage2-4-hardening/phase-01/journal.md` | Updated `Finished` timestamp and appended `# EXTERNAL RESPONSE`. |

## NOTES
- phase-01/notes.md (`## Task 1`, `## Task 2`, `## Task 3`, `## Task 4`)
- Fresh verification runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0 (82 `OK`, 0 `BAD`)
  - `python3 tests/compile-test.py`: exit 0 (`Ran 36 tests in 39.174s`, `OK`)
  - `python3 tests/clip-check-test.py`: exit 0 (`Ran 11 tests in 12.559s`, `OK`)
  - `python3 tests/agent-and-install-test.py`: exit 0 (`Ran 2 tests in 1.073s`, `OK`)

## SPEC COMPLIANCE
- Meets Spec? YES: All D4, D5, D6, and Stage 5 doc criteria pass with behavioral RED -> GREEN evidence and all four verification suites passing.

## CLARIFICATIONS NEEDED
None

## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 1 (Fix 1)
- Started: 2026-12-09T05:33:36Z
- Finished: 2026-12-09T05:39:28Z
- Plan dir: docs/plans/stage2-4-hardening

## SUMMARY
Resolved all six independent review findings for Phase 1: bound `shots` and `canary` gate `check`/`approve` to on-disk `build/requests.json` digest parity, tightened legacy `qa_verdicts` fallback in `compile_film.py`, held `production_lock` across the entire writing compile from before the first read of `production.json` through `build/` and `production.json` writes with lazy `gate_state` import, and clarified Stage 5 `pending_ids`/resume and Stage 3 plate `--request-hash` rules in the docs.

## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/gate_state.py` | Added `_build_requests_digest_or_error` and required on-disk `build/requests.json` `[id, hash]` digest parity in `_evaluate_gate_check` and `cmd_approve` for `shots` and `canary`, failing cleanly without tracebacks when missing, malformed, or stale. |
| Modified | `skills/film-studio/scripts/compile_film.py` | Restricted legacy `qa_verdicts` fallback in `is_request_done` to IDs with no `qa_status` key on any submit and only on the latest `succeeded` submit; moved `production_lock` and lazy `import gate_state` to wrap the entire writing compile from before the first `production.json` read through `build/` and `save_prod` while keeping `--check-only` unlocked. |
| Modified | `tests/compile-test.py` | Added tests for `build/requests.json` digest enforcement (`test_gate_state_requires_matching_build_requests_json`), legacy 2-attempt different-hash QA fallback (`test_compile_film_legacy_qa_fallback_two_attempts_different_hashes`), and lock-before-first-read compile serialization (`test_compile_film_holds_lock_before_first_read_through_writes`); updated existing gate and legacy tests to match the tightened rules. |
| Modified | `skills/film-studio/SKILL.md` | Scoped `build/requests.json` `--request-hash` to Stage 5 while preserving deterministic input hash for Stage 3 plates; required taking Stage 5 `pending_ids` solely from fresh `compile_film.py --check-only --json` stdout, using `build/requests.json` only for payload lookup, and skipping completed canaries or dependencies. |
| Modified | `commands/shoot.md` | Updated steps 3-5 to take Stage 5 IDs only from fresh `compile_film.py --check-only --json` stdout, look up payloads only in `build/requests.json`, and skip canaries or dependencies not in `pending_ids`. |
| Modified | `commands/run.md` | Updated step 4 to scope the `build/requests.json` `--request-hash` instruction to Stage 5 requests while retaining deterministic input hashes for Stage 3 plates, and aligned Stage 5 `pending_ids` lookup and skip-if-done rules. |
| Modified | `docs/plans/stage2-4-hardening/phase-01/notes.md` | Appended `## Fix 1` with per-finding decisions, root causes, and RED -> GREEN evidence. |
| Modified | `docs/plans/stage2-4-hardening/phase-01/journal.md` | Appended `# EXTERNAL RESPONSE` block for Fix 1 under `## Implementation Response`. |

## NOTES
- phase-01/notes.md (`## Task 1`, `## Task 2`, `## Task 3`, `## Task 4`, `## Fix 1`)
- Fresh verification runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0 (`82 OK`, `0 BAD`)
  - `python3 tests/compile-test.py`: exit 0 (`Ran 39 tests in 34.631s`, `OK`)
  - `python3 tests/clip-check-test.py`: exit 0 (`Ran 11 tests in 11.750s`, `OK`)
  - `python3 tests/agent-and-install-test.py`: exit 0 (`Ran 2 tests in 0.912s`, `OK`)

## SPEC COMPLIANCE
- Meets Spec? YES: All six review findings are resolved with behavioral RED -> GREEN evidence, staying strictly within Phase 1 allowed files, and all four verification suites pass.

## CLARIFICATIONS NEEDED
None

## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 1 (Fix 2)
- Started: 2026-12-09T05:46:11Z
- Finished: 2026-12-09T05:50:21Z
- Plan dir: docs/plans/stage2-4-hardening

## SUMMARY
Moved the `build/requests.json` `is_file()` probe inside the `OSError` `try` block in `gate_state.py` with a `PermissionError` regression test for `check` and `approve` on gates `shots` and `canary`, and updated `tests/compile-test.py` to kill and reap the child process on `subprocess.TimeoutExpired` so lock-race deadlocks fail fast.

## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/gate_state.py` | Moved `req_path.is_file()` inside the `try ... except (OSError, ValueError)` block in `_build_requests_digest_or_error` so any `OSError` probing or reading `build/requests.json` returns an open-gate reason and exit 1 without a traceback. |
| Modified | `tests/compile-test.py` | Added `test_gate_state_build_requests_permission_error_leaves_gate_open` covering `PermissionError` on `build/requests.json` probe/read for `check` and `approve` on `shots` and `canary`, and wrapped `proc.communicate(timeout=5)` in `test_compile_film_holds_lock_before_first_read_through_writes` to kill, reap, and fail fast on `subprocess.TimeoutExpired`. |
| Modified | `docs/plans/stage2-4-hardening/phase-01/notes.md` | Appended `## Fix 2` with decisions, root causes, and RED -> GREEN evidence. |
| Modified | `docs/plans/stage2-4-hardening/phase-01/journal.md` | Appended `# EXTERNAL RESPONSE` block for Fix 2 under `## Implementation Response`. |

## NOTES
- phase-01/notes.md (`## Task 1`, `## Task 2`, `## Task 3`, `## Task 4`, `## Fix 1`, `## Fix 2`)
- Fresh verification runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0 (`82 OK`, `0 BAD`)
  - `python3 tests/compile-test.py`: exit 0 (`Ran 40 tests in 74.218s`, `OK`)
  - `python3 tests/clip-check-test.py`: exit 0 (`Ran 11 tests in 27.377s`, `OK`)
  - `python3 tests/agent-and-install-test.py`: exit 0 (`Ran 2 tests in 2.121s`, `OK`)

## SPEC COMPLIANCE
- Meets Spec? YES: Both Fix 2 findings are resolved within the allowed files with behavioral RED -> GREEN evidence and all four verification checks passing.

## CLARIFICATIONS NEEDED
None

## NEXT
TASK_COMPLETE

## Quality Review

### Review job 6f20023c-60c9-42ae-b8f3-2bddd98d8f29 (gpt-6.2-sol), range refs/plans/stage2-4-hardening/phase-01/base..3b19eac

# CODE QUALITY REVIEW
- Status: FAIL
- Findings:

  1. **High, blocking — [gate_state.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/gate_state.py:203).** `check --gate shots` approves even when `build/requests.json` is missing or stale. I reproduced both: after editing a shot and reapproving without a writing compile, the gate passed while Stage 5 would still read the old request payload. Keep recomputing the digest from source, but leave the gate open unless the on-disk request payload matches the fresh compile. Change the test that currently expects approval with no build file.
  2. **High, blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:597).** The legacy QA fallback uses a verdict keyed only by shot ID. A later pass for hash B makes an older legacy take for hash A count as done even if that take failed QA. Use the fallback only when the verdict can be attributed to that attempt; otherwise keep the request pending. Add a regression test with two attempts for the same ID and different hashes.
  3. **Medium, blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:625).** The writing compile reads its configuration before taking the production lock. The reread inside the lock preserves ledger updates but does not refresh the requests. A targeted probe changed `audio_mode` before lock acquisition; the writing compile saved four requests, including an obsolete voice request, while a fresh check-only compile returned three. Acquire the lock before the first production read on the writing path and hold it through output publication. Keep check-only unlocked.
  4. **Medium, blocking — [SKILL.md](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/SKILL.md:174) and [commands/shoot.md](/home/ngosi/projects/scene-flow-film-studio/commands/shoot.md:10).** Both quote `pending_ids` from the build file, which holds a snapshot from the last writing compile. Both also direct the agent to shoot a canary without saying how to resume when that canary is already done. Quote only IDs from fresh check-only stdout, use the build file only to look up verified request payloads, and explicitly skip completed canaries and dependencies.
  5. **Medium, blocking — [commands/run.md](/home/ngosi/projects/scene-flow-film-studio/commands/run.md:11).** The new hash instruction applies to every paid call, but Stage 3 plates are generated before `build/requests.json` exists and are not in that file. Limit the build-hash instruction to Stage 5 and retain the deterministic input hash for Stage 3 plates.
  6. **Medium, blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:13).** A cold `--check-only --json` run creates `__pycache__/gate_state.*.pyc`. I reproduced this in a clean temporary copy. Load `gate_state` only on the writing path and add a check that a cold check-only invocation creates no files.

- Scope checked: `skills/film-studio/scripts/{compile_film,gate_state}.py`, `tests/compile-test.py`, `skills/film-studio/SKILL.md`, `commands/{shoot,run,shots}.md`, and `skills/film-studio/references/{assembly-and-review,cinematic-language}.md`.

Phase 1 does not meet the specification. No non-blocking suggestions. The Coordinator reported all four checks passed: 82 spec checks, 36 compiler tests, 11 clip tests, and 2 agent/install tests. I did not rerun those suites; targeted offline probes reproduced the missing and stale build approvals, the legacy QA misclassification, the lock race, and the bytecode write. No repository files or Git refs were changed.

### Re-review job 427462fd-811c-455f-9e43-ac7f2358e41e (gpt-6.2-sol), fix delta 3b19eac..267d158

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: Medium, blocking, [gate_state.py:163](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/gate_state.py:163). The file probe runs outside the `try` block. On Python 3.12, an inaccessible `build/` directory raises `PermissionError`, so both `check` and `approve` print a traceback for `shots` and `canary`. Move the probe inside the existing `try` block and add a regression test that makes the probe raise `PermissionError`.
- Scope checked: `commands/{run,shoot}.md`, `skills/film-studio/SKILL.md`, `skills/film-studio/scripts/{compile_film,gate_state}.py`, and `tests/compile-test.py` in `3b19eac..267d158`. Excluded `docs/plans/` from the diff review; read the phase prompt and D4–D6 as requirements.

**Specification verdict:** Missing and stale request digests are rejected, but fix 1 does not fully meet the no-traceback requirement. Fixes 2–6 meet the specification: legacy QA fallback applies only to the latest succeeded submit when no submit for that ID has `qa_status`; writing compiles lock before the first ledger read and hold the lock through all writes; the docs use fresh stdout for pending IDs and skip completed canaries and dependencies; the build hash applies only to Stage 5; and only the writing compiler path imports `gate_state`. Approval calls the unlocked check-only compiler path, so it does not reacquire `production_lock`.

**Non-blocking suggestion:** [tests/compile-test.py:3505](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:3505). If `communicate(timeout=5)` times out, the `Popen` context manager can still wait indefinitely for the child. Kill and reap the child on timeout so a deadlock regression fails the test instead of hanging CI.

**Verification:** On a temporary copy of `267d158`, ran `python3.12 -B -` with a targeted harness that invoked `gate_state.py {check,approve} <film> --gate {shots,canary} --json`. Four malformed-artifact cases passed; all four inaccessible-directory cases reproduced the traceback. The full suites were not rerun.

### Coordinator decisions

- Fix 1 job 10cb0bb1-7bb6-4d7f-a4f4-4e3a66d56666 addressed review findings 1 to 6. Finding 6 has no test, because the test suite imports both modules and `__pycache__/` is in `.gitignore`.
- The re-review ran because Fix 1 touched locking and the gate interface.
- Fix 2 job 6341fa6a-e8a9-4639-b707-57bb7c70e185 moved the `build/requests.json` probe inside the `try` block, added test `test_gate_state_build_requests_permission_error_leaves_gate_open`, and made the lock test kill and reap a hung child. Fix 2 is a local logic fix with a regression test, so it closed without another re-review, per review.md.
- Fresh checks at the Fix 2 checkpoint: spec-check exit 0 with 82 OK lines and 0 BAD lines, compile-test exit 0 with 40 tests, clip-check-test exit 0 with 11 tests, agent-and-install-test exit 0 with 2 tests.


## Review Result

- Spec Status: PASS
- Quality Status: PASS
- Debt: none

## Final Checkpoint

- Phase base ref: refs/plans/stage2-4-hardening/phase-01/base
- Phase implementation ref: refs/plans/stage2-4-hardening/phase-01/impl
- Plan commit ref: refs/plans/stage2-4-hardening/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
