---
description: "Design 180-degree blocking, named camera setups, and shot selection in shots.json, then compile 8-slot prompts and build/requests.json (Stage 4)."
argument-hint: "[film-folder]"
---

Run Stage 4 Cinematic Language, Shot Selection, and Compilation for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and read `references/cinematic-language.md`.
2. Delegate to `film-studio:cinematographer` (or follow `agents/cinematographer.md` inline) to populate `bible.json["setups"]` and `<film>/shots.json` (`[a-z]{2}\d{2}` IDs, 180-degree `axis_owner`, motivated moves, and nov.ai mode routing validated against `models.json`).
3. Run `python3 "<skill>/scripts/compile_film.py" "<film>" --json`, present the shot plan, `defaulted_params`, `rebill_count`, and `rebill_ids`, and pause for filmmaker sign-off before running `gate_state.py approve <film> --gate shots` and offering `/film-studio:shoot`.
