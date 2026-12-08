---
description: "Run clip_check.py mechanical checks and 1 fps temporal strip inspection across all rendered clips."
argument-hint: "[film-folder]"
---

Run quality verification on `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and read `references/assembly-and-review.md`.
2. Run `python3 "<skill>/scripts/clip_check.py" "<film>/clips"` to produce `<film>/clips/clip_check.json` and 1 fps contact strips (`<id>_1fps.png`).
3. Delegate `clip_check.json`, 1 fps contact strip, and visual lip-sync inspection to `film-studio:qa-reviewer` (or follow `agents/qa-reviewer.md` inline) to write `<film>/qa/verdicts.json` with second-exact citations, record pending shot outcomes via `gate_state.py record-result --qa-status pass|fail`, and report passing vs failing shots.
