# nov.ai Integration Design

**Status:** Confirmed 2026-12-08
**Consultation:** Refract adviser job `dd6e4215-b328-4fca-ab22-0327a2cf6eb8` (claude-opus-5-5) found 14 issues. The design adopts its ledger, idempotency, media-expiry, fail-closed validation, and test-breakage recommendations.

## Purpose

Replace the Google Flow `gflow` backend of the `film-studio` plugin with the nov.ai MCP server at `https://nov.ai.vn/api/mcp`. Remove all bundled gflow-cli upstream content. Keep the 7-stage studio pipeline, its gates, the canary shot, the reroll cap, and the spend ceiling.

## Users and Success Criteria

Users are filmmakers who run the plugin in Claude Code, Codex, Antigravity, or Pi with their own nov.ai account.

Success criteria:

- No `gflow` string remains outside `docs/plans/`.
- Each harness connects to nov.ai with `NOVAI_API_KEY` from the environment. No committed file contains a key.
- Every paid request goes through the VND ledger with an idempotency key.
- `compile_film.py` validates shots against `<film>/models.json` and contains no hardcoded model names.
- All verification checks pass offline.

## Constraints, Invariants, and Non-Goals

Constraints and invariants:

- Python scripts stay on Python 3.11+ standard library only.
- Version numbers stay identical across `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, and `package.json`.
- Root `agents/*.md` frontmatter holds only `name`, `description`, and `model: inherit`, and contains no `'''` sequences.
- Do not recreate `.agents/` at the repository root.
- The agent never calls nov.ai tools inside a sub-agent and never runs two paid calls at the same time.
- No MCP config file contains a literal secret.
- The agent does not upload beneficiary data or PHI as reference media.

Non-goals:

- nov.ai server-side workflows (`save_workflow`, `run_workflow`).
- Automatic lip-sync measurement.
- Automatic conversion of `schema_version` 1 film projects.
- The `extend` shot mode.
- Changes to `docs/plans/film-studio-plugin/`.

## Chosen Approach

Per-shot MCP calls: `estimate_price`, then `create_generation` with an idempotency key, then `wait_generation`, then a download. Local `ffmpeg` assembles the cut.

Rejected alternatives:

- nov.ai workflows for the whole film: no per-shot canary or QA before more spend, and the graph format is not public.
- Hybrid canary plus workflow batch: two execution paths for one result.
- Keep `skills/video-production/`: its text tells agents to run `gflow` commands.
- Move `clip_qa.py` into the plugin: the user chose to remove all upstream content.
- OAuth only: no headless use, and harness support differs.
- Hardcoded model allowlist: becomes wrong when nov.ai changes a model.
- `"server": "auto"`: the server can change between the quote and the create.
- `stitch_videos` only: no captions, no voiceover mix, and a 20-clip limit.

## Architecture and Data Flow

### Components

| Component | Change |
|---|---|
| `.mcp.json`, `mcp_config.json` | Server `novai`, URL `https://nov.ai.vn/api/mcp`, header `Authorization: Bearer ${NOVAI_API_KEY}`. A harness that needs other syntax gets its own file. |
| `skills/film-studio/SKILL.md` | Rewritten for nov.ai tools. No Lane A/B, no `project_id`, no character entities. |
| `scripts/new_film.py` | Adds `--max-vnd` and writes a random `film_uid` and `schema_version: 2`. Drops `--lane`, `--project-id`, and `--max-credits`. |
| `scripts/compile_film.py` | Validates against `models.json`. Emits `<film>/requests.json` with one request per plate or shot and the total quote input. Emits no shell commands and no TOML. |
| `scripts/gate_state.py` | VND ledger, idempotency keys, new `record-create` subcommand, `schema_version` check. |
| `scripts/media_index.py` | New. Maps the local `sha256` of each file to its nov.ai URL and `uploaded_at` in `<film>/media.json`. |
| `scripts/clip_check.py` | New. Replaces `clip_qa.py`. |
| `scripts/build_review.py` | Reads the new QA keys and shows VND values. |

### Paid request flow

1. The agent reads one entry from `requests.json` and resolves reference URLs from `media.json`. A file without a URL is uploaded with `upload_media`.
2. The agent calls `estimate_price`.
3. `gate_state.py log-submit` checks that spent VND plus pending quotes plus the new quote stay within the ceiling. It writes the idempotency key `<film_uid>-<id>-<hash12>-a<attempt>`. `hash12` is the first 12 characters of the compiled request hash. The hash uses local file SHA-256 values, not URLs.
4. The agent calls `create_generation` with the pinned `server_id`, `strict: true`, and the key.
5. `gate_state.py record-create` records the actual `cost` from the reply.
6. The agent calls `wait_generation` until a terminal status, for at most 20 minutes in total per request. At the limit the state becomes `timeout_reconcile`.
7. On `succeeded`, the agent downloads the output into `plates/` or `clips/` at once.
8. `gate_state.py record-result` records the final state. When `refunded` is true, the ledger subtracts the cost.

A `chain` shot extracts the last frame of the previous clip with `ffmpeg` and sends an `i2v` request from that frame.

### Stages

| Stage | Behavior |
|---|---|
| 0 Intake | `get_balance`, `get_model` for each chosen model into `models.json`, then `new_film.py`. |
| 1 Script | No change. |
| 2 Vision | `bible.json` stores one voice descriptor per character. `voiceover_post` is the default audio mode. `native_dialogue` triggers a warning that voices can drift between clips. |
| 3 Assets | Plates are paid requests through the ledger. Each location has an anchor plate. Other angles are i2i requests from the anchor. |
| 4 Shots | Modes: `t2v`, `i2v`, `r2v`, `composited_i2v`, `chain`. The compiler writes `requests.json`. |
| 5 Canary and batch | Canary first, then one request at a time through the paid request flow. |
| 6 QA and assembly | `clip_check.py`, then local `ffmpeg`. `stitch_videos` only for a preview cut or when `ffmpeg` is missing. |

In `voiceover_post` mode, dialogue comes from a nov.ai voice model through the same ledger. The compiler inserts the identical voice descriptor text into every shot of a character.

### Spend approval

In `autonomous` mode, before the first paid call, the agent shows the total quote, the `--max-vnd` ceiling, and the `get_balance` result. A human must confirm. If a reroll would push spend above the confirmed estimate, the agent stops and asks again. In `gated` mode, the existing gate approvals apply, and the ceiling applies when it is set.

### `models.json` contract

- One entry per model with `model`, `server_id`, `version_hash`, `raw`, and `constraints`. `raw` is the unchanged `get_model` reply.
- `constraints` holds `durations`, `aspect_ratios`, `max_reference_images`, `param_names`, and `combinations`.
- If the compiler cannot get a needed constraint from `raw`, it reports `COMPILE ERROR`.
- `models.json` is in the gate files for `shots` and `canary`.
- Before Stage 5, the agent calls `get_model` again. A changed `version_hash` means the agent captures the model again, which reopens Gate 3.

### `clip_check.py` contract

Per clip: `has_video`, `has_audio`, `duration_s`, `width`, `height`, `aspect_ok`, `av_duration_delta_s`, `black_segments`, `freeze_segments`, `strip_path`, `pass`. The final cut requires `av_duration_delta_s` within `0.1 s`. The script calls `ffprobe` and `ffmpeg` with argument lists and no shell. Lip-sync is checked by eye.

## Errors and Edge Cases

| Condition | Agent action |
|---|---|
| HTTP 401 or missing `NOVAI_API_KEY` | Stop. Tell the user to set the variable. Never ask for the key in chat. |
| `estimate_price` HTTP 400 | Fix `shots.json` and compile again. No spend. |
| Expired reference file | Upload again once, update `media.json`, retry with the same idempotency key. |
| Pinned server unhealthy | Capture the model again. Gate 3 reopens. |
| Status `failed` or `cancelled` | Record the refund. Not a reroll. |
| Defective take | Counts as a reroll. Change one variable. Stop after `MAX_REROLLS = 2`. |
| 20-minute wait limit reached | Record `timeout_reconcile`. Check `list_generations`. Do not resubmit. |
| Ceiling or confirmed estimate exceeded | Stop and ask the user. |
| Balance too low | Stop and report the shortfall. |

## Migration

- Version `0.1.0` becomes `0.2.0` in all 5 manifests.
- Scripts refuse a project without `schema_version: 2` and tell the user to start a new film directory.
- `credit_*` fields become `*_vnd` fields with no alias. `--max-credits` becomes `--max-vnd`.
- Delete `skills/gflow-cli/`, `skills/video-production/`, `LICENSE-gflow-cli`, `tests/check-bundled.sh`, and `tests/bundled.sha256`.
- `THIRD_PARTY_NOTICES.md` states that the repository bundles no third-party content.
- `AGENTS.md` replaces the upstream, `gflow mcp run`, and `gflow` invariants with: no literal secret in MCP configs, no nov.ai tool calls in sub-agents, and the new verification checks.
- Update `install-agy-ide.py`, `package.json` `files`, `README.md`, `agents/*.md`, `commands/*.md`, and `skills/film-studio/references/*.md`.
- New reference text is first-party. Nothing is copied from the deleted upstream files.

## Testing

- `tests/spec-check.py`: nov.ai URL, exact header `Bearer ${NOVAI_API_KEY}`, no `gflow` string outside `docs/plans/`, skill and script lists, link resolution.
- `tests/compile-test.py`: `models.json` validation with a fixture built from the `api.md` shape, including fail-closed cases; `requests.json` output; `chain`; the VND ledger with pending quotes, `record-create`, refunds, reroll counting, idempotency key format, and `schema_version` refusal.
- `tests/clip-check-test.py`: new. Builds short synthetic clips with `ffmpeg` and checks each JSON key. Reports a skip, not a pass, when `ffmpeg` is missing.
- `tests/agent-and-install-test.py`: drops upstream paths and checks the staged MCP config.
- No test calls nov.ai.

Phase 1 spike before the main work:

1. Test the MCP config in Claude Code, Codex, and Antigravity with a dummy key. Record the accepted syntax per harness.
2. With the user's `NOVAI_API_KEY` set, call `get_balance`, `list_models`, and `get_model` for one video and one image model. These calls spend nothing. The agent does not read or print the key.
3. Save the replies as the schema sample and fix the `constraints` mapping.

## Risks and Open Questions

Risks:

- Codex and Antigravity may not expand `${VAR}` in headers. Each would then need its own config file.
- The real `get_model` reply may differ from the `api.md` shape.
- nov.ai is a paid external service that bills in VND. The organization must authorize the account and wallet before the first paid call.
- The removal of `LICENSE-gflow-cli` needs a human licensing review.
- The 20-minute wait limit is a project default, not a nov.ai limit.

Open questions: none.
