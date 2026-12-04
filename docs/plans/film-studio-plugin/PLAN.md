# Film Studio Plugin Plan

**Design:** [DESIGN.md](DESIGN.md)
**Context key:** `film-studio-plugin`
**Base:** `refs/plans/film-studio-plugin/base` (`40c8169cf1a376554e02e072337d58a67ea24237`)
**Commit:** `feat(film-studio): add multi-harness AI film studio plugin for gflow`

## Outcome & Scope

Deliver `film-studio` version `0.1.0`, a multi-harness AI film studio plugin for Antigravity CLI and IDE, Claude Code, and Codex built on `gflow` MCP server and CLI for Google Flow. The plugin covers end-to-end filmmaking across Intake and Host Probe, Script Breakdown, Directorial Vision, World and Cast Design, Cinematic Language and Shot Selection, deterministic 8-slot prompt and runner compilation, foreground `gflow` generation under stage gates or explicit `--max-credits` autonomous budgets, `clip_qa.py` and 1 fps temporal strip verification, and final `scene create` or `ffmpeg` concat-filter assembly with an HTML review board.

Preserved invariants:
- `skills/gflow-cli/` and `skills/video-production/` are promoted byte-for-byte from `.agents/skills/` as MIT-attributed bundled upstream skills verified by `tests/bundled.sha256`, and `.agents/` is removed so workspace discovery loads no duplicate skills or MCP servers.
- Retired Flow model names `omni-flash`, `veo-fast`, and `veo-quality` are overridden in `film-studio` and `compile_film.py` with active post-2026-12-05 models `omni-1.2` and `veo-lite` without modifying bundled upstream files.
- `mcp_config.json` and `.mcp.json` run `gflow mcp run` without `--no-spend`, while studio builds execute project, character, plate, video, QA, and assembly steps via foreground CLI commands.
- Root `agents/*.md` files keep only `name`, `description`, and `model: inherit` frontmatter, never call `gflow`, and have standalone inline fallbacks in `skills/film-studio/SKILL.md`.

Out of scope:
- HyperFrames HTML, CSS, or Three.js motion graphics owned by `scene-flow`.
- Graphical timeline editors, custom music generation, non-Flow video engines, and direct Google Flow wire-protocol edits.

## Baseline Evidence

- `python3 --version`: `Python 3.14.4` at `40c8169cf1a376554e02e072337d58a67ea24237`
- `python3 -c 'import yaml; print("pyyaml ok")'`: `pyyaml ok` at `40c8169cf1a376554e02e072337d58a67ea24237`
- `ffmpeg -version | head -n 1`: `ffmpeg version 8.0.1-3ubuntu2` at `40c8169cf1a376554e02e072337d58a67ea24237`
- `python3 tests/spec-check.py`: fails at `base` because `tests/` does not exist yet; created and repaired in Phase 1
- `bash tests/check-bundled.sh`: fails at `base` because `tests/` does not exist yet; created and repaired in Phase 1
- `python3 tests/compile-test.py`: fails at `base` because `tests/` does not exist yet; created in Phase 2
- `python3 tests/agent-and-install-test.py`: fails at `base` because `tests/` does not exist yet; created in Phase 4

### Phase 1: Multi-Harness Plugin Scaffold and Checksummed Bundled Skills

**Phase Request:** Establish the tracked multi-harness plugin root for `film-studio` version `0.1.0`, promote `.agents/skills/gflow-cli/`, `.agents/skills/video-production/`, `.agents/mcp_config.json`, and `.agents/.mcp.json` to the repository root without altering upstream skill contents, remove `.agents/`, add Apache-2.0 plugin licensing plus MIT third-party notices for `ffroliva/gflow-cli`, scaffold a spec-valid `skills/film-studio/SKILL.md` entry point, and add `tests/spec-check.py` and `tests/check-bundled.sh` with `tests/bundled.sha256`.
**Goal:** Produce a spec-valid, checksum-verified multi-harness plugin scaffold at the repository root with zero duplicate `.agents/` workspace overrides.
**Depends on:** none
**Invariants & Boundaries:** Preserve every file inside `skills/gflow-cli/` and `skills/video-production/` byte-identical to its `.agents/skills/` source. Keep `mcp_config.json` and `.mcp.json` running `gflow mcp run` without `--no-spend`. Do not implement compiler scripts, reference guides, sub-agents, or slash commands in this phase.
**Files:**
- Create: `.gitignore`
- Create: `LICENSE`
- Create: `LICENSE-gflow-cli`
- Create: `THIRD_PARTY_NOTICES.md`
- Create: `package.json`
- Create: `plugin.json`
- Create: `.claude-plugin/plugin.json`
- Create: `.claude-plugin/marketplace.json`
- Create: `.codex-plugin/plugin.json`
- Create: `mcp_config.json`
- Create: `.mcp.json`
- Create: `skills/film-studio/SKILL.md`
- Create: `skills/gflow-cli/SKILL.md`
- Create: `skills/video-production/SKILL.md`
- Create: `skills/video-production/clip_qa.py`
- Create: `skills/video-production/composition.md`
- Create: `skills/video-production/consistency.md`
- Create: `skills/video-production/failure-modes.md`
- Create: `skills/video-production/tasks.json`
- Create: `skills/video-production/fixtures/README.md`
- Create: `tests/bundled.sha256`
- Create: `tests/check-bundled.sh`
- Create: `tests/spec-check.py`
**Tasks:**
1. Write `tests/spec-check.py` and `tests/check-bundled.sh` first so both fail cleanly before the root manifests and bundled skills are staged. `tests/spec-check.py` must validate `skills/*/SKILL.md` YAML frontmatter against the Agent Skills spec, verify JSON validity and version parity across `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, and `package.json`, and verify `mcp_config.json` and `.mcp.json` define identical `gflow` stdio server arguments `["mcp", "run"]`.
2. Move `.agents/skills/gflow-cli/` to `skills/gflow-cli/`, `.agents/skills/video-production/` to `skills/video-production/`, `.agents/mcp_config.json` to `mcp_config.json`, and `.agents/.mcp.json` to `.mcp.json`, then delete `.agents/` and generate `tests/bundled.sha256` covering every file under `skills/gflow-cli/` and `skills/video-production/`.
3. Create `.gitignore`, Apache-2.0 `LICENSE`, MIT `LICENSE-gflow-cli` for `Copyright (c) 2026 Flavio Oliva (ffroliva)`, `THIRD_PARTY_NOTICES.md` documenting the upstream provenance and link-scope adaptation, all five `0.1.0` plugin manifests with `name: "film-studio"` and Codex `"skills": "./skills/"` plus `"mcpServers": "./.mcp.json"`, and an initial spec-compliant `skills/film-studio/SKILL.md` distinguishing full-film treatments and gated studio runs from single-sequence `video-production` triggers.
**Acceptance Criteria:**
- `python3 tests/spec-check.py` exits 0 and reports `OK` for `skills/film-studio/SKILL.md`, `skills/gflow-cli/SKILL.md`, `skills/video-production/SKILL.md`, all five manifests, and both MCP configs.
- `bash tests/check-bundled.sh` exits 0 and confirms SHA-256 parity for all bundled files plus `LICENSE-gflow-cli` and `THIRD_PARTY_NOTICES.md`.
- `.agents/` no longer exists in `/home/ngosi/projects/scene-flow-film-studio`.
- `.gitignore` ignores `__pycache__/`, `*.pyc`, `.pytest_cache/`, `/tmp-*/`, and sample film workspaces while leaving `docs/plans/` unignored.
**Reviewer Checklist:**
- Verify bundled files in `skills/gflow-cli/` and `skills/video-production/` were moved intact with zero content mutations relative to `tests/bundled.sha256`.
- Verify `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `plugin.json`, and `package.json` carry matching version `0.1.0` and name `film-studio`.
- Verify `mcp_config.json` and `.mcp.json` omit `--no-spend`.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`
- `python3 -c 'from pathlib import Path; assert not Path(".agents").exists()'`

### Phase 2: Deterministic Studio Scripts, 8-Slot Prompt Compiler, and Review Board

**Phase Request:** Implement the four stdlib Python studio scripts under `skills/film-studio/scripts/`, namely `new_film.py`, `gate_state.py`, `compile_film.py`, and `build_review.py`, alongside comprehensive offline unit and integration tests in `tests/compile-test.py` covering project scaffolding, `sha256` gate state and `--max-credits` accounting, Directorial Vision and Cinematic Language compilation into 8-slot prompts and Lane A/B execution artifacts, all Flow constraint lints, and HTML review board generation with `clip_qa.py` outputs.
**Goal:** Enforce all Directorial Vision, Cinematic Language, Flow model, and credit-budget rules in deterministic Python code with offline tests.
**Depends on:** Phase 1
**Invariants & Boundaries:** Use Python 3.11+ standard library only in `skills/film-studio/scripts/*.py` with zero new third-party dependencies. Never truncate `geometry` or drop location plates when a prompt exceeds 1,400 characters; fail compilation with an actionable split-shot error. Keep `skills/gflow-cli/` and `skills/video-production/` untouched.
**Files:**
- Create: `skills/film-studio/scripts/new_film.py`
- Create: `skills/film-studio/scripts/gate_state.py`
- Create: `skills/film-studio/scripts/compile_film.py`
- Create: `skills/film-studio/scripts/build_review.py`
- Create: `tests/compile-test.py`
**Tasks:**
1. Write `tests/compile-test.py` first with failing test cases covering:
   - `new_film.py` scaffolding `<film>/` directories `plates/`, `build/prompts/`, `clips/`, `qa/`, `final/`, and `review/`, `brief.md`, and `production.json`, rejecting `mode="autonomous"` when `--max-credits` is missing or `<= 0`.
   - `gate_state.py` recording artifact `sha256` approvals per stage, reopening downstream gates when an upstream file changes, logging pre-submit intents, reconciling `credits_spent` against `credit_ceiling`, and blocking submits that would exceed `credit_ceiling`.
   - `compile_film.py` assembling the 8-slot prompt `style -> setting -> geometry -> cast -> setup -> action -> dialogue -> avoid` with the exact frame-lock prefix `"full-frame <aspect> image filling the entire frame edge to edge, no bars, no border"`, enforcing shot ID regex `[a-z]{2}\d{2}`, `<= 1,400` chars without truncation, `<= 2.5` spoken words per second, at most 2 speakers per shot, at most 1 face-bearing reference, strict `character -> environment -> props` reference order, 180-degree `axis_owner` consistency across setups, character-name collision checks against media filenames, banned-token rejection across `35mm`, `IMAX`, `film grain`, `cinematic`, age words, intra-shot light-travel verbs `travels`/`sweeps`/`creeps`/`moves across`/`rises`, prop disappearance verbs `disappears`/`vanishes`, and text-bearing props without `glyph_master`, post-2026-12-05 model routing across `omni-1.2` and `veo-lite` while rejecting retired aliases and rejecting Omni on `chain`, Lane A `build/run.sh` plus `build/movie.toml` with `0-7`s extend seam trims versus Lane B `build/run.sh` only with single-segment extend and Rung 2 plate `rung_blocker`, `composited_i2v` two-step generation via `image i2i` start frame then entity-free `video i2v --initial-frame`, and exact re-bill shot count diffs across re-compiles.
   - `build_review.py` consuming `clips/<id>.mp4`, `clips/<id>_1fps.png`, `clips/motion.json`, `clips/motion_face.json` produced by `skills/video-production/clip_qa.py` on temporary `ffmpeg` `lavfi` test clips plus `qa/verdicts.json`, `shots.json`, `script.md`, and `final/<slug>.mp4` to render valid HTML in `review/index.html` with escaped user strings.
2. Implement `skills/film-studio/scripts/new_film.py` and `skills/film-studio/scripts/gate_state.py` with clean CLI subcommands and JSON output modes.
3. Implement `skills/film-studio/scripts/compile_film.py` and `skills/film-studio/scripts/build_review.py` until every test in `tests/compile-test.py` passes.
**Acceptance Criteria:**
- `python3 tests/compile-test.py` exits 0 with all unit and synthetic `ffmpeg` + `clip_qa.py` integration tests passing in under 15 seconds and zero network calls.
- `compile_film.py` exits non-zero with explicit shot ID and rule diagnostics on every violated Directorial Vision, Cinematic Language, or Flow engine invariant.
- `build_review.py` HTML-escapes prompt, script, and transcript text and links relative assets inside `<film>/` cleanly.
**Reviewer Checklist:**
- Verify shell quoting in generated `build/run.sh` uses `shlex.quote` to safely quote prompts, paths, and IDs without command injection on quotes or `$` characters.
- Verify `build/movie.toml` serialization properly escapes TOML strings and omits `variants` on `identity = "entity"` characters.
- Verify `gate_state.py` blocks autonomous credit spend when `credits_spent + quote > credit_ceiling`.
**Verification Checks:**
- `python3 tests/compile-test.py`
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`

### Phase 3: Studio Orchestrator Skill and Reference Craft Guides

**Phase Request:** Complete `skills/film-studio/SKILL.md` and author the four domain reference guides under `skills/film-studio/references/`, namely `directorial-vision.md`, `world-and-cast.md`, `cinematic-language.md`, and `assembly-and-review.md`, encoding the complete 7-stage studio workflow, Directorial Vision and Cinematic Language craft rules, MCP-versus-CLI routing, Lane B fallbacks, timeout reconciliation, GPU/CPU `ffmpeg` encoding rules, standalone inline execution when sub-agents are unavailable, and `--max-credits` autonomous execution, then extend `tests/spec-check.py` to verify all internal links and script CLI flags referenced in skill docs.
**Goal:** Deliver complete, non-duplicative agent instructions for Directorial Vision, Cinematic Language & Shot Selection, World & Cast Design, and Studio Execution wired to the Phase 2 scripts and bundled `gflow` skills.
**Depends on:** Phase 2
**Invariants & Boundaries:** Follow `writing-for-agents` progressive disclosure: keep `skills/film-studio/SKILL.md` concise as the ordered stage router and disclose craft depth in `references/*.md` without restating per-command `gflow-cli` syntax or bundled `video-production` prose unnecessarily. Enforce controlled prose without emojis, em-dashes, or unverified flags. Keep bundled skills untouched.
**Files:**
- Modify: `skills/film-studio/SKILL.md`
- Modify: `tests/spec-check.py`
- Create: `skills/film-studio/references/directorial-vision.md`
- Create: `skills/film-studio/references/world-and-cast.md`
- Create: `skills/film-studio/references/cinematic-language.md`
- Create: `skills/film-studio/references/assembly-and-review.md`
**Tasks:**
1. Extend `tests/spec-check.py` first so it verifies every relative Markdown link inside `skills/film-studio/SKILL.md` and `skills/film-studio/references/*.md` resolves on disk, verifies every referenced script under `skills/film-studio/scripts/` exists, and checks that `skills/film-studio/SKILL.md` documents all 7 stages, the retired-model precedence table for `omni-1.2` and `veo-lite`, and the standalone sub-agent fallback.
2. Author `skills/film-studio/references/directorial-vision.md` covering dramatic thesis, scene tension arc, optical and color palette tokens without stock or format traps, discrete per-shot static lighting states versus banned light-journey verbs, pacing-to-duration mapping, still-air dialogue and room-tone audio philosophy, and `treatment.md` plus `bible.json` schema. Author `skills/film-studio/references/world-and-cast.md` covering identity resolution ladder Rungs 1 to 4 with mandatory `rung_blocker`, voiced Flow character creation with voice sample auditioning and gender-explicit byte-identical face prompts across costume-state entities, non-colliding media filenames, `t2i -> i2i` anchor-chained location plates with verbatim geometry paragraphs, scale-anchored blank prop sheets, and Lane B Rung 2 fallback.
3. Author `skills/film-studio/references/cinematic-language.md` covering 180-degree `axis_owner` and overhead blocking, closed shot vocabulary `WS`/`MS`/`MCU`/`CU`/`ECU`/`OTS`/`INSERT`, named camera setups `A_WIDE`/`B_MED_<name>`/`C_CU_<name>`/`D_OTS_<name>`/`E_INSERT_<prop>`, camera height and focal-length feel motivation, camera movement restraint and motivation, deterministic `gflow` mode selection across `r2v`, `composited_i2v`, `i2v`, `extend`, `chain`, and `t2v`, reference ordering and budget caps, 2.5 wps dialogue splitting without script edits, optional $0 visual storyboard grid gate, and `shots.json` schema. Author `skills/film-studio/references/assembly-and-review.md` covering Lane A `scene create` with `0-7`s extend trims, local `ffmpeg` concat filter at `-fps_mode cfr` with Intel `h264_qsv`/`hevc_qsv` -> `h264_vaapi`/`hevc_vaapi` -> `libx264` fallback, script-sourced subtitles and multi-line `drawtext`, `-an` audio stripping or ducked voiceover/music mix, `clip_qa.py --selftest` on wordless clips, 1 fps temporal strip protocol, and `build_review.py`.
4. Complete `skills/film-studio/SKILL.md` tying all 7 stages, 4 human gates, `--max-credits` autonomous loop, MCP-vs-CLI routing table, exit 9 / exit 7 pre-submit intent reconciliation, 2-attempt re-roll cap, and standalone `agents/<role>.md` fallback together.
**Acceptance Criteria:**
- `python3 tests/spec-check.py` exits 0 with all Markdown link, reference, and stage-contract assertions passing.
- Every schema field referenced in `directorial-vision.md`, `world-and-cast.md`, `cinematic-language.md`, and `assembly-and-review.md` matches the exact JSON keys validated by `compile_film.py`, `gate_state.py`, and `build_review.py`.
**Reviewer Checklist:**
- Verify zero schema drift between `references/*.md` examples and `skills/film-studio/scripts/*.py` parsers.
- Verify `directorial-vision.md` and `cinematic-language.md` encode concrete, checkable filmmaking decisions rather than generic prose.
- Verify `assembly-and-review.md` uses the `ffmpeg` concat filter rather than the concat demuxer and verifies stream lengths within `0.1 s`.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `bash tests/check-bundled.sh`

### Phase 4: Role Sub-Agents, Multi-Harness Converters, Slash Commands, and Documentation

**Phase Request:** Add the four file-only role sub-agents in `agents/`, nine Claude Code `/film-studio:<cmd>` slash commands in `commands/`, `convert-agents.py` for Antigravity and Codex agent generation, `install-agy-ide.py` for safe marker-guarded Antigravity staging and installation including `mcp_config.json`, contributor `AGENTS.md`, filmmaker `README.md`, and `tests/agent-and-install-test.py`.
**Goal:** Complete multi-harness agent dispatch, slash commands, Antigravity/Codex installers, and documentation verified end-to-end by automated tests.
**Depends on:** Phase 3
**Invariants & Boundaries:** Root `agents/*.md` frontmatter must contain only `name`, `description`, and `model: inherit`. Sub-agents must never execute `gflow` commands. `install-agy-ide.py` must refuse to overwrite or delete any directory lacking `.film-studio-agy-ide.json` with `"owner": "film-studio"`, and must copy `plugin.json` last so partial staging never registers an incomplete plugin. Keep bundled skills untouched.
**Files:**
- Modify: `tests/spec-check.py`
- Create: `agents/script-breakdown.md`
- Create: `agents/director.md`
- Create: `agents/cinematographer.md`
- Create: `agents/qa-reviewer.md`
- Create: `commands/new.md`
- Create: `commands/script.md`
- Create: `commands/direct.md`
- Create: `commands/design.md`
- Create: `commands/shots.md`
- Create: `commands/shoot.md`
- Create: `commands/qa.md`
- Create: `commands/assemble.md`
- Create: `commands/run.md`
- Create: `convert-agents.py`
- Create: `install-agy-ide.py`
- Create: `AGENTS.md`
- Create: `README.md`
- Create: `tests/agent-and-install-test.py`
**Tasks:**
1. Write `tests/agent-and-install-test.py` and extend `tests/spec-check.py` first so tests verify: all 4 `agents/*.md` files pass frontmatter validation and forbid `gflow` invocation, all 9 `commands/*.md` files exist and point to valid `film-studio` stages, `convert-agents.py` writes valid Antigravity `.md` files and Codex `film-studio-<name>.toml` files with stale-file cleanup and unmarked-file protection, and `install-agy-ide.py` handles `--stage`, `--project`, fresh install, update, symlink/unmarked target refusal, `mcp_config.json` and converted `agents/` inclusion, and `--uninstall`.
2. Author `agents/script-breakdown.md`, `agents/director.md`, `agents/cinematographer.md`, and `agents/qa-reviewer.md`, plus all nine `commands/*.md` files: `new`, `script`, `direct`, `design`, `shots`, `shoot`, `qa`, `assemble`, and `run`.
3. Implement `convert-agents.py` and `install-agy-ide.py` adapted cleanly for `film-studio` with `mcp_config.json` included in `ALLOWLIST`.
4. Author `AGENTS.md` documenting repository invariants, bundled-skill rules, version sync, and CI test commands, and `README.md` documenting installation across Antigravity CLI/IDE, Claude Code, and Codex, `gflow` prerequisites, the 7-stage studio workflow, gated vs `--max-credits` autonomous runs, and command reference.
**Acceptance Criteria:**
- `python3 tests/agent-and-install-test.py` exits 0 covering `convert-agents.py` and `install-agy-ide.py` edge cases.
- `python3 tests/spec-check.py`, `python3 tests/compile-test.py`, and `bash tests/check-bundled.sh` all exit 0.
- Staging the plugin with `python3 install-agy-ide.py --stage <tmpdir>` produces a self-contained Antigravity plugin directory with `plugin.json`, `mcp_config.json`, `skills/`, converted `agents/`, `README.md`, `LICENSE`, `LICENSE-gflow-cli`, and `THIRD_PARTY_NOTICES.md`.
**Reviewer Checklist:**
- Verify none of `agents/*.md` contain `'''` sequences that break Codex TOML generation or instruct running `gflow`.
- Verify `commands/run.md` requires an explicit `--max-credits` argument and never supplies a silent default.
- Verify `install-agy-ide.py` writes `plugin.json` last and refuses symlinks or directories missing `.film-studio-agy-ide.json`.
**Verification Checks:**
- `python3 tests/agent-and-install-test.py`
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `bash tests/check-bundled.sh`
