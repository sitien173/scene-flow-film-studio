<!-- refract-shared-version: 4.1.4 -->

# Phase 3 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Split the rewritten `gate_state` ledger tests into focused methods (`test_gate_state_hash_invalidation_and_models_gate`, `test_gate_state_vnd_ledger_pending_ceiling_keys_and_refunds`, `test_gate_state_reroll_rules`, `test_gate_state_confirm_estimate_and_autonomous_enforcement`, and `test_schema_version_refusal_core_scripts`) so each ledger invariant has isolated coverage.
- Removed obsolete `--lane` and `--project-id` flags from `test_compile_film_valid_and_model_constraints_output` and `test_lane_b_degradation_and_review_board_with_clip_qa` (preserving the latter's method name because Phase 4 references it).
- Passed `--audio-mode native_dialogue` explicitly in `test_compile_film_request_hashes_rebill_and_media_json_invariance` so its 3-request (`ka01`, `ka02_start`, `ka02`) rebill assertions remain faithful after `new_film.py` switches its default `audio_mode` to `voiceover_post`.
- Kept `build_review.py` and `media_index.py` `schema_version` refusal assertions in Task 3 so Task 2 targeted tests pass completely before Task 3 implements those two scripts.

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
  - RED: `python3 tests/compile-test.py -v -k test_new_film_schema2 -k test_gate_state_ -k test_schema_version_refusal_core_scripts` -> `Ran 6 tests in 0.619s — FAILED (failures=7)`: `test_new_film_schema2_and_autonomous_vnd_guard` failed with `AssertionError: '--max-vnd' not found in 'error: --mode autonomous requires an explicit positive --max-credits ceiling\n'`; `test_gate_state_*` failed with `AssertionError: 2 != 0` on `--max-vnd`; `test_schema_version_refusal_core_scripts` failed on both legacy subtests with `AssertionError: 0 == 0 : expected refusal for ('gate_state.py', 'approve', ..., '--gate', 'script')`.
  - GREEN: recorded in Task 2.
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Dropped orphaned `media_ids` key from schema 2 `production.json` in `new_film.py` while keeping `compiled_hashes` (used by `compile_film.py`); `--media-id` was removed from `gate_state.py` and reference URL indexing moved to `media.json`.
- Validated existing `production.json` `schema_version == 2` at the start of `new_film.py` (before creating subdirectories or `brief.md`) and at the start of `compile_film.py:compile_project` (before checking `models.json`) so legacy schema-1 directories without `models.json` still receive the explicit `schema_version` refusal.
- Enforced strict integer check `type(schema_version) is int and schema_version == 2` across scripts to avoid treating non-integers or booleans as valid.
- Used `tempfile.NamedTemporaryFile` in the target parent directory with `flush()`, `os.fsync()`, and `os.replace()` for atomic JSON writes in both `new_film.py` and `gate_state.py`.
- Updated `prod["rerolls"][id]` in `gate_state.py:cmd_record_result` from the count of `succeeded` submits for that `id` (never incrementing on `failed` or `cancelled`), while `cmd_log_submit` enforces `MAX_REROLLS = 2` directly from `submits`.
- Rejected `--refunded` when `--state` is `timeout_reconcile` or `succeeded` so `timeout_reconcile` always preserves its charge until a terminal `failed` or `cancelled` result is recorded.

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
  - RED: `python3 tests/compile-test.py -v -k test_new_film_schema2 -k test_gate_state_ -k test_schema_version_refusal_core_scripts` -> `Ran 6 tests in 0.619s — FAILED (failures=7)` (see Task 1).
  - GREEN: `python3 tests/compile-test.py -v -k test_new_film_schema2 -k test_gate_state_ -k test_schema_version_refusal_core_scripts` -> `Ran 6 tests in 5.258s — OK`; full suite `python3 tests/compile-test.py -v` -> `Ran 23 tests in 13.870s — OK`.
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Created `skills/film-studio/scripts/media_index.py` (executable, stdlib-only) storing `<film>/media.json` as `{"files": {"<sha256>": {"path", "url", "uploaded_at"}}}` with atomic `NamedTemporaryFile` + `os.fsync` + `os.replace` writes.
- Validated `--path` in `media_index.py` against empty strings, absolute paths, `..` segments, film-root identity, and symlinks resolving outside `film_dir.resolve()`; validated `--url` in `add` via `urllib.parse.urlparse` requiring scheme `https`, non-empty host, and no whitespace.
- Made `media_index.py invalidate` remove both the file's current SHA-256 entry (if present on disk) and any entries matching the normalized relative path, so stale hashes from prior file revisions are also cleared.
- Updated `build_review.py` to require schema 2 `production.json` (exiting non-zero with `schema_version` in stderr otherwise), display `spent_vnd` and `budget_ceiling_vnd` in VND, and remove the `Host Lane` and `Credits` display while leaving `clip_qa` metric inputs intact for Phase 4.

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
  - RED: `python3 tests/compile-test.py -v -k test_media_index_add_get_invalidate_and_security -k test_build_review_vnd_display_and_schema_refusal` (against minimal inert `media_index.py` stub and unmodified `build_review.py`) -> `Ran 2 tests in 1.131s — FAILED (failures=2)`: `test_media_index_add_get_invalidate_and_security` failed with `AssertionError: 1 != 3 : not implemented`; `test_build_review_vnd_display_and_schema_refusal` failed with `AssertionError: '45000' not found in ... <p class="meta">Aspect: 16:9 | Host Lane: unknown | Credits: 0 (gated)</p>`.
  - GREEN: `python3 tests/compile-test.py -v -k test_media_index_add_get_invalidate_and_security -k test_build_review_vnd_display_and_schema_refusal` -> `Ran 2 tests in 6.738s — OK`.
- Root cause (bugfix only): none

## Fix 1

### Decisions made
- Added `_target_file_mode(path)` in `new_film.py`, `gate_state.py`, and `media_index.py` to keep `stat.S_IMODE(path.stat().st_mode)` when the target file exists, or compute `0o644 & ~umask` via `os.umask(0o077)` + restore when creating a new file, and call `os.chmod(tmp_path, mode)` before `os.replace`.
- Extracted `_normalize_req_id` in `gate_state.py` to strip `--id` and reject empty or whitespace-containing values with exit code 2 identically across `log-submit`, `record-create`, and `record-result`, using the normalized ID everywhere in lookups, state keys (`submits`, `rerolls`, `qa_verdicts`), and output.
- Added stdlib-only `production_lock(film_dir)` context manager in `gate_state.py` acquiring an exclusive lock on `<film>/.production.lock` (`fcntl.flock` on POSIX; `msvcrt.locking` on Windows with `seek(0)` and retry on `EDEADLK`/`EACCES`), held across `load_prod`, all validation/budget checks, and `save_prod` in every mutating subcommand (`approve`, `confirm-estimate`, `log-submit`, `record-create`, `record-result`). Kept the sidecar file in place on unlock to avoid POSIX flock unlink races.
- Updated `media_index.py:validate_https_url` to reject any URL where `parsed.username is not None or parsed.password is not None` without echoing credentials in the error message, and checked `parsed.hostname` rather than raw `parsed.netloc`.
- Wrapped `json.loads(prod_path.read_text(encoding="utf-8"))` in `new_film.py` in `try/except (ValueError, OSError)` printing a single-line `error: invalid production.json ...` to stderr and returning 1 without a traceback.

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
  - RED: `python3 tests/compile-test.py -v -k test_atomic_writes_preserve_mode_or_apply_umask -k test_gate_state_id_stripping_and_whitespace_rejection -k test_gate_state_production_lock_serialization -k test_media_index_rejects_url_userinfo -k test_new_film_invalid_existing_production_json_clean_error` -> `Ran 5 tests in 0.669s — FAILED (failures=7)`:
    - `test_atomic_writes_preserve_mode_or_apply_umask`: `AssertionError: 384 != 420 : new_film umask 0o22 gave 0o600`
    - `test_gate_state_id_stripping_and_whitespace_rejection`: `AssertionError: 1 != 0 : error: no submit found for id \tka01\n`
    - `test_gate_state_production_lock_serialization`: `AssertionError: TimeoutExpired not raised : expected approve to block while .production.lock is held`
    - `test_media_index_rejects_url_userinfo`: `AssertionError: ValueError not raised : validate_https_url should reject 'https://user:s3cr3t@cdn.nov.ai.vn/anchor.png'`
    - `test_new_film_invalid_existing_production_json_clean_error` (3 subtests): `AssertionError: 16 != 1 : expected single error line` (unhandled `json.decoder.JSONDecodeError` traceback)
  - GREEN (targeted): `python3 tests/compile-test.py -v -k test_atomic_writes_preserve_mode_or_apply_umask -k test_gate_state_id_stripping_and_whitespace_rejection -k test_gate_state_production_lock_serialization -k test_media_index_rejects_url_userinfo -k test_new_film_invalid_existing_production_json_clean_error` -> `Ran 5 tests in 4.604s — OK`.
  - GREEN (full verification):
    - `python3 tests/spec-check.py` -> exit 0 (66 OK)
    - `bash tests/check-bundled.sh` -> exit 0 (`OK  bundled skills and third-party notices verified`)
    - `python3 tests/compile-test.py -v` -> exit 0 (`Ran 30 tests in 20.582s — OK`)
    - `python3 tests/agent-and-install-test.py` -> exit 0 (`Ran 2 tests in 0.962s — OK`)
    - `grep -rn -i 'credit' skills/film-studio/scripts/` -> 0 matches (empty output)
- Root cause (bugfix only):
  1. `tempfile.NamedTemporaryFile` creates files with mode `0600`, which `os.replace` propagated directly onto `production.json` and `media.json`.
  2. Only `cmd_log_submit` stripped `--id`, neither `cmd_record_create` nor `cmd_record_result` stripped it, and none rejected internal whitespace.
  3. Mutating `gate_state.py` commands performed unlocked read-modify-write on `production.json`, allowing concurrent ceiling bypasses or lost updates.
  4. `validate_https_url` checked only `parsed.scheme` and `parsed.netloc`, permitting `https://user:pass@host/...` userinfo URLs.
  5. `new_film.py` called `json.loads` on existing `production.json` without catching decode errors, leaking a Python traceback to stderr.
