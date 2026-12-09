---
description: "Design 180-degree blocking, named camera setups, and shot selection in shots.json, then compile 8-slot prompts and build/requests.json (Stage 4)."
argument-hint: "[film-folder]"
---

Run Stage 4 Cinematic Language, Shot Selection, and Compilation for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and read `references/cinematic-language.md`.
2. Delegate to `film-studio:cinematographer` (or follow `agents/cinematographer.md` inline) to populate `bible.json["setups"]` and `<film>/shots.json` (`[a-z]{2}\d{2}` IDs, 180-degree `axis_owner`, motivated moves, and nov.ai mode routing validated against `models.json`).
3. Run `python3 "<skill>/scripts/compile_film.py" "<film>" --json`, present the shot plan with the cinematographer's beat table (stillness, turn, payoff to shot IDs) and same-setup cut table at Gate 3, then present `defaulted_params`, `rebill_count`, and `rebill_ids` (`rebill_ids` is the Gate 3 change diff only; Stage 5 shoots `pending_ids`), ensure prerequisite gates `script` and `vision` pass `check`, and pause for filmmaker sign-off before running `gate_state.py approve <film> --gate shots` (which binds the compiled request set via `request_digest`) and offering `/film-studio:shoot`.
