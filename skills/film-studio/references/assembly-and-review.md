# Quality Gates, Assembly, and Review Board

Reference module for Stage 5 and Stage 6 of [`../SKILL.md`](../SKILL.md). Covers quantitative and temporal clip verification, Lane A and local `ffmpeg` assembly, captioning, audio finishing, and HTML review generation.

## 1. Two-Layer Clip Verification (`clip_qa.py` + Temporal Strip Pass)

Run mechanical gates first, then the mandatory 1 fps visual strip pass:

```bash
python3 skills/video-production/clip_qa.py <film>/clips
```

`clip_qa.py` matches `<film>/clips/[a-z]{2}\d{2}.mp4` and writes `<film>/clips/motion.json`, `<film>/clips/motion_face.json`, and `<film>/clips/<id>_1fps.png` (cell `k` = second `k`, row-major).

1. **Mechanical thresholds:**
   - `speech_onset_s <= 1.6` s on spoken shots.
   - `face_motion_p10 > 0.15` on performance singles.
   - `sync_lag_s` within `-0.045` s to `+0.125` s when `sync_r >= 0.3`.
   - **Wordless clip guard:** If a non-dialogue shot flags `DRIFT`, run `python3 skills/video-production/clip_qa.py --selftest <film>/clips/<id>.mp4`. If the injected `0.2` s shift is not recovered, disregard the sync correlation reading.
   - **Optional ASR word-hit gate:** When `faster_whisper` is installed or `gflow video transcribe` is configured, verify `>= 70%` of scripted words land without end-of-clip truncation.
2. **Mandatory 1 fps temporal pass (`qa-reviewer`):**
   Hallucinated or growing objects **increase** motion scores while failing across time. Inspect `<id>_1fps.png` cell by cell in order against all seven temporal failure classes from [`../../video-production/SKILL.md`](../../video-production/SKILL.md):
   - `object_scale_drift`
   - `materialisation_or_dissolve`
   - `identity_swap`
   - `wardrobe_change`
   - `background_morph`
   - `extra_limb_or_person`
   - `axis_break`
3. **Record verdicts in `<film>/qa/verdicts.json`:**
   ```json
   {
     "ka01": {
       "status": "PASS",
       "defects": [],
       "transcript": "You came before the tide turned."
     }
   }
   ```
   Also update `production.json` via [`../scripts/gate_state.py`](../scripts/gate_state.py) `record-result --qa-status pass|fail`. On `FAIL`, delete `<id>.mp4`, modify one upstream cause, re-compile, and re-shoot up to `MAX_REROLLS = 2`.

## 2. Final Assembly: Lane A versus Local `ffmpeg`

### Lane A Server-Side Concatenation (Credit-Free)
When `lane == "A"`, `audio_mode == "native_dialogue"`, and no local audio stripping or re-timing is needed:
```bash
# Trim any `video extend` segments to 0-7s to remove the trailing frozen second
gflow scene create --project "$PROJECT_ID" "$WF_01" "$WF_02:0-7" --out-file <film>/final/<slug>.mp4
```

### Local `ffmpeg` Concat-Filter Assembly (Lane B, Post-Audio, or Custom Encoding)
Always join with the **`concat` filter**, never `-f concat` demuxer (mixed input frame rates cause cumulative lip-sync drift across cuts). Normalize every segment, including title cards, to `24` fps constant frame rate (`-fps_mode cfr`) and `48000` Hz audio.

**Encoder selection order on Linux:**
1. Intel Quick Sync Video (`h264_qsv` / `hevc_qsv`) when `/dev/dri/renderD128` QSV initializes cleanly.
2. VAAPI (`h264_vaapi` / `hevc_vaapi`) on `/dev/dri/renderD128`.
3. CPU `libx264` fallback.

```bash
# Concat filter with native audio preserved (CPU libx264 portable baseline; substitute h264_qsv/vaapi when verified)
ffmpeg -y -i <film>/clips/ka01.mp4 -i <film>/clips/ka02.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" -r 24 -fps_mode cfr -c:v libx264 -crf 20 -pix_fmt yuv420p \
  -c:a aac -ar 48000 <film>/final/<slug>.mp4
```

For `audio_mode == "silent_strip"`, concatenate `[0:v][1:v]concat=n=2:v=1:a=0[v]` with `-an` so Veo's synthesized room tone is stripped cleanly. For `audio_mode == "voiceover_post"` with optional music ducking, generate narration via `gflow audio narrate` and assemble with `gflow video assemble <clips...> --voiceover voice.wav --clip-volume 0.15 --duck --out-file <film>/final/<slug>.mp4` or an `ffmpeg` `sidechaincompress` filter.

## 3. Captions, Title Cards, and Final Verification

- **Script-sourced captions:** Always author `.srt` text from `<film>/script.md`, never raw ASR output, so viewer subtitles remain exact even if pronunciation softened a consonant. Burn captions via `gflow video captions --srt <film>/final/<slug>.srt --out-file <film>/final/<slug>_captioned.mp4` or `ffmpeg -vf subtitles=...`.
- **Multi-line title cards:** Use one `drawtext` filter per line; a `\n` inside a single `drawtext` renders literal characters on several `ffmpeg` builds.
- **Stream-length gate on the final cut:**
  ```bash
  python3 skills/video-production/clip_qa.py <film>/final/<slug>.mp4
  ```
  Confirm `a/v` stream duration delta sits within `+-0.100s`.
- **HTML Review Board:**
  ```bash
  python3 skills/film-studio/scripts/build_review.py <film> --json
  ```
  Deliver `<film>/final/<slug>.mp4` alongside `<film>/review/index.html`.
