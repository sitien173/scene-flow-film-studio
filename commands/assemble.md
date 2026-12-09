---
description: "Assemble verified clips with local ffmpeg concat filter, add voiceover/captions, verify with clip_check.py --final, and build review/index.html (Stage 6)."
argument-hint: "[film-folder]"
---

Run Stage 6 Assembly and Review Board for `$ARGUMENTS` (or the current directory).

1. Load the `film-studio` skill and follow `references/assembly-and-review.md`.
2. Assemble `<film>/final/<slug>.mp4` locally with `ffmpeg`'s `concat` filter at `-r 24 -fps_mode cfr` (using QSV/VAAPI hardware encoding when available and `libx264` fallback), applying `-an` for `silent_strip`, mixing downloaded nov.ai voiceover tracks (and optional ducked music) for `voiceover_post`, and attaching or burning script-sourced `.srt` captions per `production.json`. Use `stitch_videos` only for a quick preview cut or when `ffmpeg` is missing.
3. Verify stream duration parity (`av_duration_delta_s <= 0.1` s when audio is present) via `python3 "<skill>/scripts/clip_check.py" "<film>/final/<slug>.mp4" --final`, run `python3 "<skill>/scripts/build_review.py" "<film>" --json`, and report `<film>/final/<slug>.mp4` and `<film>/review/index.html`.
