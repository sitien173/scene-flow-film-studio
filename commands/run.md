---
description: "Run the entire 7-stage studio pipeline autonomously under a mandatory explicit --max-credits ceiling and fail-fast QA gates."
argument-hint: "<film-folder> --max-credits <N> [\"<brief>\"]"
---

Execute `film-studio` end-to-end in opt-in autonomous mode. Arguments: $ARGUMENTS

1. Parse `--max-credits <N>` from `$ARGUMENTS`. If `--max-credits` is missing or `<= 0`, stop immediately and ask the filmmaker for an explicit positive credit ceiling; never supply a silent default.
2. Load the `film-studio` skill and run Stage 0 (`new_film.py ... --mode autonomous --max-credits <N>`) through Stage 6 without pausing at human sign-off gates, recording each stage hash via `gate_state.py approve`.
3. Enforce fail-fast safety: check `gate_state.py log-submit` before every paid call, halt immediately on `PUBLIC_ERROR_UNUSUAL_ACTIVITY`, exit `25`, exit `45` credit-cap exhaustion, or a shot exceeding `MAX_REROLLS = 2`, and reconcile exit `7` / `9` timeouts before any retry.
4. Report `<film>/final/<slug>.mp4`, `<film>/review/index.html`, and total `credits_spent`.
