---
name: film-studio
description: "Direct and produce a multi-shot AI film on nov.ai through a 7-stage studio pipeline: intake and model pinning (Stage 0), script breakdown (Stage 1), directorial vision and treatment (Stage 2), world, cast, and prop assets (Stage 3), cinematic language, shot selection, and prompt compilation (Stage 4), canary-gated or --max-vnd autonomous shooting (Stage 5), and temporal QA, assembly, and review (Stage 6). Use when the user asks to direct an AI film, build a film studio workflow, write a directorial treatment, design camera blocking and shot selection, or run a stage-gated film production."
---

# Film Studio

Orchestrate a multi-shot AI film from initial premise to verified final cut using the nov.ai MCP server (`https://nov.ai.vn/api/mcp`) and local Python and `ffmpeg` tools.

- Creative, compilation, QA, and assembly contracts live in [`references/directorial-vision.md`](references/directorial-vision.md), [`references/world-and-cast.md`](references/world-and-cast.md), [`references/cinematic-language.md`](references/cinematic-language.md), and [`references/assembly-and-review.md`](references/assembly-and-review.md).
- Project automation scripts live in [`scripts/new_film.py`](scripts/new_film.py), [`scripts/gate_state.py`](scripts/gate_state.py), [`scripts/compile_film.py`](scripts/compile_film.py), [`scripts/media_index.py`](scripts/media_index.py), [`scripts/clip_check.py`](scripts/clip_check.py), and [`scripts/build_review.py`](scripts/build_review.py).

## nov.ai MCP Server and Safety Rules

The plugin connects to MCP server `novai` at `https://nov.ai.vn/api/mcp` with these tools:

- `list_models`, `get_model`, `estimate_price`, `upload_media`, `create_generation`, `get_generation`, `wait_generation`, `list_generations`, `get_balance`, `stitch_videos`.

Tool name prefixes differ by harness (for example, `mcp__novai__<tool>` or server-scoped tool calls). **Read each tool's input schema from the harness before the first call** rather than assuming parameter names.

Enforce these operational rules at every stage:

1. **Main session only:** Never call nov.ai MCP tools inside a sub-agent. Sub-agents edit local project files and run offline validators only.
2. **One paid call at a time:** Never run two paid nov.ai calls concurrently. Execute requests sequentially through the VND ledger.
3. **API key privacy:** Never ask the user for `NOVAI_API_KEY` in chat, and never read, log, or print the API key.
4. **No sensitive media uploads:** Never upload sensitive personal data, beneficiary data, or PHI as reference media.
5. **Pinned models only:** Never hardcode model names and never pass `"server": "auto"`. Always capture pinned models and `server_id` values in `<film>/models.json`.

## Sub-Agent Dispatch and Standalone Fallback

Dispatch file-only role sub-agents when the host provides sub-agent tools; otherwise read the corresponding `agents/<role>.md` file in the plugin root and execute its steps inline:

- Stage 1 Script Breakdown: `script-breakdown` (`agents/script-breakdown.md`)
- Stage 2 Directorial Vision: `director` (`agents/director.md`)
- Stage 4 Shot Selection: `cinematographer` (`agents/cinematographer.md`)
- Stage 5 and Stage 6 Temporal QA: `qa-reviewer` (`agents/qa-reviewer.md`)

## Paid Request Flow (8 Steps)

Every paid generation (Stage 3 plates, Stage 5 start frames, video clips, and voiceover audio) follows this exact 8-step sequence in the main session:

1. **Resolve inputs and reference URLs:** In Stage 5, take the ID to shoot only from fresh `pending_ids` stdout returned by `python3 skills/film-studio/scripts/compile_film.py <film_dir> --check-only --json`, and use `<film>/build/requests.json` only to look up that ID's compiled request payload (and its `hash` field as `--request-hash`). For Stage 3 plates (which are not in `build/requests.json`), prepare a plate request with ID `plate-<name>`, kind `plate`, and a deterministic hex hash of its inputs as `--request-hash`. For each local reference file, run:
   ```bash
   python3 skills/film-studio/scripts/media_index.py get <film_dir> --path <rel_path>
   ```
   On exit `3` (cache miss), upload the file with `upload_media` and record its HTTPS URL via `media_index.py add <film_dir> --path <rel_path> --url <https_url>`.
2. **Quote cost:** Call `estimate_price` with the pinned `model`, pinned `server_id`, and flat model params.
3. **Log submit and mint idempotency key:**
   ```bash
   python3 skills/film-studio/scripts/gate_state.py log-submit <film_dir> \
     --id <req_id> --kind <video|image|voice|plate> \
     --request-hash <hex_hash> --quoted-vnd <quote_vnd> \
     [--source-sha256 <clip_sha256>] --json
   ```
   For Stage 5 requests, pass the request's `hash` from `build/requests.json` as `--request-hash`; for Stage 3 plates (which are not in `build/requests.json`), pass the deterministic hex hash of the plate's inputs from step 1. For a `chain` submit, also pass `--source-sha256 <sha256 of clips/<chain_from>.mp4>` (64 hex characters) so the ledger binds the submit to the current upstream clip bytes. `log-submit` verifies that `spent_vnd` plus open pending quotes plus the new quote stays within `budget_ceiling_vnd` and `confirmed_estimate_vnd`, checks `MAX_REROLLS = 2`, ensures no active submit exists for `<req_id>`, and outputs the idempotency key `<film_uid>-<id>-<hash12>-a<attempt>` (`hash12` is the first 12 hex characters of the compiled request hash computed from local file SHA-256 values, never upload URLs).
4. **Create generation:** Call `create_generation` with the pinned `model`, pinned `server_id`, `strict: true`, the returned `idempotency_key`, and the request params (placing resolved reference URLs under the model's `image_param`).
5. **Record actual create cost:**
   ```bash
   python3 skills/film-studio/scripts/gate_state.py record-create <film_dir> \
     --id <req_id> --cost-vnd <cost> --generation-id <gen_id> --json
   ```
6. **Wait up to 20 minutes total:** Poll with `wait_generation` (up to 50 seconds per call, per the nov.ai MCP page https://nov.ai.vn/api-docs/mcp; use `get_generation` if needed) until a terminal status (`succeeded`, `failed`, or `cancelled`), capping total wait time at **20 minutes per request**. At the 20-minute limit, record `timeout_reconcile` (`gate_state.py record-result <film_dir> --id <req_id> --state timeout_reconcile`), check `list_generations` to reconcile the actual server status, and **never resubmit blindly**.
7. **Download output at once:** On `succeeded`, download `output.files[].url` into `<film>/plates/` or `<film>/clips/` (for voiceover audio, `<film>/clips/<vo_id>.<ext>`). Per the nov.ai API docs (https://nov.ai.vn/api-docs), output files on the server may be removed after some time, so download at once.
8. **Record terminal result:**
   ```bash
   python3 skills/film-studio/scripts/gate_state.py record-result <film_dir> \
     --id <req_id> --state <succeeded|failed|cancelled|timeout_reconcile> \
     [--refunded] [--generation-id <gen_id>] [--output-path <rel_path>] \
     [--qa-status <unset|pass|fail>] [--note "<note>"] --json
   ```
   When `refunded` is true on a `failed` or `cancelled` reply, pass `--refunded` so the ledger subtracts `charged_vnd` from `spent_vnd`. Because `record-result` closes an attempt into a final state and stores `qa_status` on the submit record as well as in `qa_verdicts`, run clip QA on video shots before recording `succeeded` with `--qa-status pass|fail`. After a QA failure (`--qa-status fail`), the shot stays in `pending_ids`; no recompile is needed unless an upstream input changes.

## Spend Approval, Voice Policy, and Shot Modes

- **Spend approval (`autonomous` mode):** `--max-vnd <N>` is mandatory and positive. Before the first paid call (including Stage 3 plates), sum quotes across planned requests, show the total VND quote, `--max-vnd` ceiling, and `get_balance` result, and obtain explicit human confirmation. Then lock the confirmed estimate:
  ```bash
  python3 skills/film-studio/scripts/gate_state.py confirm-estimate <film_dir> --total-vnd <total_vnd>
  ```
  If a reroll or re-quote pushes projected spend above `confirmed_estimate_vnd`, `log-submit` exits `45`; stop and ask a human for a new confirmation via `confirm-estimate`. In `gated` mode, stage approvals apply, and `budget_ceiling_vnd` applies whenever `--max-vnd` is set.
- **Voice policy:**
  - `voiceover_post` (default): Dialogue is generated through a pinned nov.ai voice model (`models.json` `defaults.voice`) via the same VND ledger (the compiler emits `<sid>-vo01`, ... `voice` requests using each speaker's `voice_id`), and mixed locally at Stage 6. In `voiceover_post`, characters speak on camera and move their lips. The video prompt keeps the spoken line, and video models exposing an `audio` param receive `audio: false`. Stage 6 aligns the voice audio to the shot. Sync is approximate.
  - `native_dialogue`: Allowed when on-camera speech is required. Each speaking character in `bible.json` carries a verbatim `voice_descriptor` that `compile_film.py` injects identically into every spoken shot of that character. Warn the filmmaker in Stage 2 that voices can drift across clips in `native_dialogue`.
  - `silent_strip`: Visual-only cut; Stage 6 strips any audio stream with `ffmpeg -an`.
- **Shot modes:** `t2v`, `r2v`, `i2v`, `composited_i2v`, and `chain`. The `extend` mode is not supported. A `chain` shot extracts the last frame of the `chain_from` clip locally with `ffmpeg` (`plates/<id>_start.png`), uploads it, and submits an `i2v` request from that frame.

## Errors and Edge Cases

| Condition | Agent action |
|---|---|
| HTTP 401 or missing `NOVAI_API_KEY` | Stop. Tell the user to set `NOVAI_API_KEY` in the shell environment. Never ask for the key in chat. |
| `estimate_price` HTTP 400 | Fix `shots.json` or `models.json` and compile again. No spend occurs. |
| Expired reference file | Run `media_index.py invalidate`, upload again once with `upload_media`, run `media_index.py add`, and retry with the same idempotency key. |
| Pinned server unhealthy | Capture the model again with `get_model` and update `models.json`. Gate 3 reopens. |
| Status `failed` or `cancelled` | Record `record-result --state failed|cancelled` with `--refunded` when true. Not a reroll. |
| Defective take | Counts as a reroll (`state == "succeeded"`). Change one variable. Stop after `MAX_REROLLS = 2`. |
| 20-minute wait limit reached | Record `record-result --state timeout_reconcile`. Check `list_generations`. Never resubmit blindly. |
| Ceiling or confirmed estimate exceeded (`log-submit` exit `45`) | Stop and ask the user for approval before spending more. |
| Balance too low | Stop and report the VND shortfall from `get_balance`. |

## Seven-Stage Studio Workflow

Enforce stage progression through [`scripts/gate_state.py`](scripts/gate_state.py). Editing an approved artifact changes its `sha256` hash and reopens downstream gates automatically. Projects must use `schema_version: 2`.

### Stage 0: Intake, Model Pinning, and Project Scaffold
1. Collect premise, deliverable purpose, aspect (`16:9` or `9:16`), target runtime, `audio_mode` (`voiceover_post` default, `native_dialogue`, or `silent_strip`), `captions` (`none`, `burned_in`, or `sidecar_srt`), and execution `mode` (`gated` default, or `autonomous` requiring an explicit positive `--max-vnd <N>`).
2. Read MCP tool schemas, call `get_balance` to check VND balance, and call `list_models` to select video, image, and (for `voiceover_post`) voice models. Pick a voice model and a `voice_id` that support the dialogue language.
3. Call `get_model` for each chosen model with a pinned `server_id` (never `"auto"`).
4. Write `<film>/models.json` in the exact shape that `compile_film.py` reads:
   ```json
   {
     "defaults": {
       "video": "<video_model_id>",
       "image": "<image_model_id>",
       "voice": "<voice_model_id_or_null>"
     },
     "models": {
       "<model_id>": {
         "model": "<exact raw.id>",
         "server_id": "<pinned raw.server_id>",
         "version_hash": "<raw.version_hash>",
         "raw": { "...": "unchanged get_model reply" }
       }
     }
   }
   ```
   `compile_film.py` derives constraints from `raw` into `build/model_constraints.json`, so do not add a `constraints` key to `models.json`.
5. Scaffold `<film>/` via [`scripts/new_film.py`](scripts/new_film.py):
   ```bash
   python3 skills/film-studio/scripts/new_film.py <film_dir> \
     --title "<title>" --aspect 16:9 --audio-mode voiceover_post \
     --captions none --mode gated [--max-vnd <N>]
   ```
   Completion criterion: `<film>/models.json`, `<film>/brief.md`, and `<film>/production.json` (`schema_version: 2`) exist on disk.

### Stage 1: Script Breakdown (Gate 1)
1. Dispatch `script-breakdown` (or follow `agents/script-breakdown.md` inline) to produce `<film>/script.md` with scene slugs, verbatim spoken lines, speaker order, delivery cues, physical action beats, and cast, location, and prop inventory.
2. In `gated` mode, present `script.md` and pause; once confirmed (or immediately in `autonomous` mode), lock Gate 1:
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate script
   ```
   Completion criterion: `gate_state.py check <film_dir> --gate script` exits `0`.

### Stage 2: Directorial Vision (Gate 2)
1. Read [`references/directorial-vision.md`](references/directorial-vision.md). Dispatch `director` (or follow `agents/director.md` inline) to write `<film>/treatment.md` and initialize `<film>/bible.json` with dramatic thesis, optical and color tokens, verbatim location geometry, discrete static `lighting_states`, and voice strategy (`voice_id` for `voiceover_post`; verbatim `voice_descriptor` plus an explicit cross-clip voice drift warning for `native_dialogue`).
2. Run [`scripts/compile_film.py`](scripts/compile_film.py) in bible-only preflight mode and fix every `COMPILE ERROR` before Gate 2 approval:
   ```bash
   python3 skills/film-studio/scripts/compile_film.py <film_dir> --bible-only
   ```
3. In `gated` mode, pause for filmmaker sign-off on `treatment.md`; once `--bible-only` exits `0`, lock Gate 2:
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate vision
   ```
   Completion criterion: `compile_film.py <film_dir> --bible-only` and `gate_state.py check <film_dir> --gate vision` both exit `0`.

### Stage 3: World, Cast, and Prop Assets
1. Read [`references/world-and-cast.md`](references/world-and-cast.md). Run `python3 skills/film-studio/scripts/compile_film.py <film_dir> --bible-only` and require exit `0` before the first paid plate call.
2. Build all visual anchors sequentially in the main session through the 8-step Paid Request Flow using the pinned image model (`--id plate-<name> --kind plate`), confirming estimated VND spend first if in `autonomous` mode:
   - **Cast:** Generate turnaround plates (`plates/cast_<name>.png`) with an adult descriptor word (`man`, `woman`, `male`, `female`, `gentleman`, `lady`, or `adult`, for example `a non-binary adult`) in both `gender_noun` and `face_prompt`, and zero age phrasing. Costume states share `base_character`, byte-identical `face_prompt`, identical `voice_id` and `voice_descriptor`, and anchor-referenced turnaround plates.
   - **Locations:** Generate one anchor wide plate first (empty room, no people), upload it via `upload_media` and `media_index.py add`, then generate each reverse or detail plate referencing that anchor URL.
   - **Props:** Generate blank, scale-anchored prop sheets (`plates/prop_<name>.png`).
3. Record every `plates/*.png` path, `voice_id` / `voice_descriptor`, and prop metadata in `<film>/bible.json`, then rerun `python3 skills/film-studio/scripts/compile_film.py <film_dir> --bible-only` and require exit `0`.
   Completion criterion: Every cast, location, and prop plate referenced in `bible.json` exists on disk and `compile_film.py <film_dir> --bible-only` exits `0`.

### Stage 4: Cinematic Language, Shot Selection, and Compilation (Gate 3)
1. Read [`references/cinematic-language.md`](references/cinematic-language.md). Dispatch `cinematographer` (or follow `agents/cinematographer.md` inline) to author `bible.json["setups"]` and `<film>/shots.json` with 180-degree `axis_owner`, named setups, motivated camera moves, and nov.ai mode routing (`t2v`, `r2v`, `i2v`, `composited_i2v`, `chain`).
2. Compile and validate the project via [`scripts/compile_film.py`](scripts/compile_film.py):
   ```bash
   python3 skills/film-studio/scripts/compile_film.py <film_dir> --json
   ```
   `compile_film.py` writes `<film>/build/prompts/<id>.txt`, `<film>/build/model_constraints.json`, and `<film>/build/requests.json`, and returns `shot_count`, `request_count`, `rebill_count`, `rebill_ids`, `pending_count`, `pending_ids`, and `defaulted_params`. Fix every `COMPILE ERROR` and review `defaulted_params` before proceeding.
3. In `gated` mode, pause for filmmaker approval of `shots.json`, plates, `defaulted_params`, and `rebill_ids` (`rebill_ids` is the Gate 3 change diff only; Stage 5 shoots `pending_ids`); then lock Gate 3 (requires prerequisite gates `script` and `vision` to pass `check`, and binds the compiled request set via `request_digest`):
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate shots
   ```
   Completion criterion: `compile_film.py` and `gate_state.py check <film_dir> --gate shots` both exit `0`.

### Stage 5: Canary Shoot and Sequential Batch Generation (Gate 4)
1. **Model drift and gate check:** Before any Stage 5 paid call, verify `gate_state.py check <film_dir> --gate shots` exits `0` (confirming files, source `request_digest`, and on-disk `build/requests.json` match) and call `get_model` again for every pinned model in `<film>/models.json`. If any `version_hash` changed, capture the updated model entry into `models.json` and re-compile; changing `models.json` reopens Gate 3 (`shots`), which must be re-approved before shooting.
2. **Quote and spend confirmation:** Run `python3 skills/film-studio/scripts/compile_film.py <film_dir> --check-only --json`, take the IDs to quote only from its fresh `pending_ids` stdout (never from the snapshot in `build/requests.json`), use `<film>/build/requests.json` only to look up the request payloads for those IDs, and run `estimate_price` across them (`rebill_ids` is the Gate 3 change diff only). In `autonomous` mode (or if projected spend exceeds `confirmed_estimate_vnd`), show the total VND quote, `--max-vnd` ceiling, and `get_balance`, obtain human confirmation, and run `gate_state.py confirm-estimate <film_dir> --total-vnd <total_vnd>`.
3. **Canary shot first:** Using the fresh `pending_ids` stdout from `compile_film.py <film_dir> --check-only --json` (and `<film>/build/requests.json` only to look up request payloads), execute only the first representative dialogue or hero-prop shot (plus its `depends_on` image start frame for `composited_i2v`) through the 8-step Paid Request Flow. Skip the canary shot or any dependency that is not in `pending_ids` (for example, when resuming after the start frame or canary take is already done).
4. **Canary QA:** When a new canary take is shot, run [`scripts/clip_check.py`](scripts/clip_check.py) on `<film_dir>/clips`, dispatch `qa-reviewer` (or follow `agents/qa-reviewer.md` inline) to inspect `clip_check.json` and `<id>_1fps.png` across all 7 temporal defect classes (checking lip sync by eye, and for `voiceover_post` that the speaker visibly speaks during the line), write `<film_dir>/qa/verdicts.json`, and record the result via `gate_state.py record-result <film_dir> --id <id> --state succeeded --output-path clips/<id>.mp4 --qa-status pass|fail`.
5. In `gated` mode, pause for filmmaker approval of the canary clip, then lock Gate 4 (requires prerequisite gate `shots`, matching on-disk `build/requests.json`, and a QA-passed video take matching the current compiled request set, and binds `request_digest`):
   ```bash
   python3 skills/film-studio/scripts/gate_state.py approve <film_dir> --gate canary
   ```
6. **Sequential batch:** Before each batch step, run `python3 skills/film-studio/scripts/compile_film.py <film_dir> --check-only --json`, take the remaining IDs to shoot only from its fresh `pending_ids` stdout, use `<film>/build/requests.json` only to look up their request payloads, and execute them in dependency order (skipping any canary or dependency not in `pending_ids`), strictly one paid call at a time, through the 8-step Paid Request Flow (passing each Stage 5 request's `hash` from `build/requests.json` as `--request-hash`). For `chain` shots, extract the last frame of `clips/<chain_from>.mp4` with `ffmpeg` into `plates/<id>_start.png` before uploading and creating the `i2v` request, and pass `--source-sha256 <sha256 of clips/<chain_from>.mp4>` to `gate_state.py log-submit`. After a QA failure, the shot stays in `pending_ids`; no recompile is needed unless an input changes.
   Completion criterion: Every shot in `shots.json` has a verified `<id>.mp4` in `<film>/clips/` (and every `voiceover_post` line has its downloaded voice file).

### Stage 6: Full QA, Assembly, and Review Deliverable
1. Follow [`references/assembly-and-review.md`](references/assembly-and-review.md): run `python3 skills/film-studio/scripts/clip_check.py <film_dir>/clips` and complete `qa-reviewer` 1 fps temporal strip and visual lip-sync inspection for every clip, writing `<film_dir>/qa/verdicts.json`.
2. Assemble `<film>/final/<slug>.mp4` locally with `ffmpeg`'s `concat` filter at `-r 24 -fps_mode cfr`, using Intel QSV or VAAPI hardware encoding when available and `libx264` fallback. Strip audio with `-an` when `audio_mode == "silent_strip"`, mix downloaded voiceover tracks (and optional ducked music) when `audio_mode == "voiceover_post"`, and attach or burn script-sourced `.srt` captions when requested. Use `stitch_videos` only for a quick preview cut or when local `ffmpeg` is unavailable.
3. Verify the final cut via [`scripts/clip_check.py`](scripts/clip_check.py) (`av_duration_delta_s <= 0.1` s when audio is present):
   ```bash
   python3 skills/film-studio/scripts/clip_check.py <film_dir>/final/<slug>.mp4 --final
   ```
4. Build `<film>/review/index.html` via [`scripts/build_review.py`](scripts/build_review.py):
   ```bash
   python3 skills/film-studio/scripts/build_review.py <film_dir> --json
   ```
   Completion criterion: `clip_check.py <film>/final/<slug>.mp4 --final` exits `0` and `<film>/review/index.html` exists on disk.
