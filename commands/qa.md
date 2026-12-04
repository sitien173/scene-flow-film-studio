---
description: "Run clip_qa.py mechanical gates and 1 fps temporal strip inspection across all rendered clips."
argument-hint: "[film-folder]"
---

Run quality verification on `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and read `references/assembly-and-review.md`.
2. Run `python3 "<plugin>/skills/video-production/clip_qa.py" "<film>/clips"` (and `--selftest` on any wordless clip flagged as `DRIFT`).
3. Delegate 1 fps contact strip review (`<id>_1fps.png`) to `film-studio:qa-reviewer` to write `<film>/qa/verdicts.json` with exact second citations, update `gate_state.py record-result`, and report passing vs failing shots.
