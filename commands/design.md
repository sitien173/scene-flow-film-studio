---
description: "Generate cast turnaround plates, anchor-chained location plates, and scale-anchored prop sheets on nov.ai (Stage 3)."
argument-hint: "[film-folder]"
---

Run Stage 3 World, Cast, and Prop Design for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill, read `references/world-and-cast.md`, and verify `gate_state.py check <film> --gate vision` passes.
2. Generate all plates sequentially in the main session (never inside a sub-agent, never two paid calls at once) through the 8-step Paid Request Flow (`--id plate-<name> --kind plate` in `gate_state.py log-submit`, confirming total estimated VND spend via `gate_state.py confirm-estimate` before the first paid call in `autonomous` mode): cast turnaround plates, anchor wide location plates, anchor-chained reverse/detail plates, and blank scale-anchored prop sheets.
3. Download outputs immediately into `<film>/plates/`, index uploaded local references with `media_index.py`, record all `plates/*.png` paths and voice settings in `<film>/bible.json`, and offer `/film-studio:shots`.
