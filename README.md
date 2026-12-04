# film-studio

Multi-harness AI film studio plugin for **Antigravity CLI & IDE**, **Claude Code**, and **Codex**, built on [`gflow`](https://github.com/ffroliva/gflow-cli) (MCP server and CLI for Google Flow: **Veo 3.1 `veo-lite`**, **Omni `omni-1.2`**, and **Nano Banana `nano2` / `nano-pro`**).

`film-studio` turns a premise or screenplay into a cohesive multi-shot film by pairing upstream filmmaking craft (**Directorial Vision** and **Cinematic Language & Shot Selection**) with deterministic prompt compilation, continuity plates, quantitative + 1 fps temporal quality gates, and final assembly.

## Pipeline Architecture

| Stage | Department | Artifacts Produced | Gate |
|---|---|---|---|
| **Stage 0** | Intake & Host Probe | `<film>/brief.md`, `<film>/production.json` (`lane` `A` vs `B`, `project_id`) | Preflight |
| **Stage 1** | Script Breakdown (`script-breakdown`) | `<film>/script.md` (verbatim lines, delivery cues, action beats, asset list) | Gate 1: Script |
| **Stage 2** | Directorial Vision (`director`) | `<film>/treatment.md`, initial `<film>/bible.json` (tension arc, optical/color palette, discrete static `lighting_states`, acoustic mode) | Gate 2: Vision |
| **Stage 3** | World, Cast & Props (foreground `gflow` CLI) | Voiced Flow Character entities (or Lane B Rung 2 turnaround plates), anchor-chained `plates/*.png`, scale-anchored blank prop sheets | Bundled with Gate 3 |
| **Stage 4** | Cinematic Language & Shot Compiler (`cinematographer` + `compile_film.py`) | `<film>/shots.json` (180-degree `axis_owner`, named camera setups, motivated camera moves, `r2v` / `composited_i2v` / `extend` / `chain` routing), `build/prompts/<id>.txt`, `build/run.sh`, Lane A `build/movie.toml` | Gate 3: Shots & Re-bill Diff |
| **Stage 5** | Canary & Batch Shoot (foreground `gflow` CLI) | Canary `<film>/clips/<id>.mp4` verified before batch; cumulative `--max-credits` ledger and exit `7`/`9` timeout reconciliation | Gate 4: Canary Clip |
| **Stage 6** | Temporal QA, Assembly & Review (`clip_qa.py`, `qa-reviewer`, `ffmpeg` / `scene create`, `build_review.py`) | `clips/<id>_1fps.png`, `qa/verdicts.json`, `final/<slug>.mp4`, `review/index.html` | Stream Parity (`<= 0.1 s`) |

## Prerequisites

1. **Python 3.11+** and **`uv`** (`uv tool install gflow-cli`).
2. **Playwright Chromium** for Google Flow (`uvx --from gflow-cli playwright install chromium`) and an authenticated Flow profile (`gflow auth login && gflow auth status`).
3. **`ffmpeg` and `ffprobe` 5.0+** on `PATH` with `libass` and `libfreetype` for constant-frame-rate concat assembly and burned-in captions.

## Installation

### Antigravity IDE & CLI (`agy`)
```bash
# Install directly into ~/.gemini/config/plugins/film-studio
python3 install-agy-ide.py

# Or stage for `agy plugin install`
python3 install-agy-ide.py --stage /tmp/film-studio-staged
agy plugin install /tmp/film-studio-staged
```

### Claude Code
```bash
claude plugin marketplace add /path/to/scene-flow-film-studio
claude plugin install film-studio@film-studio
```

### Codex
Load the repository as a Codex plugin (`.codex-plugin/plugin.json`), and optionally generate custom role agents:
```bash
python3 convert-agents.py codex ~/.codex/agents
```

## Slash Commands (Claude Code) and Natural Prompts

| Command | Action |
|---|---|
| `/film-studio:new <dir> "<title>"` | Scaffold project, verify Flow auth, probe Lane A (`labs.google`) vs Lane B (`flow.google.com`) |
| `/film-studio:script [dir]` | Break down brief into verbatim `script.md` and pause at Gate 1 |
| `/film-studio:direct [dir]` | Author Directorial Vision `treatment.md` and `bible.json` lighting/style canon (Gate 2) |
| `/film-studio:design [dir]` | Mint voiced character entities, chain location plates, and generate prop sheets |
| `/film-studio:shots [dir]` | Design 180-degree camera setups and shot selection in `shots.json`, compile 8-slot prompts (Gate 3) |
| `/film-studio:shoot [dir]` | Shoot canary clip, run QA gate (Gate 4), then shoot remaining clips in foreground |
| `/film-studio:qa [dir]` | Run `clip_qa.py` metrics + 7-class 1 fps temporal strip inspection |
| `/film-studio:assemble [dir]` | Assemble final MP4 (`scene create` or `ffmpeg` concat filter) and `review/index.html` |
| `/film-studio:run <dir> --max-credits <N>` | Opt-in autonomous end-to-end execution bounded by mandatory `--max-credits` and fail-fast QA gates |

On Antigravity and Codex, ask in natural language (for example: *"Direct a 30-second chamber thriller in ./films/harbor using film-studio"*); `skills/film-studio/SKILL.md` runs the identical 7-stage gated workflow.

## Verification

```bash
python3 tests/spec-check.py
bash tests/check-bundled.sh
python3 tests/compile-test.py
python3 tests/agent-and-install-test.py
```

## License

Plugin code and first-party skills are licensed under [Apache-2.0](LICENSE). Bundled `gflow-cli` and `video-production` skills are MIT-licensed by Flavio Oliva; see [LICENSE-gflow-cli](LICENSE-gflow-cli) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
