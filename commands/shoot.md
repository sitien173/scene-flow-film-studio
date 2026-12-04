---
description: "Shoot the canary clip first, gate it with clip_qa.py and 1 fps temporal review, then run foreground batch generation (Stage 5)."
argument-hint: "[film-folder] [--max-credits N]"
---

Run Stage 5 Canary and Batch Shoot for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and verify `gate_state.py check <film> --gate shots` passes.
2. Shoot one canary beat in the foreground after logging intent with `gate_state.py log-submit`, run `clip_qa.py <film>/clips`, and delegate 1 fps strip inspection to `film-studio:qa-reviewer`.
3. Pause for filmmaker approval of the canary clip (`gate_state.py approve <film> --gate canary`), then shoot remaining `rebill_shots` sequentially in the foreground (1 to 2 clips per call), reconciling any exit `7` or `9` timeouts against Flow media status before retrying. Offer `/film-studio:assemble` when complete.
