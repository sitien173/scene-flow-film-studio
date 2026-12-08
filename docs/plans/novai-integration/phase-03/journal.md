<!-- refract-shared-version: 4.1.4 -->

# Phase 3 Journal: Schema 2 scaffold, VND ledger, and media index

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/novai-integration/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 6e5c6788-cb45-4710-9288-fa3a2114e294; fix 15b7d58e-40a1-4d07-b25e-4d98346d0bd6
- Review Job: f211b580-3528-449f-ad9e-fdb3be1b3280; re-review dca4ede0-0ad1-4177-bab0-2953557342d9
- Started: 2026-12-08T10:26:32Z
- Finished: 2026-12-08T10:38:40Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 3 | Started: 2026-12-08T10:26:32Z | Finished: 2026-12-08T10:38:40Z | Plan dir: docs/plans/novai-integration
## SUMMARY
Implemented schema 2 project scaffolding in `new_film.py`, the atomic VND ledger with idempotency keys and `models.json` gate files in `gate_state.py`, the SHA-256 `media_index.py` script, VND display in `build_review.py`, and `schema_version: 2` enforcement across all scripts.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| modify | `skills/film-studio/scripts/new_film.py` | Write schema 2 `production.json` with random `film_uid`, `--max-vnd`, default `voiceover_post`, atomic writes, and schema check; remove `--lane`, `--project-id`, `--max-credits`, and `media_ids`. |
| modify | `skills/film-studio/scripts/gate_state.py` | Implement VND ledger (`log-submit`, `record-create`, `record-result`, `confirm-estimate`), idempotency keys, pending-quote ceiling, reroll rules, `models.json` in `shots`/`canary` gates, atomic writes, and schema 2 refusal; remove all credit flags/names. |
| create | `skills/film-studio/scripts/media_index.py` | Add stdlib-only SHA-256 media URL index (`add`, `get`, `invalidate`) with exit 3 on cache miss/change, `https://` validation, film-directory containment, atomic writes, and schema 2 refusal. |
| modify | `skills/film-studio/scripts/build_review.py` | Display `spent_vnd` and `budget_ceiling_vnd` in VND, remove lane and credit wording, and refuse non-schema-2 projects. |
| modify | `skills/film-studio/scripts/compile_film.py` | Add `schema_version == 2` check raising `CompileFailure` naming `schema_version`. |
| modify | `tests/compile-test.py` | Rewrite scaffold and ledger tests for schema 2 and VND rules; add tests for `media_index.py`, `build_review.py`, and `schema_version` refusal; update existing scaffold calls. |
| modify | `docs/plans/novai-integration/phase-03/notes.md` | Record Task 1, Task 2, and Task 3 decisions and RED to GREEN evidence. |
| modify | `docs/plans/novai-integration/phase-03/journal.md` | Fill META timestamps and append `# EXTERNAL RESPONSE`. |
## NOTES
- `phase-03/notes.md` (`## Task 1`, `## Task 2`, `## Task 3`)
- Fresh checks: `grep -rn -i 'credit' skills/film-studio/scripts/` (0 matches); `python3 tests/spec-check.py` (exit 0, 66 OK); `bash tests/check-bundled.sh` (exit 0, OK); `python3 tests/compile-test.py` (exit 0, 25 passed); `python3 tests/agent-and-install-test.py` (exit 0, 2 passed).
## SPEC COMPLIANCE
- Meets Spec? YES: All Phase 3 schema 2, VND ledger, idempotency key, media index, review board, and `Done When` checks pass with fresh RED to GREEN evidence.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 3 (Fix 1) | Started: 2026-12-08T10:42:10Z | Finished: 2026-12-08T10:48:41Z | Plan dir: docs/plans/novai-integration
## SUMMARY
Fixed all five Phase 3 review findings across `gate_state.py`, `new_film.py`, and `media_index.py` with behavioral RED to GREEN regression tests in `tests/compile-test.py`.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| modify | `skills/film-studio/scripts/gate_state.py` | Preserve existing file mode or apply `0o644 & ~umask` before `os.replace` in `save_prod`; normalize and reject empty or whitespace-containing `--id` identically across `log-submit`, `record-create`, and `record-result`; serialize all mutating subcommands across load, checks, and save using an exclusive lock on `<film>/.production.lock` (`fcntl.flock` on POSIX, `msvcrt.locking` on Windows). |
| modify | `skills/film-studio/scripts/new_film.py` | Preserve existing file mode or apply `0o644 & ~umask` before `os.replace` in `write_json_atomic`; catch invalid existing `production.json` with a single-line `error: ...` message to stderr and non-zero exit without traceback. |
| modify | `skills/film-studio/scripts/media_index.py` | Preserve existing file mode or apply `0o644 & ~umask` before `os.replace` in `save_media_index`; reject URLs with userinfo (`parsed.username` or `parsed.password` set) in `validate_https_url`. |
| modify | `tests/compile-test.py` | Add five regression tests for atomic write modes/umask, `--id` stripping and whitespace rejection, `.production.lock` blocking and concurrent serialization (including Windows `msvcrt.locking` path), `media_index` userinfo rejection, and `new_film` corrupt JSON handling. |
| modify | `docs/plans/novai-integration/phase-03/notes.md` | Append `## Fix 1` with decisions, root causes, and RED to GREEN evidence. |
| modify | `docs/plans/novai-integration/phase-03/journal.md` | Append Fix 1 `# EXTERNAL RESPONSE` block under `## Implementation Response`. |
## NOTES
- `phase-03/notes.md` (`## Fix 1`)
- Fresh checks: `python3 tests/spec-check.py` (exit 0, 66 OK); `bash tests/check-bundled.sh` (exit 0, OK); `python3 tests/compile-test.py` (exit 0, 30 passed); `python3 tests/agent-and-install-test.py` (exit 0, 2 passed); `grep -rn -i 'credit' skills/film-studio/scripts/` (0 matches).
## SPEC COMPLIANCE
- Meets Spec? YES: All five review findings are resolved with behavioral RED to GREEN regression tests and every required check passes.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, skills/film-studio/scripts/gate_state.py, `save_prod` (line 52) and the same atomic-write helper in `new_film.py` and `media_index.py`: `NamedTemporaryFile` creates the file with mode 0600, and `os.replace` gives that mode to `production.json` and `media.json`. I confirmed 0600 on a fresh run. Fix: call `os.chmod(tmp_path, 0o644)` before `os.replace`, or copy the mode of the old file.
  - non-blocking, skills/film-studio/scripts/gate_state.py, `cmd_log_submit` (line 160) and `cmd_record_create`/`cmd_record_result`: `log-submit` strips `--id`, but the other two commands do not. An id with surrounding spaces fails safely with "no submit found". Fix: strip `--id` in all three commands, or reject ids with whitespace.
  - non-blocking, skills/film-studio/scripts/gate_state.py, `cmd_log_submit`: each command reads and writes `production.json` without a lock. Two parallel calls can lose an update, and the "no concurrent submit" rule then fails. The spec requires only atomic writes, so this is outside the spec. Fix: add an `fcntl`/`msvcrt` lock, or document that the orchestrator serializes calls.
  - non-blocking, skills/film-studio/scripts/media_index.py, `validate_https_url` (line 49): a URL with userinfo, such as `https://user:pw@host/x`, is accepted and stored in `media.json`. Fix: reject URLs where `parsed.username` or `parsed.password` is set.
  - non-blocking, skills/film-studio/scripts/new_film.py (line 74): an existing `production.json` that is not valid JSON raises an uncaught `JSONDecodeError` traceback. Fix: catch `ValueError` and print a one-line error.
- Scope checked: skills/film-studio/scripts/{new_film,gate_state,build_review,media_index,compile_film}.py, tests/compile-test.py (not read line by line, relied on the Coordinator's run of 25 passing tests), docs/plans/novai-integration/phase-03/ and .handover.md (bookkeeping only)

**Facts**
- Ledger math is correct in every transition. Open quotes count only submits in state `pending`. A `created` submit's cost is in `spent_vnd` and its quote no longer counts, so nothing is counted twice.
- The reroll rule counts only `succeeded` submits. Attempt numbers come from the count of earlier submits for the id, which gives `-a0` and `-a1`.
- A refused `log-submit` returns before `save_prod`, so it writes nothing and prints no key.
- The estimate rule matches the spec. Autonomous mode without `confirmed_estimate_vnd` is refused with `confirm-estimate` in the message. A projected total above the confirmed estimate is refused with a message that asks for a new human confirmation.
- `--refunded` subtracts `charged_vnd` once. A final state blocks a second `record-result`, so a double refund is not possible. `timeout_reconcile` keeps the charge and blocks new submits through `ACTIVE_SUBMIT_STATES`.
- `--refunded` is also refused with `succeeded` and `timeout_reconcile`. The spec does not say this, and it is a reasonable restriction.
- All three writers write a temporary file in the target directory, call `os.fsync`, then call `os.replace`. They remove the temporary file on error.
- `film_uid` is `uuid.uuid4().hex`. It does not come from the title.
- I ran `media_index.py` against a symlink that points outside the film directory, an absolute path, and an `http://` URL. All three exit 1 with a clear message. The code also rejects `..` and the film root itself.
- The schema check uses `type(...) is int` and `!= 2`, so `true` and `2.0` fail. The check is in `gate_state`, `build_review`, `compile_film`, `media_index`, and `new_film` for an existing file. Each message names `schema_version`.
- `grep -i credit` on the scripts directory prints nothing. The scripts use the standard library only. They make no network calls.

**Inference**
- The change meets the Phase 3 specification and the acceptance criteria. The non-blocking items are hardening, not spec failures.

Coordinator decision: all 5 findings fixed in 15b7d58e. Finding 3 concerns concurrency, so the fix delta was re-reviewed:

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, `skills/film-studio/scripts/gate_state.py:93-98`: `production_lock` creates `.production.lock` before `load_prod` checks that `production.json` exists. An `approve` on a directory that has no `production.json` therefore leaves a stray lock file. Fix: in `production_lock`, check that `film_root / "production.json"` exists first, or document the lock file as expected.
  - non-blocking, `skills/film-studio/scripts/gate_state.py:59`, `media_index.py:78`, `new_film.py:22`: `_target_file_mode` is copied into 3 files. The `os.umask(0o077)` then `os.umask(old)` read is process-wide and not thread-safe. This is acceptable for a single-threaded CLI. Fix: if a later phase touches these files, move the helper to one shared module. The repo rules currently allow standalone scripts.
  - non-blocking, `skills/film-studio/scripts/gate_state.py:165` (`cmd_check`): `check` takes no lock. This is safe because `save_prod` replaces the file atomically with `os.replace`, so a reader sees either the old or the new file. Fix: none. Keep a comment that says why `check` is lock-free.
- Scope checked: `git diff bfb42c1..HEAD` for `skills/film-studio/scripts/gate_state.py`, `media_index.py`, `new_film.py`, `tests/compile-test.py` (lock test at line 2371), and the phase-03 records (stat only).

**Facts**
- All 5 mutating subcommands (`approve`, `confirm-estimate`, `log-submit`, `record-create`, `record-result`) enter `production_lock` before `load_prod`. Each calls `save_prod` inside the `with` block.
- Every early `return` is inside the `with` block. The `finally` in the context manager releases the lock on every return and on exceptions.
- No subcommand calls another subcommand, and there is only one lock file. A deadlock between subcommands is not possible.
- The `print` calls come after the lock is released. `record-create` and `record-result` now read `spent_vnd` from `out` instead of `prod`. The values are the same.
- `.production.lock` is not in any `GATE_FILES` entry. It cannot change a gate hash or affect `approve` and `check`.
- POSIX uses `fcntl.flock(LOCK_EX)` on an `a+b` descriptor. Closing the file releases the lock even if the explicit unlock fails.
- Windows branch: `seek(0)`, then `msvcrt.locking(LK_LOCK, 1)`. `LK_LOCK` makes about 10 attempts and then raises `OSError`. The code retries on `EDEADLK` and `EACCES` and re-raises other errors. A 1-byte lock past the end of an empty file is valid on Windows. The unlock also seeks to 0 first. The logic is plausible. I did not run it on Windows.
- `_normalize_req_id` is used in `log-submit`, `record-create`, and `record-result`. The 3 subcommands now return exit code 2 for an empty or whitespace-containing id. `record-result` and `record-create` use the normalized id for lookup, the `qa_verdicts` key, and the `rerolls` key.
- `media_index.validate_https_url` rejects any userinfo, including `https://@host`, because it tests `username is not None`. It also requires `hostname`.
- `new_film` catches `ValueError` (which includes `JSONDecodeError` and `UnicodeDecodeError`) and `OSError`. It collapses the message to one line and returns 1.
- The atomic writers keep the mode of an existing file. For a new file they use `0o644 & ~umask`.
- The Coordinator's check results at HEAD are all green (30 and 2 tests).

**Inferences**
- There is no ledger regression. The check order and the exit codes (2 and 45) are unchanged. The diff is mostly a re-indent into the `with` block.

The change meets the 5 fixed findings and the Phase 3 criteria.

Coordinator decision: the 3 re-review items are non-blocking and accepted as debt, owner user.


## Review Result

- Spec Status: PASS
- Quality Status: PASS_WITH_DEBT
- Debt: stray .production.lock on approve without production.json; _target_file_mode duplicated in 3 scripts; add comment why check is lock-free (owner user)

## Final Checkpoint

- Phase base ref: refs/plans/<slug>/phase-<NN>/base
- Phase implementation ref: refs/plans/<slug>/phase-<NN>/impl
- Plan commit ref: refs/plans/<slug>/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
