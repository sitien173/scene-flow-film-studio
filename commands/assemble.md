---
description: "Assemble verified clips via Lane A scene create or ffmpeg concat filter, add captions/audio, and build review/index.html (Stage 6)."
argument-hint: "[film-folder]"
---

Run Stage 6 Assembly and Review Board for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and follow `references/assembly-and-review.md`.
2. Join verified clips via `gflow scene create` on Lane A (trimming `extend` segments to `0-7` s) or local `ffmpeg` concat filter at `-r 24 -fps_mode cfr` (QSV/VAAPI hardware encode when available, `libx264` fallback), applying `-an`, voiceover/music ducking, or script-sourced captions per `production.json`.
3. Verify stream duration parity within `0.1 s` via `clip_qa.py <film>/final/<slug>.mp4`, run `build_review.py <film> --json`, and report `<film>/final/<slug>.mp4` and `<film>/review/index.html`.
