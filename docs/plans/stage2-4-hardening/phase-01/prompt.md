# Phase 1: Ledger-based pending work and gates bound to the compiled request set

## Goal & Outcome
- Plan Goal: Close every gap F1 to F18 and N1 to N16 in DESIGN.md so that Stage 2 and Stage 4 contracts are enforced, gates bind the compiled request set, and dialogue in any language is checked.
- Phase Outcome: compile_film.py reports pending_ids from the VND ledger, gate_state.py binds gates shots and canary to a digest of the compiled request set and enforces prerequisite gates, compile_film.py writes production.json under the ledger lock, and the Stage 5 docs shoot pending_ids. Implements DESIGN.md D4, D5, and D6.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/stage2-4-hardening/phase-01/base`
- Design: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/DESIGN.md`. Read the decisions that this phase names. The design is the source of truth for behavior.
- Plan: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/PLAN.md`, section "Phase 1".
- Project rules: `/home/ngosi/projects/scene-flow-film-studio/AGENTS.md`.
- Prior State: Plan base e1a294c plus the plan docs commit. No phase has run. All 4 checks pass at base.
- Code Context:
  - `skills/film-studio/scripts/compile_film.py`: `compile_project(film_dir, check_only=False)` (line 550) loads `production.json` at line 560, builds `requests` through `_make_request` (line 351, fields `id`, `kind`, `hash`, `start_frame`, `depends_on`), computes `rebill_ids` from `prod["compiled_hashes"]` at lines 1090-1091, writes `build/prompts`, `build/model_constraints.json`, `build/requests.json` (`{"requests", "rebill_ids"}`), and rewrites `production.json` with `compiled_hashes` at lines 1093-1107 without any lock. `main()` at line 1127 prints the result dict for `--json`. A `chain` request has `start_frame` `{"path": "plates/<id>_start.png", "source": "clip_last_frame:clips/<chain_from>.mp4"}` and `depends_on: [<chain_from>]`.
  - `skills/film-studio/scripts/gate_state.py`: `GATE_FILES` (line 24), `production_lock` (line 93), `load_prod` and `save_prod` (atomic write), `cmd_approve` (line 135, the canary branch accepts any `qa_verdicts` pass), `cmd_check` (line 163), `cmd_log_submit` (line 218, records `request_hash` from `--request-hash`), `cmd_record_result` (line 363, writes `qa_verdicts[req_id]` only), `build_parser` (line 440).
  - Circular import risk: `compile_film.py` must import `production_lock` and `save_prod` from `gate_state`. Therefore `gate_state.py` must import `compile_film` lazily inside the functions that need it. Both scripts run with their own directory on `sys.path`.
  - `tests/compile-test.py`: helpers `run_py`, `sample_bible`, `sample_shots`, `write_project_fixtures`, `build_models_doc`. Gate tests are at lines 353-443. They approve `shots` and `canary` without earlier gates, and the canary approval relies on any `qa_verdicts` pass. These tests must change to follow the prerequisite and done-request rules. The rebill tests are at lines 1693-1781. The lock test is at line 2462.
  - Docs that name `rebill_ids` for Stage 5: `skills/film-studio/SKILL.md` lines 42-70 (Paid Request Flow) and 171-181 (Stage 5), `commands/shoot.md` lines 9-12, `commands/run.md` line 11, `skills/film-studio/references/assembly-and-review.md` line 56, `skills/film-studio/references/cinematic-language.md` lines 125-132. `commands/shots.md` line 10 approves gate `shots`.

## Invariants & Boundaries
- Preserve:
  - `rebill_ids`, `rebill_count`, and `compiled_hashes` keep their current meaning: the diff against the last writing compile, for the Gate 3 review.
  - The idempotency key format `<film_uid>-<id>-<hash12>-a<attempt>`, `MAX_REROLLS = 2`, the ceiling and confirmed-estimate checks, and exit codes `45` and `2`.
  - `version_hash` stays out of the request hash.
  - Existing `production.json` files whose submits have no `qa_status` key must still load. For such a submit, use `qa_verdicts[<id>]["status"]` as the fallback QA status.
  - Request hashes and prompt text stay identical to today.
  - Python 3.11+ standard library only. Reuse `production_lock` and `save_prod` from `gate_state.py`. Do not copy them.
- Out of Scope:
  - Prompt text, validation rules, and `bible.json` checks. Later phases own them.
  - Any change to `GATE_FILES` file lists.
  - Docs outside the 6 doc files listed below.

## Files
Allowed production and test paths:
- `skills/film-studio/scripts/compile_film.py` (modify: `pending_ids`, `pending_count`, a reusable done-request helper, a request digest helper, and the locked write of `production.json`)
- `skills/film-studio/scripts/gate_state.py` (modify: `qa_status` on submit records, `log-submit --source-sha256`, `request_digest` on approve and check, the canary done-request rule, prerequisite gates)
- `tests/compile-test.py` (modify: new tests and updates to existing gate tests)
- `skills/film-studio/SKILL.md` (modify: Paid Request Flow steps 1, 3, and 8, Stage 4 step 3, Stage 5 steps 1, 2, and 6)
- `commands/shoot.md` (modify: steps 3 and 5)
- `commands/run.md` (modify: step 4)
- `commands/shots.md` (modify: step 3, gate prerequisites)
- `skills/film-studio/references/assembly-and-review.md` (modify: the reshoot instruction at line 56)
- `skills/film-studio/references/cinematic-language.md` (modify: section 8 compiler outputs)

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-01/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-01/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `.handover.md`, `prompt.md`, other phases, dependencies, or secrets.
- Do not read or print the `NOVAI_API_KEY` environment variable. Do not call nov.ai MCP tools or any network service.
- Do not commit, stash, reset, or change Git refs. The Coordinator owns Git.

## Tasks
- task-1: Pending work (D4). Write failing tests first:
  - Two compiles with no submits: `pending_ids` lists every request both times, and `rebill_ids` is empty the second time.
  - A video request with a `succeeded` submit whose `request_hash` equals its `hash` and whose `qa_status` is `pass` leaves `pending_ids`. `qa_status` `fail`, a different hash, or state `failed` keeps it pending. A non-video request needs only `succeeded` and a matching hash.
  - A `chain` request is done only when the done submit has `source_sha256` equal to the current SHA-256 of `clips/<chain_from>.mp4`. If the file is missing or its bytes change, the request is pending again.
  - `--check-only --json` prints `pending_ids` and `pending_count` and writes no file.
  - `record-result --qa-status pass` stores `qa_status` on the latest submit record and still updates `qa_verdicts`. `log-submit --source-sha256 <hex>` stores `source_sha256` and rejects a value that is not 64 hex characters with exit 2.
  Then implement. Compute `pending_ids` in compiled request order. Add `pending_ids` and `pending_count` to the result dict, the `--json` output, and `build/requests.json`.
- task-2: Gates (D5). Write failing tests first:
  - Approve `shots` stores `request_digest`. After a plate byte change or a `production.json` `audio_mode` change, `check --gate shots` exits 1 with a reason. With `--json`, it reports `request_digest` in the reason.
  - `check` treats a compile failure or a missing input as an open gate, with exit 1 and no traceback.
  - `approve --gate canary` exits 1 unless a `video` request in the current compiled set is done under D4. After the QA pass, editing that shot's `action` makes the approval fail.
  - `approve --gate vision` fails while `script` is open. `approve --gate shots` fails while `script` or `vision` is open. `approve --gate canary` fails while `shots` is open.
  Then implement. The digest is the SHA-256 of `json.dumps(sorted([id, hash] pairs), separators=(",", ":"))` from `compile_project(film_dir, check_only=True)`. Add a helper in `compile_film.py` and call it from `gate_state.py` through a lazy import. Update the existing gate tests at lines 353-443 to approve gates in order and to record a matching QA-passed submit before canary.
- task-3: Ledger lock (D6). Write a failing test that proves `compile_film.py` holds `production_lock` while it writes `production.json`. Follow the pattern of the test at line 2462. Then re-read `production.json` inside the lock, update only `compiled_hashes`, and save it with `save_prod`. `--check-only` takes no lock.
- task-4: Docs. Update the 6 doc files:
  - Stage 5 quotes and shoots `pending_ids` from `python3 skills/film-studio/scripts/compile_film.py <film_dir> --check-only --json`. The agent runs it again before each batch step.
  - `--request-hash` is the request's `hash` from `build/requests.json`.
  - For a `chain` submit, pass `--source-sha256 <sha256 of clips/<chain_from>.mp4>`.
  - `rebill_ids` is the Gate 3 change diff only.
  - Gate `shots` needs gates `script` and `vision` and binds the compiled request set. Gate `canary` needs a QA-passed take of the current request.
  - After a QA failure, the shot stays in `pending_ids`. No recompile is needed unless an input changes.

## Done When
- New tests for every task-1 to task-3 bullet exist in `tests/compile-test.py` and pass.
- `python3 skills/film-studio/scripts/compile_film.py <film> --check-only --json` prints `pending_ids` and leaves every file unchanged.
- `SKILL.md` Stage 5, `commands/shoot.md`, and `commands/run.md` no longer tell the agent to quote or shoot `rebill_ids`.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py` (Baseline: exit 0, 82 `OK` lines, 0 `BAD` lines)
  - `python3 tests/compile-test.py` (Baseline: exit 0, `Ran 31 tests`, `OK`. More tests are expected after this phase.)
  - `python3 tests/clip-check-test.py` (Baseline: exit 0, `Ran 11 tests`, `OK`)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0, `Ran 2 tests`, `OK`)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`. Write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-01/`. Leave Coordinator skills and Refract job submission to the Coordinator.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-01/journal.md`, then return that block and the matching status line from `erp.md`.
