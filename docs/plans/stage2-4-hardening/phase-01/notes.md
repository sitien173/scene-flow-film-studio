<!-- refract-shared-version: 4.1.5 -->

# Phase 1 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Added `_chain_source_sha256` and `is_request_done` helpers in `skills/film-studio/scripts/compile_film.py` so both `compile_project` and downstream gate checks share one done-request rule.
- Stored `target_rec["qa_status"] = args.qa_status` unconditionally on `gate_state.py record-result` (including `"unset"` when `--qa-status` is omitted) while still updating `qa_verdicts` only when `args.qa_status != "unset"`. This guarantees newly recorded video submits without `--qa-status pass` do not inherit an older `qa_verdicts` pass, while legacy submits lacking the `"qa_status"` key still fall back to `qa_verdicts[<id>]["status"]`.
- Added `SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")` and optional `--source-sha256` on `gate_state.py log-submit`, preserving the passed value when valid and comparing case-insensitively in `is_request_done`.
- Kept `rebill_ids` and `compiled_hashes` semantics unchanged and added `pending_ids` and `pending_count` to `compile_project`'s return dict, `--json` output, and `build/requests.json`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- `chain` requests are identified by `start_frame["source"]` starting with `"clip_last_frame:"`, matching `_make_request` output in `compile_film.py`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_pending_ids_ledger_and_check_only FilmStudioScriptsTest.test_compile_film_chain_pending_tracks_source_sha256` -> `Ran 2 tests ... FAILED (failures=2)` (`AssertionError: None != ['ka01', 'ka01-vo01', 'ka02_start', 'ka02']` and `gate_state.py: error: unrecognized arguments: --source-sha256 ...`)
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_pending_ids_ledger_and_check_only FilmStudioScriptsTest.test_compile_film_chain_pending_tracks_source_sha256` -> `Ran 2 tests in 8.283s`, `OK`
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Split `compile_film.compile_project` into `_compile_project_with_requests` so `compile_request_set(film_dir)` executes the exact in-process check-only compile path and computes `compute_request_digest(requests)` as SHA-256 of `json.dumps(sorted([id, hash] pairs), separators=(",", ":"))` with zero disk writes and no lock.
- Lazy-imported `compile_film` inside `gate_state._import_compile_film()` to avoid circular imports once `compile_film.py` imports `gate_state.production_lock` and `gate_state.save_prod` in Task 3.
- Added `GATE_PREREQS` (`vision -> script`, `shots -> script, vision`, `canary -> shots`) and `DIGEST_GATES = frozenset({"shots", "canary"})` in `gate_state.py`, backed by shared `_evaluate_gate_check` and `_compile_requests_or_error`.
- Updated `cmd_approve` to enforce prerequisite gates, require successful compilation for `shots` and `canary`, require at least one compiled `kind == "video"` request satisfying `compile_film.is_request_done` for `canary`, and persist `request_digest` on `shots` and `canary`.
- Updated `cmd_check` to verify `request_digest` on `shots` and `canary`, reporting `request_digest` in the open-gate reason on mismatch and catching compile failures or missing inputs as an open gate (exit 1, no traceback).
- Updated `test_gate_state_hash_invalidation_and_models_gate` (lines 353-443) to approve `script -> vision -> shots` in order and record a QA-passed submit matching the compiled `ka01` request hash before approving `canary`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Legacy gate entries for `shots` or `canary` that lack `request_digest` are treated as open gates requiring re-approval.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_gate_state_request_digest_binding_and_compile_failure_open FilmStudioScriptsTest.test_gate_state_prerequisites_and_canary_done_video_rule` -> `Ran 2 tests ... FAILED (failures=2)` (`AssertionError: Regex didn't match: '^[0-9a-f]{64}$' not found in ''` and `AssertionError: 0 != 1`)
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_gate_state_hash_invalidation_and_models_gate FilmStudioScriptsTest.test_gate_state_request_digest_binding_and_compile_failure_open FilmStudioScriptsTest.test_gate_state_prerequisites_and_canary_done_video_rule` -> `Ran 3 tests in 3.977s`, `OK`
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Imported `gate_state` at top level in `skills/film-studio/scripts/compile_film.py` and wrapped the writing path (`not check_only`) in `gate_state.production_lock(film_dir)`.
- Inside the lock, re-read `production.json` via `gate_state.load_prod(film_dir)`, recomputed `rebill_ids` and `pending_ids` from the latest ledger state, updated only `latest_prod["compiled_hashes"]`, and saved atomically via `gate_state.save_prod(prod_path, latest_prod)`.
- Kept `check_only=True` completely unlocked and read-only so it never acquires or creates `.production.lock` and never deadlocks when called inside `gate_state.cmd_approve`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- `compile_film.py` and `gate_state.py` run with `skills/film-studio/scripts` on `sys.path`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_production_lock_serialization_and_check_only_unlocked` -> `Ran 1 test ... FAILED (failures=1)` (`AssertionError: TimeoutExpired not raised : expected compile_film.py to block while .production.lock is held`)
  - GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_production_lock_serialization_and_check_only_unlocked FilmStudioScriptsTest.test_gate_state_production_lock_serialization` -> `Ran 2 tests in 2.151s`, `OK`
- Root cause (bugfix only): none

## Task 4

### Decisions made
- Updated all six allowed documentation files (`skills/film-studio/SKILL.md`, `commands/shoot.md`, `commands/run.md`, `commands/shots.md`, `skills/film-studio/references/assembly-and-review.md`, and `skills/film-studio/references/cinematic-language.md`) so Stage 5 quotes and shoots `pending_ids` from `compile_film.py <film_dir> --check-only --json`, re-reads `pending_ids` before each batch step, passes `build/requests.json` `hash` as `--request-hash` and `--source-sha256` for `chain` submits, keeps `rebill_ids` strictly as the Gate 3 change diff, documents prerequisite gates and `request_digest` binding for `shots` and `canary`, and clarifies that a QA-failed shot stays in `pending_ids` without recompiling unless an input changes.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- none

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: documentation-only task; verified baseline `SKILL.md` lines 173 & 180 and `commands/shoot.md` lines 10 & 12 still quoted and shot `rebill_ids` before edits.
  - GREEN: `grep -nE "rebill_ids|pending_ids|source-sha256|request_digest" skills/film-studio/SKILL.md commands/shoot.md commands/run.md commands/shots.md skills/film-studio/references/assembly-and-review.md skills/film-studio/references/cinematic-language.md` confirmed all Stage 5 docs reference `pending_ids` and `--source-sha256` and keep `rebill_ids` as the Gate 3 diff only, and `python3 tests/spec-check.py` passes (see final verification below).
- Root cause (bugfix only): none

## Fix 1

### Decisions made
- **Finding 1 (`gate_state.py`):** Added `_build_requests_digest_or_error(film_dir)` to read `<film>/build/requests.json`, validate its structure cleanly (returning a reason with no traceback if missing, unreadable, malformed JSON, or missing string `id`/`hash` fields), and compute the canonical request digest with `compile_film.compute_request_digest`. Both `_evaluate_gate_check` and `cmd_approve` for `DIGEST_GATES` (`shots`, `canary`) now keep recomputing the digest from source and also require the on-disk `build/requests.json` digest to match it. Updated the three existing tests in `tests/compile-test.py` (`test_gate_state_hash_invalidation_and_models_gate`, `test_gate_state_request_digest_binding_and_compile_failure_open`, and `test_gate_state_prerequisites_and_canary_done_video_rule`) to run a writing compile before approving `shots`.
- **Finding 2 (`compile_film.py`):** Restricted the legacy `qa_verdicts[<id>]` fallback in `is_request_done` so it applies only when no submit for `req_id` carries a `"qa_status"` key (`not has_any_qa_status`) and the candidate submit is the latest `succeeded` submit for `req_id` (`rec is latest_succeeded`). Otherwise any video submit lacking `"qa_status"` is treated as not done. Updated the legacy sub-check in `test_compile_film_pending_ids_ledger_and_check_only` to test a genuine legacy submit list (no `qa_status` key on `ka02` submits) and added a dedicated 2-attempt different-hash regression test.
- **Finding 3 (`compile_film.py`):** Split `_compile_project_with_requests` into `_run_compile` and acquired `gate_state.production_lock(film_dir)` on the writing path before the first read of `production.json` (loading via `gate_state.load_prod`), holding the lock continuously across input reads, compilation, `build/` writes, and `gate_state.save_prod`. Kept `check_only=True` unlocked and read-only.
- **Finding 4 (`skills/film-studio/SKILL.md`, `commands/shoot.md`, `commands/run.md`):** Updated Stage 5 quoting, canary, and sequential batch instructions to take `pending_ids` solely from fresh `compile_film.py <film> --check-only --json` stdout, use `build/requests.json` strictly to look up request payloads for those IDs, and explicitly skip a canary or dependency that is not in `pending_ids`.
- **Finding 5 (`commands/run.md`, `skills/film-studio/SKILL.md`):** Scoped the `--request-hash` from `build/requests.json` instruction to Stage 5 requests only in both `commands/run.md` (step 4) and `skills/film-studio/SKILL.md` (Paid Request Flow steps 1 and 3), keeping the deterministic hex hash of plate inputs for Stage 3 plates.
- **Finding 6 (`compile_film.py`):** Removed the top-level `import gate_state` and moved it inside the `not check_only` branch of `_compile_project_with_requests` so cold `--check-only` runs do not import `gate_state` or write repository `__pycache__` bytecode.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Submits in `production.json["submits"]` remain ordered chronologically (append-only), matching `gate_state._latest_submit`, so the last `state == "succeeded"` entry for an ID is its latest succeeded take.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - Finding 1 RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_gate_state_requires_matching_build_requests_json` -> `Ran 1 test in 0.255s`, `FAILED (failures=1)` (`AssertionError: 0 != 1` at `app_missing.returncode`, proving `approve --gate shots` passed without `build/requests.json`)
  - Finding 1 GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_gate_state_requires_matching_build_requests_json FilmStudioScriptsTest.test_gate_state_hash_invalidation_and_models_gate FilmStudioScriptsTest.test_gate_state_request_digest_binding_and_compile_failure_open FilmStudioScriptsTest.test_gate_state_prerequisites_and_canary_done_video_rule` -> `Ran 4 tests in 5.651s`, `OK`
  - Finding 2 RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_legacy_qa_fallback_two_attempts_different_hashes` -> `Ran 1 test in 0.502s`, `FAILED (failures=1)` (`AssertionError: 'ka01' not found in ['ka02_start', 'ka02']`, proving older attempt for hash A wrongly inherited `qa_verdicts["ka01"] == "pass"` from hash B)
  - Finding 2 GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_legacy_qa_fallback_two_attempts_different_hashes FilmStudioScriptsTest.test_compile_film_pending_ids_ledger_and_check_only` -> `Ran 2 tests in 5.899s`, `OK`
  - Finding 3 RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_holds_lock_before_first_read_through_writes` -> `Ran 1 test in 0.089s`, `FAILED (failures=1)` (`AssertionError: False is not true : expected .production.lock to be held during read of production.json`)
  - Finding 3 & 6 GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_holds_lock_before_first_read_through_writes FilmStudioScriptsTest.test_compile_film_production_lock_serialization_and_check_only_unlocked FilmStudioScriptsTest.test_schema_version_refusal_core_scripts` -> `Ran 3 tests in 1.990s`, `OK`; verified cold `--check-only` run with isolated `PYTHONPYCACHEPREFIX` emitted `repo_pycs: []` (zero repository bytecode written).
  - Findings 4 & 5: Documentation fixes verified in `skills/film-studio/SKILL.md`, `commands/shoot.md`, and `commands/run.md` and checked by `python3 tests/spec-check.py` (82 `OK`, 0 `BAD`).
  - Full verification suite (fresh run):
    - `python3 tests/spec-check.py`: exit 0 (`82 OK`, `0 BAD`)
    - `python3 tests/compile-test.py`: exit 0 (`Ran 39 tests in 34.631s`, `OK`)
    - `python3 tests/clip-check-test.py`: exit 0 (`Ran 11 tests in 11.750s`, `OK`)
    - `python3 tests/agent-and-install-test.py`: exit 0 (`Ran 2 tests in 0.912s`, `OK`)
- Root cause (bugfix only):
  - Finding 1: `_evaluate_gate_check` and `cmd_approve` only compared the approved `request_digest` against an in-memory `--check-only` compile and never verified that on-disk `build/requests.json` existed and matched that digest.
  - Finding 2: `is_request_done` fell back to `qa_verdicts[<id>]` for any submit missing `"qa_status"`, letting a later pass for a different request hash satisfy an older failed take.
  - Finding 3: `_compile_project_with_requests` read `production.json` and all source files before taking `production_lock`, allowing concurrent mutations before lock acquisition to be overwritten with an obsolete compiled request set.
  - Finding 4: `SKILL.md` and `commands/shoot.md` pointed quoting at `pending_ids` in `build/requests.json` (a compile-time snapshot) and did not specify skipping an already-done canary or dependency when resuming.
  - Finding 5: `commands/run.md` step 4 and `SKILL.md` Paid Request Flow step 3 stated `--request-hash` comes from `build/requests.json` for every paid call, even though Stage 3 plates are not compiled into `build/requests.json`.
  - Finding 6: Top-level `import gate_state` in `compile_film.py` imported `gate_state` even during `--check-only`, triggering `__pycache__` bytecode creation on a cold run.

## Fix 2

### Decisions made
- **Finding 1 (`skills/film-studio/scripts/gate_state.py`):** Moved the `if not req_path.is_file():` probe inside the `try:` block of `_build_requests_digest_or_error` so any `OSError` (including `PermissionError` when `build/` is inaccessible) during either the probe or `req_path.read_text(...)` is caught cleanly and returns `(None, f"invalid build/requests.json ({exc})")`, leaving gates `shots` and `canary` open with an explicit reason, exit 1, and no traceback for both `check` and `approve`.
- **Finding 2 (`tests/compile-test.py`):** Wrapped `proc.communicate(timeout=5)` in `test_compile_film_holds_lock_before_first_read_through_writes` with `except subprocess.TimeoutExpired:` that calls `proc.kill()`, reaps the child via `proc.communicate()`, and calls `self.fail(...)` so a deadlock regression fails fast instead of hanging in `Popen.__exit__`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Patching `Path.is_file` and `Path.read_text` for `build/requests.json` to raise `PermissionError(errno.EACCES, ...)` deterministically exercises the inaccessible-`build/` path across root and non-root environments without risking directory permission cleanup failures.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - Finding 1 RED: `python3 tests/compile-test.py FilmStudioScriptsTest.test_gate_state_build_requests_permission_error_leaves_gate_open` -> `Ran 1 test in 0.926s`, `FAILED (errors=1)` (`PermissionError: [Errno 13] Permission denied: '.../build/requests.json'` escaping `skills/film-studio/scripts/gate_state.py` line 163 `if not req_path.is_file():`)
  - Finding 1 GREEN: `python3 tests/compile-test.py FilmStudioScriptsTest.test_gate_state_build_requests_permission_error_leaves_gate_open FilmStudioScriptsTest.test_gate_state_requires_matching_build_requests_json` -> `Ran 2 tests in 2.305s`, `OK`
  - Finding 2 verification: `python3 tests/compile-test.py FilmStudioScriptsTest.test_compile_film_holds_lock_before_first_read_through_writes` -> `Ran 1 test in 0.480s`, `OK`
  - Full verification suite (fresh run):
    - `python3 tests/spec-check.py`: exit 0 (`82 OK`, `0 BAD`)
    - `python3 tests/compile-test.py`: exit 0 (`Ran 40 tests in 74.218s`, `OK`)
    - `python3 tests/clip-check-test.py`: exit 0 (`Ran 11 tests in 27.377s`, `OK`)
    - `python3 tests/agent-and-install-test.py`: exit 0 (`Ran 2 tests in 2.121s`, `OK`)
- Root cause (bugfix only):
  - Finding 1: `_build_requests_digest_or_error` called `req_path.is_file()` before entering the `try ... except (OSError, ValueError)` block, so an `EACCES`/`PermissionError` probing an inaccessible `build/` directory propagated uncaught out of `gate_state.main` with a traceback.
  - Finding 2: `test_compile_film_holds_lock_before_first_read_through_writes` left `proc.communicate(timeout=5)` uncaught inside `with subprocess.Popen(...) as proc:`, allowing `Popen.__exit__` to call `proc.wait()` indefinitely if the child deadlocked.
