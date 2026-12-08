---
description: "Re-verify pinned models, shoot the canary clip first, gate it with clip_check.py and 1 fps temporal review, then run sequential batch generation (Stage 5)."
argument-hint: "[film-folder]"
---

Run Stage 5 Canary and Batch Shoot for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and verify `gate_state.py check <film> --gate shots` passes.
2. Call `get_model` again for each model in `<film>/models.json`. If any `version_hash` changed, update `models.json`, re-compile, and re-approve Gate 3 before spending.
3. Quote `rebill_ids` in `<film>/build/requests.json` with `estimate_price`. In `autonomous` mode (or if projected spend exceeds `confirmed_estimate_vnd`), show the total VND quote, `--max-vnd` ceiling, and `get_balance` for human confirmation and run `gate_state.py confirm-estimate <film> --total-vnd <total_vnd>`.
4. Shoot the canary shot first in the main session (never inside a sub-agent, never concurrently) through the 8-step Paid Request Flow (`media_index.py`, `estimate_price`, `gate_state.py log-submit`, `create_generation` with `strict: true`, `record-create`, `wait_generation` up to 20 minutes total, immediate download). Run `clip_check.py <film>/clips` and delegate 1 fps strip and visual lip-sync review to `film-studio:qa-reviewer`, then record the verdict with `gate_state.py record-result <film> --id <id> --state succeeded --output-path clips/<id>.mp4 --qa-status pass|fail`.
5. Pause in `gated` mode for filmmaker approval (`gate_state.py approve <film> --gate canary`), then execute remaining `rebill_ids` sequentially (one paid call at a time; extracting `chain` last frames locally with `ffmpeg`). On a 20-minute timeout, record `timeout_reconcile` and reconcile via `list_generations` without blind resubmits. Offer `/film-studio:assemble` when complete.
