---
description: "Break down a creative brief or draft screenplay into a locked <film>/script.md (Stage 1)."
argument-hint: "[film-folder]"
---

Run Stage 1 Script Breakdown for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill.
2. Delegate to `film-studio:script-breakdown` (or follow `agents/script-breakdown.md` inline) with the project path and `<film>/brief.md`.
3. Present `<film>/script.md` and pause for filmmaker approval before running `gate_state.py approve <film> --gate script` and offering `/film-studio:direct`.
