---
description: "Author the Directorial Vision treatment (<film>/treatment.md) and initialize <film>/bible.json (Stage 2)."
argument-hint: "[film-folder]"
---

Run Stage 2 Directorial Vision for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and verify `gate_state.py check <film> --gate script` passes.
2. Delegate to `film-studio:director` (or follow `agents/director.md` inline) to author `<film>/treatment.md` and initialize `<film>/bible.json` (optical/color tokens, verbatim location geometry, discrete static lighting states, and voice strategy including cross-clip drift warnings when `native_dialogue` is selected).
3. Present `treatment.md` and pause for filmmaker sign-off before running `gate_state.py approve <film> --gate vision` and offering `/film-studio:design`.
