# Film Studio Plugin Design

**Status:** Confirmed 2026-12-04
**Consultation:** Refract `adviser` job `487413e7-879c-4f26-bdd4-a7c8eff2082e` recommended a single first-party `film-studio` skill with modular references, deterministic `shots.json` compilation, four file-only sub-agents, intact bundled `gflow` skills, and foreground CLI execution; user kept `gflow mcp run` without `--no-spend` while enforcing CLI routing for studio builds.

## Purpose

Build `film-studio`, a multi-harness AI film studio agent plugin for Antigravity CLI and IDE, Claude Code, and Codex powered by `gflow` MCP server and CLI on Google Flow. The plugin orchestrates end-to-end narrative and commercial filmmaking across Concept and Script Breakdown, Directorial Vision, World and Cast Design, Cinematic Language and Shot Selection, Google Flow image and video generation with Veo 3.1 and Omni models plus Nano Banana images, quantitative and temporal quality gates, and final assembly with an HTML review board.

## Users and Success Criteria

### Users
- Filmmakers and creative technologists running Antigravity CLI or IDE, Claude Code, or Codex who direct multi-shot AI films on Google Flow.
- Default workflow pauses for filmmaker sign-off at four stage gates: Script Breakdown, Directorial Vision, Shot List and Plates, and Canary Clip QA.
- Opt-in autonomous workflow runs end-to-end when invoked with an explicit `--max-credits <N>` ceiling and fail-fast quality gates.

### Success Criteria
- `python3 tests/spec-check.py` passes frontmatter, manifest schema, version parity, and MCP configuration parity checks across Antigravity, Claude Code, and Codex manifests.
- `bash tests/check-bundled.sh` verifies SHA-256 checksums in `tests/bundled.sha256` for bundled `skills/gflow-cli/` and `skills/video-production/` plus `THIRD_PARTY_NOTICES.md`.
- `python3 tests/agent-and-install-test.py` verifies `convert-agents.py` for Antigravity and Codex targets and `install-agy-ide.py` staging, installation, update, marker safety, `mcp_config.json` inclusion, and uninstallation.
- `python3 tests/compile-test.py` passes offline unit tests for project scaffolding, 8-slot prompt compilation, constraint linting, Lane A and Lane B script generation, `sha256` gate state tracking with re-bill diff counts, and `clip_qa.py --strip` plus HTML review board generation.
- A studio project progresses deterministically from `brief.md` through `script.md`, `treatment.md`, `bible.json`, `shots.json`, compiled prompts and runner scripts, gated `clips/*.mp4`, `final/<slug>.mp4`, and `review/index.html`.

## Constraints, Invariants, and Non-Goals

### Constraints
- **Active Flow model roster:** Target post-2026-12-05 Google Flow models: `omni-1.2` and `veo-lite` for video, and `nano2`, `nano2-lite`, and `nano-pro` for images. Override retired aliases `omni-flash`, `veo-fast`, and `veo-quality` in `film-studio` instructions and `compile_film.py`.
- **Host lane check:** Probe the resolved Flow project URL at Stage 0 before planning characters or manifests to classify `lane` as `"A"` on `labs.google` or `"B"` on `flow.google.com`.
- **Engine generation rules:** At most 1 face-bearing reference per generation; reference pool caps of 7 on `omni-1.2` and 3 on `veo-lite`, with `video chain` restricted to `veo-lite`; at most 2.5 spoken words per second; prompt length at most 1,400 characters; clip filenames matching `[a-z]{2}\d{2}.mp4` for `clip_qa.py`; single-profile browser concurrency lock; positive visual framing with zero film-stock names, zero `"cinematic"` tokens, zero age words near people, and zero intra-shot light-travel verbs.
- **Local prerequisites:** Python 3.11+, `uv`, `gflow` CLI and MCP server, Playwright Chromium, and `ffmpeg` 5.0+ with `libass` and `libfreetype`. On Linux hosts with Intel Quick Sync Video or VAAPI at `/dev/dri/renderD128`, local `ffmpeg` H.264 and HEVC encoding prefers `h264_qsv` or `hevc_qsv`, falls back to `h264_vaapi` or `hevc_vaapi`, and falls back to `libx264` when hardware encoding is unavailable.

### Preserved Invariants
- `skills/gflow-cli/` and `skills/video-production/` remain unmodified upstream MIT-licensed bundles from `ffroliva/gflow-cli` placed side by side under `skills/`, attributed in `LICENSE-gflow-cli` and `THIRD_PARTY_NOTICES.md`, and verified by `tests/bundled.sha256`.
- `skills/video-production/clip_qa.py` and `skills/video-production/tasks.json` remain intact.
- `skills/film-studio/SKILL.md` operates standalone on hosts without sub-agent dispatch by falling back to reading `agents/<role>.md` inline.
- Root `agents/*.md` files contain only `name`, `description`, and `model: inherit` in YAML frontmatter.
- Sub-agents read and write project files only and never execute `gflow` CLI or MCP commands.

### Non-Goals
- Code-rendered HTML, CSS, or Three.js motion graphics owned by `scene-flow` and HyperFrames.
- Graphical timeline editors, custom music synthesis, or non-Flow video generation engines.
- Direct modifications to Google Flow wire protocols outside `gflow`.

## Chosen Approach

**Selected:** Approach 1, Unified Studio Skill `skills/film-studio/` with modular `references/`, deterministic stdlib Python compiler scripts in `skills/film-studio/scripts/`, four file-only role sub-agents in `agents/`, nine Claude Code slash commands in `commands/`, and intact bundled `skills/gflow-cli/` and `skills/video-production/`.

- **Rejected Alternative 2, Hub-and-Department Modular Skills:** Adds `directorial-vision` and `cinematic-language` as separate top-level skills, increasing permanent context load from 3 to 5 always-loaded skill descriptions, splitting `bible.json` and `shots.json` schema ownership, and raising trigger collision risk with `video-production`.
- **Rejected Alternative 3, One Skill Per Pipeline Stage:** Splits the workflow into 7 stage skills totaling 9 always-loaded descriptions, causing severe trigger collisions with bundled skills and losing single-owner state progression on hosts without sub-agents.

## Architecture and Data Flow

### 1. Plugin Repository Structure

| Path | Purpose |
|---|---|
| `plugin.json` | Antigravity plugin manifest declaring `name: "film-studio"` |
| `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | Claude Code plugin and marketplace manifests for `film-studio` |
| `.codex-plugin/plugin.json` | Codex plugin manifest referencing `./skills/` and `./.mcp.json` |
| `mcp_config.json`, `.mcp.json` | Root MCP server configs running `gflow mcp run` without `--no-spend` |
| `package.json`, `AGENTS.md`, `README.md`, `LICENSE`, `LICENSE-gflow-cli`, `THIRD_PARTY_NOTICES.md` | Package metadata, repository engineering rules, filmmaker documentation, plugin license, and bundled MIT notices |
| `convert-agents.py` | Converts `agents/*.md` into Antigravity `agents/<name>.md` and Codex `film-studio-<name>.toml` |
| `install-agy-ide.py` | Stages, installs, updates, and uninstalls the Antigravity plugin bundle including `mcp_config.json` and converted `agents/` |
| `skills/film-studio/SKILL.md` | Entry-point studio orchestrator: preflight, host-lane probe, retired-model precedence, `sha256` gate enforcement, CLI/MCP routing, standalone agent fallback, and `--max-credits` autonomous runner |
| `skills/film-studio/references/directorial-vision.md` | Directorial Vision craft guide and `treatment.md` plus `bible.json` style/lighting contract |
| `skills/film-studio/references/world-and-cast.md` | Identity resolution ladder, voiced character entities, costume-state entities, anchor-chained location plates, and scale-anchored blank prop sheets |
| `skills/film-studio/references/cinematic-language.md` | Cinematic Language and Shot Selection guide: 180-degree axis, spatial blocking, named camera setups, lens and angle motivation, camera movement rules, `gflow` mode selection, and visual storyboard gate |
| `skills/film-studio/references/assembly-and-review.md` | Lane A `scene create` concat, local `ffmpeg` concat filter with GPU/CPU encoding, script-sourced subtitles, audio mix or `-an` strip, and HTML review board |
| `skills/film-studio/scripts/new_film.py` | Scaffolds `<film>/` directory, `brief.md`, and initial `production.json` |
| `skills/film-studio/scripts/gate_state.py` | Records and validates artifact `sha256` gate approvals, cumulative `credits_spent`, `credit_ceiling`, and pre-submit intent logs in `production.json` |
| `skills/film-studio/scripts/compile_film.py` | Lints `script.md`, `bible.json`, and `shots.json`, computes re-bill diffs, and compiles `build/prompts/<id>.txt`, `build/run.sh`, and Lane A `build/movie.toml` |
| `skills/film-studio/scripts/build_review.py` | Generates self-contained `review/index.html` displaying the assembled cut, shot table, prompts, transcripts, `clip_qa.py` metrics, and 1 fps temporal strips |
| `skills/gflow-cli/`, `skills/video-production/` | Checksummed bundled upstream skills |
| `agents/script-breakdown.md`, `agents/director.md`, `agents/cinematographer.md`, `agents/qa-reviewer.md` | Four file-only role sub-agents |
| `commands/new.md`, `script.md`, `direct.md`, `design.md`, `shots.md`, `shoot.md`, `qa.md`, `assemble.md`, `run.md` | Claude Code `/film-studio:<command>` entry points |
| `tests/` | Offline validation scripts and `bundled.sha256` |

### 2. MCP versus CLI Execution Boundary

| Operation | Route | Rationale |
|---|---|---|
| Capabilities, auth status, credits check, project listing, media status, instruction cards, media trash or restore | `gflow` MCP tools or read-only CLI | Fast structured JSON with zero file-sandbox conflicts |
| Ad-hoc user-requested single image or clip outside a studio project | `gflow` MCP tools or CLI | Preserved because `mcp_config.json` runs `gflow mcp run` without `--no-spend` |
| Studio `project create`, `character create`, `image t2i` and `i2i` plates, `video` generation, `movie run`, `scene create` | Foreground `gflow` CLI from main session | Writes directly into `<film>/plates/` and `<film>/clips/` without `GFLOW_CLI_OUTPUT_DIR` HTTP 400 rejections, supports per-call `--max-credits`, and prevents detached background credit loss |
| Quality gates and post-production | Foreground local CLI from main session | Runs `clip_qa.py`, `ffmpeg`, `ffprobe`, and optional `faster-whisper` locally |

### 3. Seven-Stage Film Pipeline and Per-Film Schema

Terminology: one **shot** equals one generated video clip with ID matching `[a-z]{2}\d{2}`; the **beat sheet** is `shots.json`.

```text
<film>/
  brief.md
  script.md
  treatment.md
  bible.json
  shots.json
  production.json
  plates/
  build/
    prompts/<id>.txt
    run.sh
    movie.toml          # emitted on Lane A only
  clips/<id>.mp4
  clips/<id>_1fps.png
  clips/motion.json
  clips/motion_face.json
  qa/verdicts.json
  final/<slug>.mp4
  review/index.html
```

| Stage | Producer | Artifact | Gate Requirement |
|---|---|---|---|
| 0. Intake and Host Probe | Main session + `new_film.py` | `brief.md`, `production.json` with `lane`, `project_id`, `mode`, `credit_ceiling` | Confirm signed-in Flow session; require explicit `--max-credits` when `mode` is `autonomous` |
| 1. Script Breakdown | `script-breakdown` | `script.md` with scene slugs, verbatim lines, speaker order, delivery modifiers, action beats, and asset list | Gate 1: `sha256(script.md)` recorded in `production.json` |
| 2. Directorial Vision | `director` | `treatment.md` and vision fields of `bible.json` | Gate 2: `sha256(treatment.md)` and vision block approved |
| 3. World, Cast, and Props | Main session via `gflow` CLI | Character entities or Rung 2 plates, anchor-chained `plates/*.png`, scale-anchored prop sheets, asset IDs in `bible.json` | Verified asset existence and non-colliding filenames |
| 4. Cinematic Shot Selection and Compile | `cinematographer` + `compile_film.py` | `shots.json`, optional `plates/storyboard_grid.png`, `build/prompts/<id>.txt`, `build/run.sh`, Lane A `build/movie.toml` | Gate 3: `compile_film.py` passes zero errors; `sha256(bible.json)` and `sha256(shots.json)` approved alongside re-bill count |
| 5. Canary and Batch Shoot | Main session via foreground `gflow` CLI | Canary `clips/<id>.mp4`, then remaining clips in foreground within `credit_ceiling` | Gate 4: Canary clip passes `clip_qa.py` and 1 fps temporal strip review before batch continues |
| 6. QA, Assembly, and Review | `clip_qa.py`, `qa-reviewer`, `ffmpeg` or `scene create`, `build_review.py` | `qa/`, `final/<slug>.mp4`, `review/index.html` | Stream lengths agree within `0.1 s`; all 7 temporal checks pass |

### 4. Directorial Vision Specification in `directorial-vision.md`

`director` translates narrative subtext into four concrete specifications stored in `treatment.md` and `bible.json`:
1. **Dramatic Thesis and Tension Curve:** Defines emotional polarity per scene, turning-point beat, stillness-before-climax beat, and target pacing rhythm.
2. **Optical and Color Grammar:** Specifies color palette tokens, contrast ratio, and optical depth phrases such as `"shallow depth of field, natural 50mm perspective"`. Prepends the calibrated frame lock `"full-frame <aspect> image filling the entire frame edge to edge, no bars, no border"` and forbids `"35mm"`, `"IMAX"`, `"film grain"`, and `"cinematic"`.
3. **Static Lighting-State Progression:** Expresses dramatic light evolution across scenes as discrete static states per shot in `bible.json` `locations[].lighting_states`. Forbids intra-shot travel verbs `"travels"`, `"sweeps"`, `"creeps"`, `"moves across"`, and `"rises"` on lighting cues.
4. **Acoustic and Dialogue Philosophy:** Enforces still-air staging on spoken beats for voicing verification, budgets pauses versus speech density, and selects `native_dialogue`, `voiceover_post`, or `silent_strip` using `-an` at assembly.

### 5. Cinematic Language, Shot Selection, and Prompt Compiler in `cinematic-language.md` and `compile_film.py`

`cinematographer` authors `shots.json` and `compile_film.py` compiles each shot into the 8-slot `video-production` prompt order:

| Slot | Source in `bible.json` / `shots.json` / `script.md` | Compiler Validation Rule |
|---|---|---|
| 1. `style` | Frame-lock prefix + `bible.style_tokens` + setup optical phrase | Rejects film-stock names and `"cinematic"` |
| 2. `setting` | Location description + shot's selected static `lighting_state` | Rejects light-travel verbs |
| 3. `geometry` | `locations[loc].geometry` copied byte for byte | Never truncated or omitted; requires screen-left anchor |
| 4. `cast` | Bound character entity name + verbatim `wardrobe_token`, plus secondary actors as gender-explicit role nouns | At most 1 face-bearing reference; rejects age words; verifies character name collides with zero media filenames |
| 5. `setup` | Named setup ID such as `A_WIDE`, `B_MED_<name>`, `C_CU_<name>`, `D_OTS_<name>`, or `E_INSERT_<prop>` expanded to shot scale, camera height, 180-degree axis side, and motivated camera move | Verifies setup preserves scene `axis_owner`; defaults to `locked_still` when unmotivated |
| 6. `action` | Single dramatic beat from `shots.json` with explicit object start/end state | Rejects `"disappears"` or `"vanishes"` prop verbs and text-bearing props lacking a glyph master |
| 7. `dialogue` | Verbatim lines from `script.md` formatted `NAME says, <delivery>: "<words>"` | Enforces `words / duration <= 2.5` and at most 2 speakers per shot; never rewrites `script.md` |
| 8. `avoid` | Artifact-only negative tokens: `border, letterbox bars, vignette, frame edges, text overlay, watermark` | Rejects action negations |

**Mode and Model Routing in `compile_film.py`:**
- `composited_i2v`: Used when a staged prop or exact start pose drives the beat; emits a pre-step `image i2i` combining character entity + location plate + prop sheet into `plates/<id>_start.png` for human/gate check, followed by `video i2v --initial-frame` with zero entity flags.
- `r2v`: Used when a recurring character moves or speaks in a space; binds `--reference-entity` for the primary speaker and `--ref` in strict order `environment -> props`.
- `extend`: Continues an unbroken camera move or performance past 8 seconds; trims segments to `0-7` seconds on Lane A seams.
- `chain`: Cuts to a new angle seeded by the previous shot's final frame; forces `veo-lite` and at most 3 references.
- `t2v`: Used only for unanchored establishing shots or Lane B fallbacks.
- Total prompt length exceeding 1,400 characters halts compilation with an instruction to split the shot rather than truncating any slot.

## Errors and Edge Cases

- **Lane B `flow.google.com` degradation:** When Stage 0 detects `flow.google.com`, `production.json` records `lane: "B"`. Because `character create` exits 7, `movie run` exits 36, `scene create` exits 36, and multi-segment `extend` exits 36 on Lane B, the studio switches cast creation to Rung 2 `nano2` character plates with `rung_blocker` recorded in `bible.json`, warns at Gate 2 about per-clip voice synthesis unless post-narration is used, skips `movie.toml` generation in favor of `build/run.sh`, caps `extend` to single segments, and uses local `ffmpeg` concat-filter assembly.
- **Exit 9 `TransportTimeoutError` and Exit 7 `RpcResponseUnavailableError`:** Every paid or mutating CLI command logs a `pending` record in `production.json` before execution. On exit 9 or exit 7, the runner queries `gflow data media <id> --check -o json` or `gflow generations list videos --json` to reconcile whether the job rendered or billed before deciding to download or retry.
- **Bot-detection and agent-composer refusals:** On a repeated reCAPTCHA refusal with `PUBLIC_ERROR_UNUSUAL_ACTIVITY` or Lane B agent-composer exit 25, execution halts immediately without retrying, preserves completed clips in `production.json`, and reports the required cooldown or prompt revision.
- **Wordless clip lip-sync false positives:** Before trusting a `DRIFT` lip-sync verdict on a non-dialogue shot, Stage 6 runs `clip_qa.py --selftest <clip.mp4>` and disregards the sync correlation if the injected 0.2 s shift is not recovered.
- **Bounded shot re-rolls:** Defective clips are deleted and re-shot changing one variable at a time, capped at 2 re-rolls per shot before pausing for human or directorial restaging.

## Migration

1. Plan `base` anchor `refs/plans/film-studio-plugin/base` is set on the empty initial commit `40c8169` on `main`.
2. Phase 1 moves `.agents/skills/gflow-cli/` to `skills/gflow-cli/`, `.agents/skills/video-production/` to `skills/video-production/`, `.agents/mcp_config.json` to `mcp_config.json`, and `.agents/.mcp.json` to `.mcp.json`, then deletes `.agents/` so local workspace discovery does not load duplicate MCP servers or skills.
3. Add `.gitignore` for Python bytecode, temporary test outputs, and local film build workspaces while keeping `docs/plans/` tracked per `refract.plans.tracking=tracked`.

## Testing

- `python3 tests/spec-check.py`: Checks `skills/*/SKILL.md` frontmatter rules, JSON validity and version alignment across `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, and `package.json`, and server parity between `mcp_config.json` and `.mcp.json`.
- `bash tests/check-bundled.sh`: Verifies SHA-256 hashes of all files in `skills/gflow-cli/` and `skills/video-production/` against `tests/bundled.sha256` and checks `LICENSE-gflow-cli` and `THIRD_PARTY_NOTICES.md`.
- `python3 tests/agent-and-install-test.py`: Tests `convert-agents.py` across `agy` and `codex` modes, invalid frontmatter rejection, and Codex marker protection, plus `install-agy-ide.py` across `--stage`, `--project`, update, marker refusal, `mcp_config.json` copy, and `--uninstall`.
- `python3 tests/compile-test.py`: Tests `new_film.py`, `gate_state.py`, `compile_film.py`, and `build_review.py` across valid and invalid fixtures, verifying 8-slot assembly, 1,400-char ceiling, 2.5 wps budget, banned-token rejection, 180-degree axis validation, post-2026-12-05 model routing, Lane A vs Lane B outputs, `sha256` gate reopening and re-bill diffs, and `clip_qa.py --strip` plus `review/index.html` generation using synthetic `ffmpeg` `lavfi` clips.

## Risks and Open Questions

### Risks
- **Google Flow private API drift:** Upstream UI or RPC changes in Google Flow can alter Lane B command support; keeping `gflow-cli` and `video-production` as clean checksummed bundles allows drop-in upstream updates.
- **Host tool call wall-clock limits:** Entity-bound Veo generations under queue load can exceed 5 minutes; `build/run.sh` and `SKILL.md` execute 1 to 2 foreground clips per tool invocation and reconcile exit 9 timeouts via `production.json`.
- **Idle MCP browser profile contention:** If an active `gflow` MCP tool opens a persistent Chromium context on the same profile simultaneously with a CLI call, Chromium rejects the second lock; `SKILL.md` instructs sequential execution on a single profile and never mixes concurrent MCP and CLI calls.

### Open Questions
- `n/a`
