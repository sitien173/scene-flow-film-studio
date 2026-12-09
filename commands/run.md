---
description: "Run the entire 7-stage studio pipeline autonomously under a mandatory explicit --max-vnd ceiling, human spend confirmation, and fail-fast QA gates."
argument-hint: "<film-folder> --max-vnd <N> [\"<brief>\"]"
---

Execute `film-studio` end-to-end in opt-in autonomous mode. Arguments: $ARGUMENTS

1. Parse `--max-vnd <N>` from `$ARGUMENTS`. If `--max-vnd` is missing or `<= 0`, stop immediately and ask the filmmaker for an explicit positive VND ceiling; never supply a silent default.
2. Load the `film-studio` skill and run Stage 0 (`get_balance`, `list_models`, `get_model`, write `<film>/models.json`, then `new_film.py ... --mode autonomous --max-vnd <N>`) through Stage 6, recording each stage hash via `gate_state.py approve`.
3. Before the first paid call (including Stage 3 plates), quote planned requests with `estimate_price`, display the total VND quote, `--max-vnd` ceiling, and `get_balance` result, wait for human confirmation, and run `gate_state.py confirm-estimate <film> --total-vnd <total_vnd>`. If any reroll or re-quote would push projected spend above `confirmed_estimate_vnd`, stop and request a new human confirmation.
4. Enforce fail-fast safety: run one paid call at a time in the main session (never in sub-agents), call `gate_state.py log-submit` before every `create_generation`, halt on HTTP 401, balance shortfall, ceiling/estimate exit `45`, or a shot reaching `MAX_REROLLS = 2`, and reconcile any 20-minute `timeout_reconcile` state via `list_generations` without blind resubmits.
5. Report `<film>/final/<slug>.mp4`, `<film>/review/index.html`, and total `spent_vnd`.
