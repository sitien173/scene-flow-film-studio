# Phase 3: Schema 2 scaffold, VND ledger, and media index

## Goal & Outcome
- Plan Goal: Replace the Google Flow `gflow` backend of the film-studio plugin with the nov.ai MCP server. Every paid nov.ai request (estimate_price -> create_generation -> wait_generation -> download) goes through a VND ledger with an idempotency key.
- Phase Outcome: `new_film.py` writes schema 2 projects; `gate_state.py` is a VND ledger with idempotency keys; new `media_index.py` maps local file SHA-256 to nov.ai URLs; `build_review.py` shows VND values; every script refuses a project that is not `schema_version: 2`.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/novai-integration/phase-03/base`
- Prior State: Phase 2 rewrote `compile_film.py`: it reads production.json keys `aspect`, `audio_mode`, `resolution`, `compiled_hashes`, validates against `<film>/models.json`, and writes `<film>/build/requests.json` whose entries have `id`, `kind` (video|image|voice), `hash`, `depends_on`, and more. Read `docs/plans/novai-integration/DESIGN.md` sections "Paid request flow", "Spend approval", "Errors and Edge Cases", "Migration".
- Code Context: `skills/film-studio/scripts/gate_state.py` (234 lines): GATE_FILES dict, sha256_file, now_utc, load_prod, save_prod, subcommands approve, check, log-submit (--shot, --command, --quoted-credits), record-result (--shot, --state, --media-id, --charged-credits, --qa-status, --note); MAX_REROLLS logic; credit_ceiling and credits_spent. `new_film.py` (99 lines): flags --title --aspect --lane --project-id --audio-mode --captions --mode --max-credits. `build_review.py` reads title, slug, aspect, lane, credits_spent, credit_ceiling. Tests: `tests/compile-test.py` (unittest) including `test_new_film_and_autonomous_credit_guard` and `test_gate_state_hash_invalidation_and_budget_caps`.

## Required end state

### production.json (schema 2, written by new_film.py)
Keys: `schema_version: 2`, `film_uid` (uuid4 hex from `uuid` or `secrets`, never derived from the title), `title`, `slug`, `aspect`, `audio_mode` (default `voiceover_post`), `captions`, `mode` (`gated` | `autonomous`), `budget_ceiling_vnd` (int or null), `spent_vnd: 0`, `confirmed_estimate_vnd: null`, `gates: {}`, `submits: []`, `rerolls: {}`, `qa_verdicts: {}`, plus any other keys new_film writes today that are not lane, project_id, or credit related. Flags: `--max-vnd` replaces `--max-credits`; remove `--lane` and `--project-id`. `--mode autonomous` requires a positive `--max-vnd`. `--max-vnd` <= 0 is an error.

### gate_state.py
- `load_prod` refuses (exit non-zero, message contains `schema_version`) any production.json without `schema_version == 2`. This applies to every subcommand.
- `GATE_FILES["shots"]` and `GATE_FILES["canary"]` include `models.json`.
- `log-submit <film> --id <request id> --kind video|image|voice|plate --request-hash <hex> --quoted-vnd <int> [--json]`:
  - Refuse if any earlier submit for this id is in state `pending`, `created`, or `timeout_reconcile` (no concurrent or blind resubmit).
  - Reroll rule: count earlier submits for this id whose final state is `succeeded` (each later submit replaces a defective take). If that count >= MAX_REROLLS (2), refuse. Submits that ended `failed` or `cancelled` never count.
  - Ceiling rule: open = sum of `quoted_vnd` of submits in state `pending`. If `budget_ceiling_vnd` is set and spent_vnd + open + quoted > ceiling, refuse.
  - Estimate rule: if mode is `autonomous` and `confirmed_estimate_vnd` is null, refuse with a message naming `confirm-estimate`. If `confirmed_estimate_vnd` is set and spent_vnd + open + quoted > it, refuse with a message saying a new human confirmation is needed.
  - A refused call writes nothing and prints no key.
  - On success append `{"id", "kind", "attempt", "request_hash", "idempotency_key", "quoted_vnd", "charged_vnd": 0, "state": "pending", "generation_id": "", "refunded": false, "submitted_at"}` where attempt = number of earlier submits for this id and idempotency_key = `<film_uid>-<id>-<request_hash[:12]>-a<attempt>`. Print the key (and the record with --json).
- New `record-create <film> --id <id> --cost-vnd <int> --generation-id <str> [--json]`: the latest submit for the id must be `pending`; set state `created`, `charged_vnd = cost`, `generation_id`; add cost to `spent_vnd`.
- `record-result <film> --id <id> --state succeeded|failed|cancelled|timeout_reconcile [--refunded] [--generation-id] [--output-path] [--qa-status unset|pass|fail] [--note] [--json]`: applies to the latest submit for the id (state `created` or `timeout_reconcile`; `pending` also allowed for a create that never returned, with charged 0). With `--refunded`: subtract `charged_vnd` from `spent_vnd`, set `charged_vnd` 0 and `refunded` true. `timeout_reconcile` keeps the charge and blocks new submits for the id until a later record-result sets a final state. Keep the existing qa_verdicts behavior.
- New `confirm-estimate <film> --total-vnd <int> [--json]`: positive int; must be <= budget_ceiling_vnd when the ceiling is set; sets `confirmed_estimate_vnd`.
- Remove `--command`, `--shot`, `--quoted-credits`, `--charged-credits`, `--media-id`, and every `credit` name. No aliases.
- Every write is atomic: write a temporary file in the same directory, then `os.replace`.

### media_index.py (new)
`media_index.py add <film> --path <rel path> --url <https url> [--json]`, `get <film> --path <rel> [--json]`, `invalidate <film> --path <rel> [--json]`. Store `<film>/media.json` as `{"files": {"<sha256>": {"path": "<rel>", "url": "<url>", "uploaded_at": "<UTC ISO>"}}}`. The key is the current content SHA-256 of the file. `get` exits 3 with a message when the file's current SHA-256 has no entry (new or changed file). `add` requires an `https://` URL. Paths must resolve inside the film directory (reject absolute paths, `..` escapes, and symlinks leaving the dir). It also refuses a production.json without `schema_version == 2`. Atomic writes. Standard library only.

### build_review.py
Show `spent_vnd` and `budget_ceiling_vnd` in VND; remove the lane line and credit names. Refuse a non-schema-2 project. Leave its QA input (clip_qa motion files) as it is; Phase 4 replaces that.

### compile_film.py
Add only the schema check: refuse a production.json without `schema_version == 2` with a COMPILE ERROR that names `schema_version`. Change nothing else in it.

## Invariants & Boundaries
- Preserve: sha256 gate hashing behavior of approve and check; compile_film.py behavior other than the schema check; Python 3.11+ standard library only; no network.
- Out of Scope: clip_qa or clip_check, docs, manifests, MCP configs, upstream folders `skills/gflow-cli/` and `skills/video-production/`.

## Files
Allowed production and test paths:
- `skills/film-studio/scripts/new_film.py` (modify)
- `skills/film-studio/scripts/gate_state.py` (modify)
- `skills/film-studio/scripts/build_review.py` (modify)
- `skills/film-studio/scripts/media_index.py` (create)
- `skills/film-studio/scripts/compile_film.py` (modify: schema check only)
- `tests/compile-test.py` (modify)

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-03/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-03/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `spike.md`, `.handover.md`, `prompt.md`, fixtures, other phases, dependencies, or secrets. Do not call nov.ai or any network service.

## Tasks
- task-1: RED: rewrite `test_new_film_and_autonomous_credit_guard` and `test_gate_state_hash_invalidation_and_budget_caps` (rename freely) and add tests for: schema 2 scaffold keys and random film_uid; autonomous without --max-vnd fails; pending-quote ceiling (two pending submits plus a third exceeding the ceiling is refused and writes nothing); key format and `-a0`/`-a1`; concurrent submit refusal; record-create spend; refund reversal; failed submits not counting as rerolls; 2 succeeded takes then refusal; confirm-estimate required in autonomous mode and exceeded-estimate refusal; schema_version refusal in gate_state, build_review, compile_film, media_index; models.json in shots and canary gate files. Update every other test that scaffolds a project to the new flags.
- task-2: GREEN: implement new_film.py and gate_state.py; add the compile_film.py schema check.
- task-3: RED then GREEN: media_index.py tests (add/get/invalidate, changed file -> get exit 3, path escape rejection, non-https rejection) and implementation; build_review.py VND display.

## Done When
- A log-submit whose quote plus pending quotes exceeds the ceiling exits non-zero and writes no key.
- Two log-submit calls for one request id (the first resolved as failed) produce keys ending in `-a0` and `-a1`.
- A production.json without `schema_version: 2` makes each script exit non-zero with a message that names `schema_version`.
- `grep -rn -i 'credit' skills/film-studio/scripts/` prints nothing.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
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

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`; write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-03/`. Leave Coordinator skills and Refract job submission to the Coordinator. Do not commit, stage, reset, or stash.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-03/journal.md`, then return that block and the matching status line from `erp.md`.
