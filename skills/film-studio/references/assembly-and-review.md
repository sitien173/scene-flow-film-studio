# Quality Gates, Assembly, and Review Board

Reference module for Stage 5 and Stage 6 of [`../SKILL.md`](../SKILL.md). Covers mechanical clip verification (`clip_check.py`), 1 fps temporal strip and visual lip-sync review, local `ffmpeg` assembly, captioning, audio mixing, and HTML review board generation.

## 1. Two-Layer Clip Verification (`clip_check.py` + Temporal Strip Pass)

Run mechanical checks first, then the mandatory 1 fps visual strip pass:

```bash
python3 skills/film-studio/scripts/clip_check.py <film>/clips
```

Optional flags: `--aspect 16:9|9:16|1:1|4:3|3:4` (inferred from `<film>/production.json` when omitted), `--json` (emit JSON to stdout), and `--strip` (generate 1 fps contact strips only).

`clip_check.py` inspects every `*.mp4` in `<film>/clips`, writes `<film>/clips/clip_check.json`, and generates `<film>/clips/<id>_1fps.png` (4 columns, row-major, `cell k = second k`).

1. **Mechanical report (`clip_check.json` — 11 keys per clip):**
   - `has_video`: video stream present.
   - `has_audio`: audio stream present.
   - `duration_s`: container or stream duration in seconds.
   - `width`, `height`: display dimensions (accounting for stream rotation).
   - `aspect_ok`: true when display ratio matches target aspect within `2%` (`null` if no aspect set).
   - `av_duration_delta_s`: absolute delta in seconds between video and audio streams (`null` if audio is absent).
   - `black_segments`: detected black segments (`>= 0.5` s) as `[{"start_s": ..., "end_s": ...}]`.
   - `freeze_segments`: detected frozen segments (`>= 1.0` s) as `[{"start_s": ..., "end_s": ...}]`.
   - `strip_path`: relative filename of `<id>_1fps.png`.
   - `pass`: true when `has_video` is true, `aspect_ok` is not false, `black_segments` is empty, and `freeze_segments` is empty (and in `--final` mode with audio, `av_duration_delta_s <= 0.1` s).
   Exit codes: `0` all pass, `1` one or more fail, `2` usage or missing `ffprobe`/`ffmpeg` error.
2. **Mandatory 1 fps temporal pass (`qa-reviewer`) and visual lip-sync check:**
   Inspect every `<id>_1fps.png` cell by cell (`cell k = second k`, 4 columns, row-major) across all seven temporal defect classes:
   - `object_scale_drift`: object or landmark grows or shrinks under a locked camera.
   - `materialisation_or_dissolve`: object or detail appears mid-shot or dissolves away.
   - `identity_swap`: recurring actor's face shifts to a different person across seconds.
   - `wardrobe_change`: clothing color, cut, or print mutates mid-shot.
   - `background_morph`: room walls, windows, or horizon rearrange behind subjects.
   - `extra_limb_or_person`: limb or person count changes across cells.
   - `axis_break`: subject flips across the 180-degree screen-direction axis mid-shot.
   Also check frame edges for letterbox bars or borders. For `native_dialogue` shots, verify lip sync by eye when viewing the clip (automatic lip-sync measurement is not used). In `voiceover_post`, characters speak on camera and move their lips, and sync is approximate. For `voiceover_post` shots, check that the speaker visibly speaks during the line and report a gross mismatch.
3. **Record verdicts in `<film>/qa/verdicts.json` and `production.json`:**
   ```json
   {
     "ka01": {
       "status": "PASS",
       "defects": [],
       "transcript": "You came before the tide turned.",
       "recommended_fix": ""
     }
   }
   ```
   Record the final submit result and QA status in [`../scripts/gate_state.py`](../scripts/gate_state.py):
   ```bash
   python3 skills/film-studio/scripts/gate_state.py record-result <film> \
     --id ka01 --state succeeded --output-path clips/ka01.mp4 \
     --qa-status pass --note "clean canary take" --json
   ```
   Because `record-result` closes an attempt into a final state and cannot be called twice for the same attempt, run clip QA before recording `succeeded` with `--qa-status pass|fail` (`record-result` stores `qa_status` on the submit record as well as in `qa_verdicts`). On `FAIL`, delete `<id>.mp4`; the shot stays in `pending_ids` (from `python3 skills/film-studio/scripts/compile_film.py <film> --check-only --json`), so no recompile is needed unless an upstream input changes. Change one variable if restaging (recompiling only if an input changed), and re-shoot up to `MAX_REROLLS = 2` using the request's `hash` from `build/requests.json` as `--request-hash`. For `chain` submits, pass `--source-sha256 <sha256 of clips/<chain_from>.mp4>` to `gate_state.py log-submit`; replacing an upstream clip automatically returns downstream `chain` shots to `pending_ids`.

## 2. Local `ffmpeg` Final Assembly

Always assemble the final cut locally using the **`concat` filter**, never `-f concat` demuxer (mixed input frame rates cause cumulative AV drift across cuts). Normalize every segment, including title cards, to `-r 24 -fps_mode cfr` and `48000` Hz AAC audio.

**Encoder selection order:**
1. Intel Quick Sync Video (`h264_qsv` / `hevc_qsv`) when available.
2. VAAPI (`h264_vaapi` / `hevc_vaapi`) when available.
3. CPU `libx264` fallback.

```bash
# Native dialogue preserved (portable libx264 baseline; substitute h264_qsv or h264_vaapi when available)
ffmpeg -y -i <film>/clips/ka01.mp4 -i <film>/clips/ka02.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" -r 24 -fps_mode cfr -c:v libx264 -crf 20 -pix_fmt yuv420p \
  -c:a aac -ar 48000 <film>/final/<slug>.mp4
```

- **`silent_strip`:** Concatenate video streams only (`[0:v][1:v]concat=n=2:v=1:a=0[v]`) and pass `-an` so any synthesized audio is stripped cleanly.
- **`voiceover_post`:** Concatenate video streams cleanly (`a=0`), align downloaded voiceover clips (`clips/<id>-vo01.*`) to shot cue times with `adelay` and `amix` (ducking optional music with `sidechaincompress`), and mux into `<film>/final/<slug>.mp4`.
- **`stitch_videos` MCP tool:** Use `stitch_videos` **only** for a quick preview cut or when local `ffmpeg` is missing. It joins 2 to 20 clip URLs (`fade`, `dissolve`, or `slideleft` transitions, optional music) and does not burn captions or mix multi-track voiceover.

## 3. Captions, Title Cards, Final Verification, and Review Board

- **Script-sourced captions:** Always author `.srt` subtitles verbatim from `<film>/script.md`. Deliver `<film>/final/<slug>.srt` for `sidecar_srt`, or burn captions with `ffmpeg -vf subtitles=<film>/final/<slug>.srt` for `burned_in`.
- **Multi-line title cards:** Use one `drawtext` filter per line; a literal `\n` inside one `drawtext` renders raw escape characters on several `ffmpeg` builds.
- **Final cut parity gate (`--final`):**
  ```bash
  python3 skills/film-studio/scripts/clip_check.py <film>/final/<slug>.mp4 --final
  ```
  Confirm exit code `0`, zero black/freeze segments, valid aspect, and `av_duration_delta_s <= 0.1` s when audio is present.
- **HTML Review Board:**
  ```bash
  python3 skills/film-studio/scripts/build_review.py <film> --json
  ```
  Generates `<film>/review/index.html` pairing `<film>/final/<slug>.mp4`, VND spend and ceiling from `production.json`, `clips/clip_check.json` metrics, `<id>_1fps.png` strips, `qa/verdicts.json` findings, and compiled 8-slot prompts.
