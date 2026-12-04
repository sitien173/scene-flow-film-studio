---
description: "Build voiced Flow character entities (or Lane B Rung 2 plates), chained location plates, and scale-anchored prop sheets (Stage 3)."
argument-hint: "[film-folder]"
---

Run Stage 3 World, Cast, and Prop Design for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill, read `references/world-and-cast.md`, and verify `gate_state.py check <film> --gate vision` passes.
2. Execute all `gflow` CLI asset commands in the foreground of the main session (never inside a sub-agent): audition voices, mint Rung 1 character entities on Lane A (or Rung 2 `nano2` turnaround plates with `rung_blocker` on Lane B), anchor-chain environment plates (`t2i -> i2i --ref`), and generate blank scale-anchored prop sheets.
3. Update `<film>/bible.json` with all `entity_id` and `plates/*.png` paths, then offer `/film-studio:shots`.
