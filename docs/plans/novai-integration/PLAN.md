# nov.ai Integration Plan

**Design:** [DESIGN.md](DESIGN.md)
**Context key:** `novai-integration`
**Base:** `refs/plans/novai-integration/base` (`5794681c58ffca6e0c2a8b9b9588dd75d74aca2d`)
**Commit:** `feat(film-studio)!: replace gflow backend with nov.ai MCP pipeline`

## Outcome & Scope

Replace the Google Flow `gflow` backend with the nov.ai MCP server at `https://nov.ai.vn/api/mcp`, as [DESIGN.md](DESIGN.md) specifies. Remove all bundled gflow-cli upstream content.

Preserved invariants for every phase:

- `skills/film-studio/scripts/*.py` use the Python 3.11+ standard library only.
- The 5 manifests keep one identical version.
- Root `agents/*.md` frontmatter holds only `name`, `description`, and `model: inherit`, and contains no `'''`.
- No `.agents/` directory at the repository root.
- No file contains a nov.ai API key. No test calls nov.ai.
- Every phase leaves all of its Verification Checks passing.

Out of scope: nov.ai workflows, automatic lip-sync measurement, conversion of `schema_version` 1 projects, the `extend` mode, and `docs/plans/film-studio-plugin/`.

## Baseline Evidence

Recorded at plan base `5794681c58ffca6e0c2a8b9b9588dd75d74aca2d` on 2026-12-08:

- `python3 tests/spec-check.py`: exit 0, 66 `OK` lines, 0 `BAD` lines.
- `bash tests/check-bundled.sh`: exit 0, `OK  bundled skills and third-party notices verified`.
- `python3 tests/compile-test.py`: exit 0, 5 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, 2 tests, OK.
- `ffmpeg` 8.0.1 and `ffprobe` exist at `/bin/`.

### Phase 1: Harness config syntax and real nov.ai schema sample

**Phase Request:** Find the MCP header syntax that each harness accepts for an API key from `NOVAI_API_KEY`. Capture real, read-only nov.ai replies as test fixtures. This phase needs the user's shell environment, so the Coordinator runs it with Executor `inline` and the user present. Use cases:
1. Claude Code `.mcp.json` with `${NOVAI_API_KEY}` in an HTTP header.
2. The Codex plugin MCP config, which may need `bearer_token_env_var`.
3. Antigravity `mcp_config.json` for a remote HTTP server.
4. `get_balance`, `list_models`, and `get_model` for one video model and one image model, through JSON-RPC to `https://nov.ai.vn/api/mcp` with the key read from the environment.
**Goal:** A recorded config syntax per harness and sanitized fixtures of the real `get_model` reply shape.
**Depends on:** none
**Invariants & Boundaries:** Make no paid call. Never print, log, or write the key. Remove account balance values, account IDs, and user names from fixtures. Change no product file.
**Files:**
- Create: `docs/plans/novai-integration/spike.md`
- Create: `tests/fixtures/novai/get_model_video.json`
- Create: `tests/fixtures/novai/get_model_image.json`
- Create: `tests/fixtures/novai/list_models.json`
**Tasks:**
1. Read harness docs through `ctx7` and test each config with a dummy key. Record the accepted syntax and its source in `spike.md`.
2. With the user's key in the environment, run the read-only calls and save sanitized replies as fixtures.
3. In `spike.md`, map the real `get_model` fields to the `constraints` keys `durations`, `aspect_ratios`, `max_reference_images`, `param_names`, and `combinations`. Record the exact tool input names for `estimate_price`, `create_generation`, `wait_generation`, `upload_media`, and `stitch_videos` from `tools/list`.
**Acceptance Criteria:**
- `spike.md` names one config format per harness, each with a cited source or a test result.
- The 3 fixture files are valid JSON and contain no `cmsnt_` string.
- `spike.md` lists the input schema of the 5 tools above.
**Reviewer Checklist:**
- No secret, balance, or account identifier in any created file.
- Every config claim has evidence. A claim without evidence is marked unverified.
**Verification Checks:**
- `python3 -c 'import json,glob; [json.load(open(p)) for p in glob.glob("tests/fixtures/novai/*.json")]'`
- `! grep -rqE 'cmsnt_[A-Za-z0-9]{8,}' tests/fixtures/novai docs/plans/novai-integration`
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`
- `python3 tests/compile-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 2: Compiler validates against models.json and emits requests.json

**Phase Request:** Rewrite `compile_film.py` per DESIGN.md "`models.json` contract" and "Stages". Use cases:
1. Normalize each `models.json` entry into `constraints` from `raw` with the Phase 1 mapping. Report `COMPILE ERROR` when a needed constraint is missing.
2. Validate each shot: mode in `t2v`, `i2v`, `r2v`, `composited_i2v`, `chain`. Check duration, aspect ratio, reference count, and parameter names against the constraints of the shot model.
3. Emit `<film>/requests.json`: one entry per plate and per shot with `id`, `kind`, `model`, `server_id`, `strict: true`, `params`, `reference_files` as local paths with `sha256`, and `hash`. A `chain` entry names its source clip for last-frame extraction.
4. Insert the identical voice descriptor from `bible.json` into every shot of a character. Keep the rebill diff, now based on the request hash.
**Goal:** The compiler has no hardcoded model names and no `gflow` output.
**Depends on:** Phase 1
**Invariants & Boundaries:** Keep the existing cinematography lint rules: axis, light journey, words per second, shot id, and format. Do not change `new_film.py`, `gate_state.py`, or `build_review.py`. The compiler ignores `lane` and `project_id` if present.
**Files:**
- Modify: `skills/film-studio/scripts/compile_film.py`
- Modify: `tests/compile-test.py`
**Tasks:**
1. Write failing tests in `tests/compile-test.py` for constraint normalization from `tests/fixtures/novai/get_model_video.json`, fail-closed cases, mode validation, `chain`, and `requests.json` shape. Replace `bad_chain_omni` and `bad_retired_model` with model-constraint cases.
2. Implement normalization and validation. Remove `RETIRED_MODELS`, `ACTIVE_VIDEO_MODELS`, `MODEL_REF_CAPS`, `VEOLITE_DURATIONS`, the shell script emitter, and the TOML emitter.
3. Implement `requests.json`, the request hash from local file SHA-256 values, and the voice descriptor.
**Acceptance Criteria:**
- `grep -n -i 'gflow\|omni-1.2\|veo-lite\|toml' skills/film-studio/scripts/compile_film.py` prints nothing.
- A `models.json` without a derivable duration constraint makes `compile_film.py` exit non-zero with `COMPILE ERROR`.
- Changing only a reference URL in `media.json` does not change any request hash.
**Reviewer Checklist:**
- The compiler does not guess a constraint.
- The hash covers model, server, params, prompt, and reference file SHA-256 values.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`
- `python3 tests/compile-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 3: Schema 2 scaffold, VND ledger, and media index

**Phase Request:** Implement DESIGN.md "Paid request flow", "Spend approval", and "Migration" for the scripts. Use cases:
1. `new_film.py` writes `schema_version: 2`, a random `film_uid`, `budget_ceiling_vnd`, `spent_vnd: 0`, and `confirmed_estimate_vnd: null`. It accepts `--max-vnd`. It removes `--lane`, `--project-id`, and `--max-credits`. `autonomous` mode needs `--max-vnd`.
2. `gate_state.py`: `log-submit --quoted-vnd` checks spent plus pending quotes plus the new quote against the ceiling and the confirmed estimate. It writes the idempotency key `<film_uid>-<id>-<hash12>-a<attempt>`. New `record-create --cost-vnd` records the charge. `record-result` accepts `--refunded` and subtracts the cost. Server failures do not count toward `MAX_REROLLS = 2`. New `confirm-estimate --total-vnd` records the human-confirmed estimate. `models.json` joins the `shots` and `canary` gate files. Every subcommand refuses a project without `schema_version: 2`.
3. New `media_index.py` with `add`, `get`, and `invalidate` on `<film>/media.json`, keyed by local file SHA-256.
4. `build_review.py` shows `spent_vnd` and `budget_ceiling_vnd`.
**Goal:** Every paid request has a correct VND ledger entry and an idempotency key.
**Depends on:** Phase 2
**Invariants & Boundaries:** Keep the sha256 gate hashing behavior. No `credit_*` alias.
**Files:**
- Modify: `skills/film-studio/scripts/new_film.py`
- Modify: `skills/film-studio/scripts/gate_state.py`
- Modify: `skills/film-studio/scripts/build_review.py`
- Create: `skills/film-studio/scripts/media_index.py`
- Modify: `tests/compile-test.py`
**Tasks:**
1. Write failing tests for scaffold v2, pending-quote ceiling, `record-create`, refunds, reroll counting, key format, `confirm-estimate`, and `schema_version` refusal.
2. Implement `new_film.py` and `gate_state.py`.
3. Implement `media_index.py` with tests, and update `build_review.py`.
**Acceptance Criteria:**
- A `log-submit` whose quote plus pending quotes exceeds the ceiling exits non-zero and writes no key.
- Two `log-submit` calls for one request id produce keys that end in `-a0` and `-a1`.
- A `production.json` without `schema_version: 2` makes each subcommand exit non-zero with a message that names `schema_version`.
**Reviewer Checklist:**
- Ledger writes are atomic: write a temporary file, then replace.
- `film_uid` comes from `secrets` or `uuid`, not from the title.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`
- `python3 tests/compile-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 4: clip_check.py replaces clip_qa.py

**Phase Request:** Implement DESIGN.md "`clip_check.py` contract". Use cases: a clips directory, one final cut file, and strip-only output. Update `build_review.py` to read the new keys. Remove all `clip_qa.py` use from tests.
**Goal:** Local QA without any upstream file.
**Depends on:** Phase 3
**Invariants & Boundaries:** Call `ffprobe` and `ffmpeg` with argument lists, never a shell. Do not delete `skills/video-production/` in this phase.
**Files:**
- Create: `skills/film-studio/scripts/clip_check.py`
- Create: `tests/clip-check-test.py`
- Modify: `skills/film-studio/scripts/build_review.py`
- Modify: `tests/compile-test.py`
**Tasks:**
1. Write `tests/clip-check-test.py`. It builds synthetic clips with `ffmpeg` lavfi sources: a normal clip, a black clip, a frozen clip, and a clip with a 0.5 s audio and video length mismatch. It skips with a printed reason when `ffmpeg` is missing.
2. Implement `clip_check.py` with the 11 per-clip keys and the `0.1 s` final-cut parity gate.
3. Update `build_review.py` and replace `test_lane_b_degradation_and_review_board_with_clip_qa` with a test that uses `clip_check.py`.
**Acceptance Criteria:**
- The black clip and the frozen clip report `pass: false` with non-empty `black_segments` or `freeze_segments`.
- The mismatched clip as a final cut reports `pass: false`.
- `grep -rn 'clip_qa\|motion_face\|sync_lag' skills/film-studio tests` prints nothing.
**Reviewer Checklist:**
- No `shell=True`. Timeouts on subprocess calls.
**Verification Checks:**
- `python3 tests/clip-check-test.py`
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`
- `python3 tests/compile-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 5: Skill, references, agents, commands, and README for nov.ai

**Phase Request:** Rewrite the documentation for the nov.ai pipeline per DESIGN.md. `SKILL.md` describes Stages 0 to 6, the paid request flow, spend approval, the error table, and the rule that no nov.ai tool runs inside a sub-agent or concurrently. References carry first-party text only. Commands use `--max-vnd`.
**Goal:** No documentation outside `docs/plans/` mentions `gflow`, Lane A/B, entities, or `extend`.
**Depends on:** Phase 4
**Invariants & Boundaries:** Do not copy text from `skills/gflow-cli/` or `skills/video-production/`. Agent frontmatter invariant. Do not delete upstream folders in this phase.
**Files:**
- Modify: `skills/film-studio/SKILL.md`
- Modify: `skills/film-studio/references/directorial-vision.md`
- Modify: `skills/film-studio/references/world-and-cast.md`
- Modify: `skills/film-studio/references/cinematic-language.md`
- Modify: `skills/film-studio/references/assembly-and-review.md`
- Modify: `agents/script-breakdown.md`, `agents/director.md`, `agents/cinematographer.md`, `agents/qa-reviewer.md`
- Modify: `commands/assemble.md`, `commands/design.md`, `commands/direct.md`, `commands/new.md`, `commands/qa.md`, `commands/run.md`, `commands/script.md`, `commands/shoot.md`, `commands/shots.md`
- Modify: `README.md`
- Modify: `tests/spec-check.py`
**Tasks:**
1. Update `tests/spec-check.py`: drop the `omni-1.2` and `--max-credits` checks, require `--max-vnd` in `commands/run.md`, add `media_index.py` and `clip_check.py` to `EXPECTED_SCRIPTS`.
2. Rewrite `SKILL.md` and the 4 references.
3. Rewrite the agents, commands, and `README.md`.
**Acceptance Criteria:**
- `grep -rn -i 'gflow\|lane [ab]\|omni-1.2\|veo-lite' skills/film-studio agents commands README.md` prints nothing.
- `SKILL.md` links resolve.
**Reviewer Checklist:**
- The documented tool names and arguments match the Phase 1 `spike.md` schemas.
- The spend approval rule matches DESIGN.md exactly.
**Verification Checks:**
- `python3 tests/clip-check-test.py`
- `python3 tests/spec-check.py`
- `bash tests/check-bundled.sh`
- `python3 tests/compile-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 6: Remove upstream content and switch MCP config to nov.ai

**Phase Request:** Delete the upstream content and switch the MCP configs, manifests, installer, notices, and `AGENTS.md` per DESIGN.md "Migration". Use the per-harness syntax from `spike.md`.
**Goal:** The repository bundles no gflow content and connects to nov.ai.
**Depends on:** Phase 5
**Invariants & Boundaries:** No literal key in any config. Keep `docs/plans/film-studio-plugin/` unchanged.
**Files:**
- Delete: `skills/gflow-cli/`, `skills/video-production/`, `LICENSE-gflow-cli`, `tests/check-bundled.sh`, `tests/bundled.sha256`
- Modify: `.mcp.json`, `mcp_config.json`
- Modify: `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `package.json`
- Modify: `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `install-agy-ide.py`
- Modify: `tests/spec-check.py`, `tests/agent-and-install-test.py`
- Create, only if `spike.md` requires it: one Codex-specific MCP config file named in `spike.md`
**Tasks:**
1. Update `tests/spec-check.py`: `EXPECTED_SKILLS = {"film-studio"}`, the nov.ai URL, the exact header value, no `gflow` string in any tracked file outside `docs/plans/`. Update `tests/agent-and-install-test.py` to drop upstream paths and check the staged `mcp_config.json`.
2. Delete the upstream files and switch the configs, the installer `ALLOWLIST`, and `package.json` `files`.
3. Set version `0.2.0` and nov.ai descriptions in all 5 manifests. Rewrite `THIRD_PARTY_NOTICES.md` and the `AGENTS.md` invariants and Verification Checks.
**Acceptance Criteria:**
- `git grep -n -i gflow -- . ':!docs/plans'` prints nothing.
- `python3 install-agy-ide.py --stage <tmpdir>` exits 0.
- All 5 manifests report version `0.2.0`.
**Reviewer Checklist:**
- The header value is exactly `Bearer ${NOVAI_API_KEY}` or the documented per-harness equivalent.
- `AGENTS.md` lists exactly the checks below.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `python3 tests/clip-check-test.py`
- `python3 tests/agent-and-install-test.py`
- `! git grep -n -i gflow -- . ':!docs/plans'`
