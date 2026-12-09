# film-studio

Multi-harness AI film studio plugin for **Antigravity CLI & IDE**, **Claude Code**, **Codex**, and **Pi**, powered by the **nov.ai** MCP server (`https://nov.ai.vn/api/mcp`).

`film-studio` turns a premise or screenplay into a cohesive multi-shot film by pairing filmmaking craft (**Directorial Vision** and **Cinematic Language & Shot Selection**) with pinned model validation, deterministic 8-slot prompt compilation, a local VND spend ledger with idempotency keys, mechanical + 1 fps temporal quality gates, and local `ffmpeg` assembly.

## Pipeline Architecture

| Stage | Department | Artifacts Produced | Gate |
|---|---|---|---|
| **Stage 0** | Intake & Model Pinning | `<film>/models.json`, `<film>/brief.md`, `<film>/production.json` (`schema_version: 2`, VND ceiling) | Preflight |
| **Stage 1** | Script Breakdown (`script-breakdown`) | `<film>/script.md` (verbatim lines, delivery cues, action beats, asset inventory) | Gate 1: Script |
| **Stage 2** | Directorial Vision (`director`) | `<film>/treatment.md`, initial `<film>/bible.json` (tension arc, optical/color palette, discrete static `lighting_states`, voice strategy) | Gate 2: Vision |
| **Stage 3** | World, Cast & Props (main-session nov.ai) | Cast turnaround plates, anchor-chained location `plates/*.png`, scale-anchored blank prop sheets, `<film>/media.json` | Bundled with Gate 3 |
| **Stage 4** | Cinematic Language & Shot Compiler (`cinematographer` + `compile_film.py`) | `<film>/shots.json` (180-degree `axis_owner`, named setups, motivated moves, `t2v`/`r2v`/`i2v`/`composited_i2v`/`chain` routing), `build/prompts/<id>.txt`, `build/model_constraints.json`, `build/requests.json` | Gate 3: Shots & Re-bill Diff |
| **Stage 5** | Canary & Sequential Batch Shoot (main-session nov.ai) | Canary `<film>/clips/<id>.mp4` verified before batch; `--max-vnd` ledger, idempotency keys, 20-minute timeout reconciliation | Gate 4: Canary Clip |
| **Stage 6** | Temporal QA, Assembly & Review (`clip_check.py`, `qa-reviewer`, `ffmpeg`, `build_review.py`) | `clips/clip_check.json`, `clips/<id>_1fps.png`, `qa/verdicts.json`, `final/<slug>.mp4`, `review/index.html` | Final Parity (`<= 0.1 s`) |

## Requirements

1. **Python 3.11+** (all studio scripts use the Python standard library only).
2. **`ffmpeg` and `ffprobe`** on `PATH`. Burned-in captions need an `ffmpeg` build with `libass`.
3. **A nov.ai account and API key** with available VND balance.

## Authentication and MCP Configuration

Set `NOVAI_API_KEY` in your shell environment before starting your agent harness. Never commit API keys to git or paste them into chat:

```bash
export NOVAI_API_KEY="your-novai-api-key"
```

### Claude Code and Codex (`.mcp.json`)

Claude Code and Codex share `.mcp.json` (loaded by Codex through `.codex-plugin/plugin.json` `"mcpServers": "./.mcp.json"`):

```json
{
  "mcpServers": {
    "novai": {
      "type": "http",
      "url": "https://nov.ai.vn/api/mcp",
      "headers": { "Authorization": "Bearer ${NOVAI_API_KEY}" },
      "bearer_token_env_var": "NOVAI_API_KEY"
    }
  }
}
```

Claude Code expands `${NOVAI_API_KEY}` in `headers`; Codex reads `bearer_token_env_var` and ignores `headers`.

### Antigravity (`mcp_config.json`, version 1.4.0 or later)

Antigravity uses `mcp_config.json`:

```json
{
  "mcpServers": {
    "novai": {
      "serverUrl": "https://nov.ai.vn/api/mcp",
      "headers": { "Authorization": "Bearer ${NOVAI_API_KEY}" }
    }
  }
}
```

**Antigravity 1.4.0 or later is required** (per the Antigravity CLI CHANGELOG entry for 1.4.0; tested with 1.5.26). Earlier Antigravity versions do not expand `${NOVAI_API_KEY}` inside plugin MCP headers and send the literal placeholder.

### OAuth 2.1 Alternative

Where your harness supports MCP OAuth 2.1 against `https://nov.ai.vn/api/mcp`, you can authenticate via OAuth 2.1 instead of `NOVAI_API_KEY`. The repository configs use `NOVAI_API_KEY` for headless and cross-harness consistency.

## Billing and Spend Controls

nov.ai is a paid external service that bills your account in **VND** (Vietnamese Dong). Every paid plate, video, image, and voiceover request passes through `gate_state.py`, which tracks `spent_vnd`, pending quotes, refunds, idempotency keys, and `budget_ceiling_vnd` (`--max-vnd`). In `autonomous` mode, the agent quotes planned requests, displays the total VND estimate, `--max-vnd` ceiling, and `get_balance` result, and requires explicit human confirmation (`gate_state.py confirm-estimate`) before the first paid call or any reroll that would exceed the confirmed estimate.

## Compatibility

Projects created with version `0.1.0` (`schema_version` 1) are not supported. All scripts require `schema_version: 2` and refuse older `production.json` files; start a new film directory with `new_film.py`.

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
| `/film-studio:new <dir> "<title>"` | Check nov.ai balance, pin models into `models.json`, and scaffold `production.json` (`schema_version: 2`) |
| `/film-studio:script [dir]` | Break down brief into verbatim `script.md` and pause at Gate 1 |
| `/film-studio:direct [dir]` | Author Directorial Vision `treatment.md` and `bible.json` lighting/style/voice canon (Gate 2) |
| `/film-studio:design [dir]` | Generate cast turnaround plates, anchor-chained location plates, and scale-anchored prop sheets |
| `/film-studio:shots [dir]` | Design 180-degree camera setups and shot selection in `shots.json`, compile 8-slot prompts and `build/requests.json` (Gate 3) |
| `/film-studio:shoot [dir]` | Re-verify pinned models, shoot and QA the canary clip (Gate 4), then run sequential batch generation |
| `/film-studio:qa [dir]` | Run `clip_check.py` metrics + 7-class 1 fps temporal strip and visual lip-sync inspection |
| `/film-studio:assemble [dir]` | Assemble final MP4 (`ffmpeg` concat filter), run `clip_check.py --final`, and build `review/index.html` |
| `/film-studio:run <dir> --max-vnd <N>` | Opt-in autonomous end-to-end execution bounded by `--max-vnd`, human spend confirmation, and fail-fast QA gates |

On Antigravity, Codex, and Pi, ask in natural language (for example: *"Direct a 30-second chamber thriller in ./films/harbor using film-studio"*); `skills/film-studio/SKILL.md` runs the identical 7-stage gated workflow.

## Verification

```bash
python3 tests/spec-check.py
python3 tests/compile-test.py
python3 tests/clip-check-test.py
python3 tests/agent-and-install-test.py
```

## License

Plugin code and first-party skills are licensed under [Apache-2.0](LICENSE).
