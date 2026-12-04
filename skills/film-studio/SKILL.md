---
name: film-studio
description: "Direct and produce a multi-shot AI film on Google Flow with gflow through a 7-stage studio pipeline: script breakdown, directorial vision and treatment, world and cast bible, cinematic language and shot selection, deterministic 8-slot prompt compilation, canary-gated or --max-credits autonomous shooting, temporal QA, and assembly. Use when the user asks to direct an AI film, build a film studio workflow, write a directorial treatment, design camera blocking and shot selection, or run a stage-gated film production."
---

# Film Studio

Orchestrate a multi-shot AI film from initial premise to verified final cut using Google Flow (`gflow` CLI and MCP server).

- Per-command syntax and flags live in [`../gflow-cli/SKILL.md`](../gflow-cli/SKILL.md).
- Calibrated engine constraints and `clip_qa.py` gates live in [`../video-production/SKILL.md`](../video-production/SKILL.md).
- Creative and compilation contracts live in [`references/directorial-vision.md`](references/directorial-vision.md), [`references/world-and-cast.md`](references/world-and-cast.md), [`references/cinematic-language.md`](references/cinematic-language.md), and [`references/assembly-and-review.md`](references/assembly-and-review.md).

## Active Model Precedence

Google Flow retires `omni-flash`, `veo-fast`, and `veo-quality` on 2026-12-05. Wherever bundled skills mention a retired alias, substitute the active model below:

| Retired Alias | Active Replacement | Reference Cap | Durations |
|---|---|---|---|
| `omni-flash`, `veo-quality` (with or without refs) | `omni-1.2` | 7 | Integers `3..15` s (`<= 10` s with `--end-frame`) |
| `veo-fast` | `veo-lite` | 3 | `4`, `6`, `8` s (also required for `video chain`) |
| `image4` / `imagen4` | `nano2` (bulk plates), `nano-pro` (hero stills), `nano2-lite` | 10 (`nano2`, `nano-pro`), 3 (`nano2-lite`) | Image |

## MCP versus CLI Execution Boundary

`mcp_config.json` and `.mcp.json` run `gflow mcp run` without `--no-spend`, keeping direct MCP tools available for ad-hoc single-asset requests. Inside a studio project (`<film>/`), route operations strictly as follows:

| Operation | Required Route | Reason |
|---|---|---|
| Auth status, capabilities, credit balance, project list, media check, instruction cards | `gflow` MCP tools or read-only CLI | Zero file-output path restrictions |
| `project create`, `character create`, `image t2i` / `i2i` plates, `video` shoots, `movie run`, `scene create` | Foreground `gflow` CLI in main session | Writes directly to `<film>/plates/` and `<film>/clips/` without `GFLOW_CLI_OUTPUT_DIR` HTTP 400 errors; enforces `--max-credits` and exit-code reconciliation |
| `clip_qa.py`, `ffmpeg`, `ffprobe`, studio Python scripts | Foreground local CLI in main session | Local verification and assembly |

Never invoke `gflow` CLI or MCP tools inside a sub-agent, and never run two `gflow` calls concurrently on the same browser profile.

## Sub-Agent Dispatch and Standalone Fallback

Dispatch file-only role sub-agents when the host provides sub-agent tools; otherwise read the corresponding `agents/<role>.md` file in the plugin root and execute its steps inline yourself:

- Stage 1 Script Breakdown: `script-breakdown` (`agents/script-breakdown.md`)
- Stage 2 Directorial Vision: `director` (`agents/director.md`)
- Stage 4 Shot Selection: `cinematographer` (`agents/cinematographer.md`)
- Stage 5 and Stage 6 Temporal QA: `qa-reviewer` (`agents/qa-reviewer.md`)

## Seven-Stage Studio Workflow

Enforce stage progression through [`scripts/gate_state.py`](scripts/gate_state.py). Editing an approved artifact changes its `sha256` hash and reopens downstream gates automatically.

### Stage 0: Intake, Host Probe, and Project Scaffold
1. Collect premise, deliverable purpose, aspect (`16:9` or `9:16`), target length, `audio_mode` (`native_dialogue`, `voiceover_post`, or `silent_strip`), `captions` (`none`, `burned_in`, or `sidecar_srt`), and execution `mode` (`gated` default, or `autonomous` requiring an explicit `--max-credits <N>`).
2. Verify `gflow auth status` and `gflow credits user --json`.
3. Create or reuse a Flow project (`gflow project create --name "<title>" --json > project.json`) and probe its final browser URL per [`../video-production/SKILL.md`](../video-production/SKILL.md) Step 2 to classify `lane` as `A` (`labs.google`) or `B` (`flow.google.com`).
4. Scaffold `<film>/` via [`scripts/new_film.py`](scripts/new_film.py):
   ```bash
   python3 skills/film-studio/scripts/new_film.py <film_dir> \
     --title "<title>" --aspect 16:9 --lane A --project-id "<uuid>" \
     --audio-mode native_dialogue --captions burned_in --mode gated
   ```
   Completion criterion: `<film>/brief.md` and `<film>/production.json` exist with verified `lane` and `project_id`.

### Stage 1: Script Breakdown (Gate 1)
1. Dispatch `script-breakdown` (or follow `agents/script-breakdown.md` inline) to produce `<film>/script.md` containing scene slugs, verbatim spoken lines, speaker order, delivery cues, physical action beats, and the required cast, location, and prop inventory.
2. In `gated` mode, present `script.md` to the filmmaker and pause; once confirmed (or immediately in `autonomous` mode), lock Gate 1:
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate script
   ```
   Completion criterion: `gate_state.py check <film_dir> --gate script` exits `0`.

### Stage 2: Directorial Vision (Gate 2)
1. Read [`references/directorial-vision.md`](references/directorial-vision.md). Dispatch `director` (or follow `agents/director.md` inline) to write `<film>/treatment.md` and initialize `<film>/bible.json` with dramatic thesis, optical and color tokens, discrete static `lighting_states`, and acoustic strategy. On Lane B, warn explicitly if `native_dialogue` is selected because `character create` exits `7` on `flow.google.com` and Rung 2 plates do not lock character voices across clips.
2. In `gated` mode, pause for filmmaker sign-off on `treatment.md`; then lock Gate 2:
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate vision
   ```
   Completion criterion: `gate_state.py check <film_dir> --gate vision` exits `0`.

### Stage 3: World, Cast, and Prop Assets
1. Read [`references/world-and-cast.md`](references/world-and-cast.md) and build all free visual and identity anchors in the main session via foreground `gflow` CLI:
   - **Cast:** Audition voices via `gflow character voices --json`. On Lane A, mint Rung 1 character entities (`gflow character create ... --json > cast_<name>.json`), creating separate entities for distinct costume states with byte-identical `face_prompt`. On Lane B, generate Rung 2 turnaround plates with `nano2` and record `rung: 2` plus `rung_blocker` in `bible.json`.
   - **Locations:** Generate each anchor wide plate via `gflow image t2i --model nano2`, then chain every reverse or close angle serially via `gflow image i2i --ref <anchor> --model nano2`.
   - **Props:** Generate blank, scale-anchored prop sheets via `gflow image t2i --model nano2`.
2. Record every `entity_id` and `plates/*.png` path in `<film>/bible.json`.
   Completion criterion: Every cast, location, and prop asset referenced in `bible.json` exists on disk or in the Flow project with zero character-name filename collisions.

### Stage 4: Cinematic Language, Shot Selection, and Compilation (Gate 3)
1. Read [`references/cinematic-language.md`](references/cinematic-language.md). Dispatch `cinematographer` (or follow `agents/cinematographer.md` inline) to author `<film>/shots.json` with 180-degree `axis_owner`, named camera setups, motivated camera moves, and `gflow` mode selection (`r2v`, `composited_i2v`, `i2v`, `extend`, `chain`, `t2v`). Optionally generate a `$0` multi-panel visual storyboard (`plates/storyboard_grid.png`) to inspect shot-scale progression and axis continuity.
2. Compile and lint the project with [`scripts/compile_film.py`](scripts/compile_film.py):
   ```bash
   python3 skills/film-studio/scripts/compile_film.py <film_dir> --json
   ```
   Fix every reported `COMPILE ERROR` before proceeding. Report `rebill_count` and `rebill_shots` to the filmmaker.
3. In `gated` mode, pause for filmmaker approval of `shots.json`, plates, and `rebill_count`; then lock Gate 3:
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate shots
   ```
   Completion criterion: `compile_film.py` and `gate_state.py check <film_dir> --gate shots` both exit `0`.

### Stage 5: Canary Shoot and Foreground Batch Generation (Gate 4)
1. **Canary shot first:** Execute only the first representative dialogue or hero-prop shot in the foreground, logging pre-submit intent first via `gate_state.py log-submit`.
2. Run `python3 skills/video-production/clip_qa.py <film_dir>/clips` and dispatch `qa-reviewer` (or follow `agents/qa-reviewer.md` inline) to inspect `<id>_1fps.png` across all 7 temporal defect classes, writing `<film_dir>/qa/verdicts.json` and recording the result via `gate_state.py record-result`.
3. In `gated` mode, pause for filmmaker sign-off on the canary clip, then lock Gate 4 (`gate_state.py approve <film_dir> --gate canary`).
4. **Foreground batch:** Shoot remaining `rebill_shots` sequentially in the foreground (1 to 2 clips per tool invocation), checking `credit_ceiling` before every submit via `gate_state.py log-submit`:
   - **Exit 9 (`TransportTimeoutError`) or Exit 7 (`RpcResponseUnavailableError`):** Never resubmit blindly. Reconcile via `gflow data media <id> --check -o json` or `gflow generations list videos --json` before downloading or retrying.
   - **Refusals (`PUBLIC_ERROR_UNUSUAL_ACTIVITY` or Exit 25):** Stop immediately, keep completed clips, and report the cooldown or prompt revision needed.
   - **Defective takes:** Delete clip, change one variable, and re-roll at most twice (`MAX_REROLLS = 2`); after two failures on one shot, stop and restage the beat.
   Completion criterion: Every shot in `shots.json` has a verified `<id>.mp4` in `<film>/clips/`.

### Stage 6: Full QA, Assembly, and Review Deliverable
1. Follow [`references/assembly-and-review.md`](references/assembly-and-review.md): run `clip_qa.py <film_dir>/clips` (plus `--selftest` before acting on lip-sync drift in wordless clips) and complete `qa-reviewer` temporal strip checks for all clips.
2. Assemble `<film>/final/<slug>.mp4` via `gflow scene create` on Lane A (trimming `extend` segments to `0-7` s) or local `ffmpeg` concat filter at `-r 24 -fps_mode cfr` using hardware QSV/VAAPI encoding where available and `libx264` fallback. Apply `-an` if `audio_mode == "silent_strip"`, or mix voiceover/music and burn script-sourced captions when requested.
3. Verify stream-length parity (`av_duration_delta_s` within `0.1 s`) via `python3 skills/video-production/clip_qa.py <film_dir>/final/<slug>.mp4`, and build `<film>/review/index.html` via [`scripts/build_review.py`](scripts/build_review.py).
   Completion criterion: `final/<slug>.mp4` passes stream-length verification and `review/index.html` exists on disk.
