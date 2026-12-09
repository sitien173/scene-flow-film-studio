# Phase 2: Compiler validates against models.json and emits requests.json

## Goal & Outcome
- Plan Goal: Replace the Google Flow `gflow` backend of the film-studio plugin with the nov.ai MCP server (https://nov.ai.vn/api/mcp). Generation becomes per-request MCP calls: estimate_price -> create_generation -> wait_generation -> download.
- Phase Outcome: `skills/film-studio/scripts/compile_film.py` contains no hardcoded model names and emits no gflow commands. It validates shots against `<film>/models.json` and writes `<film>/build/requests.json`.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/novai-integration/phase-02/base`
- Prior State: Phase 1 captured real nov.ai model objects from the public REST catalog into `tests/fixtures/novai/`: `get_model_video.json` (seedance-2.5-3, sv18, duration enum "4".."30", image_mode reference|first_frame|first_last, image_urls max 30, audio boolean), `get_model_video_no_duration.json` (google-veo-3.1, no duration param, image_urls max 3, no image_mode), `get_model_image.json` (nano-banana-2.1, reference_image_urls max 20, aspect_ratio enum), `get_model_audio.json` (tts, voice enum, text string), `list_models.json`. Read `docs/plans/novai-integration/spike.md` section 2: it is the normative `constraints` mapping and mode-to-parameter mapping.
- Design: `docs/plans/novai-integration/DESIGN.md` (read "Architecture and Data Flow", "`models.json` contract", "Stages").
- Code Context: `compile_film.py` (672 lines) has: regex lint rules (SHOT_ID_RE, FORMAT_TRAP_RE, LIGHT_TRAVEL_RE, AGE_TRAP_RE, VANISH_TRAP_RE, GENDER_WORD_RE), VALID_MOVES, VALID_SCALES, VALID_MODES, MAX_PROMPT_CHARS, MAX_WPS, `validate_bible(bible, lane, multi_shot, errors)`, `select_model`, `compile_project(film_dir, check_only)` which writes `build/prompts/<id>.txt`, `build/run.sh`, `build/movie.toml`, a chain file, and updates `production.json` with rebill data, `render_run_sh`, `render_movie_toml`, `toml_str`, CLI `film_dir --check-only --json`. Tests in `tests/compile-test.py` (unittest; helpers `sample_bible`, `sample_shots`, `write_project_fixtures`, `run_py`).

## Required end state

### models.json (input, written by the agent in Stage 0)
```json
{
  "defaults": {"video": "<model id>", "image": "<model id>", "voice": "<model id or null>"},
  "models": {
    "<model id>": {"model": "<id>", "server_id": "<svN>", "version_hash": "<hash>", "raw": { ...unchanged get_model / GET /v1/models/{id} object... }}
  }
}
```
A shot may set `"model": "<model id>"`; otherwise it uses `defaults.video`. The model id must be a key of `models`. Missing `models.json`, a missing default, or an unknown id is a `COMPILE ERROR`.

### Constraint normalization
Implement a pure function that derives `constraints` from `raw` exactly per spike.md section 2: `durations`, `duration_param`, `aspect_ratios` (without "auto"), `image_param` (preference reference_image_urls, image_urls, image_url, then any other image file_url param), `max_reference_images`, `first_frame`, `param_names`, `required_params`, `combinations`, plus `image_mode_options` (options of an `image_mode` enum or empty) and `voice_options` (options of a `voice` enum or empty). The compiler never guesses: a video model without a derivable duration or aspect ratio, or an image model without a derivable aspect ratio, is a `COMPILE ERROR` that names the model and the missing constraint. Write the derived constraints for every model to `<film>/build/model_constraints.json`. Do not write constraints back into `models.json`.

### Shot validation
- VALID_MODES becomes {"t2v", "r2v", "i2v", "composited_i2v", "chain"}. `extend` is a `COMPILE ERROR`.
- Duration must be in the model's `durations`. Aspect (from production.json `aspect`) must be in `aspect_ratios`.
- Reference count (cast plates + location plate + prop sheets that the shot uses, as today) must be <= `max_reference_images`. `r2v` with references needs a non-null `image_param`.
- `i2v`, `composited_i2v`, `chain` need `first_frame: true`.
- `chain` needs `"chain_from": "<earlier shot id>"` that names an earlier shot in shots.json.
- Every param the compiler sets must be in `param_names`. Every `required_params` entry must be set.
- If `combinations` is non-null, the (duration, resolution) pair must be listed; if you cannot interpret the structure, report a `COMPILE ERROR`.

### Bible changes
Remove Lane A/B, `rung`, `entity_id`, and `rung_blocker` validation. `validate_bible` drops the `lane` argument. Each cast entry keeps `base_character`, `gender_noun`, `face_prompt`, `body_prompt`, `wardrobe_token`, `plate` and gains `voice_descriptor` (text) and optional `voice_id` (a value of the voice model's `voice_options`). The existing costume face-prompt byte-identity rule stays. If production.json `audio_mode` is `native_dialogue`, every speaking cast member needs a non-empty `voice_descriptor`, and the compiler inserts that exact descriptor text into the prompt of every shot where the character speaks. If `audio_mode` is `voiceover_post`, every speaking cast member needs a `voice_id` in the voice model's `voice_options`, and `defaults.voice` must be set. Ignore `lane` and `project_id` keys in production.json if present.

### requests.json (output: `<film>/build/requests.json`)
A JSON object `{"requests": [...], "rebill_ids": [...]}`. Entry kinds:
1. `"kind": "video"` for each shot: `id` (shot id), `model`, `server_id`, `strict`: true, `params` (prompt, duration under `duration_param` using the same JSON type as the enum option values or the number type, `aspect_ratio`, `image_mode` when the model has it: "reference" for r2v, "first_frame" for i2v/composited_i2v/chain; `audio` boolean when the model has an `audio` param: true only for native_dialogue), `image_param` (name or null), `reference_files` (ordered list of `{"path": "plates/...", "sha256": "<hex or null>"}`), `start_frame` (null, or `{"path": "plates/<id>_start.png", "source": "request:<id>_start" | "clip_last_frame:clips/<chain_from>.mp4"}`), `depends_on` (list of request ids), `hash`.
2. `"kind": "image"` start-frame request `<id>_start` for each `composited_i2v` shot, using `defaults.image`, with the same composited still prompt the compiler builds today and the shot's references.
3. `"kind": "voice"` for each dialogue line when `audio_mode` is `voiceover_post`: id `<shot id>-vo<NN>` (01-based), `model` = `defaults.voice`, params `{"text": <words>, "voice": <voice_id>}` (only names present in `param_names`).
URLs never appear in requests.json; references are local paths resolved to URLs at submit time by later phases.

### Hash and rebill
`hash` = sha256 over a canonical JSON of: kind, model, server_id, params, image_param, reference_files paths and sha256 values, start_frame, and the hashes of `depends_on` requests. `sha256` of a reference file is the file's content hash when the file exists under the film dir, else null. URLs and `media.json` never enter the hash. Keep the existing rebill behavior (compare with hashes stored in production.json; report `rebill_count` and the changed ids in `--json` output) but key it on request hashes.

### Removed
`RETIRED_MODELS`, `ACTIVE_VIDEO_MODELS`, `MODEL_REF_CAPS`, `VEOLITE_DURATIONS`, `select_model`, `render_run_sh`, `render_movie_toml`, `toml_str`, `build/run.sh`, `build/movie.toml`, the chain file, and `quoted_credits`. Keep `build/prompts/<id>.txt`.

## Invariants & Boundaries
- Preserve: all cinematography lint rules (format trap, light journey, age trap, vanish trap, words per second, axis owner, shot id format, prompt length, valid moves and scales). Python 3.11+ standard library only. CLI flags `film_dir`, `--check-only`, `--json` unchanged. Exit 0 on success, non-zero on any `COMPILE ERROR`.
- Out of Scope: `new_film.py`, `gate_state.py`, `build_review.py`, `media_index.py`, `clip_check.py`, docs, manifests, MCP configs, upstream skill folders. Do not touch `skills/gflow-cli/` or `skills/video-production/`. The test `test_lane_b_degradation_and_review_board_with_clip_qa` may keep its clip_qa and review-board parts (Phase 4 replaces them), but remove its Lane B compiler assertions and adapt it to the new bible and models.json.

## Files
Allowed production and test paths:
- `skills/film-studio/scripts/compile_film.py` (modify: everything above)
- `tests/compile-test.py` (modify: fixtures and tests)

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-02/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-02/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `spike.md`, `.handover.md`, `prompt.md`, fixtures under `tests/fixtures/novai/`, other phases, dependencies, or secrets. Do not call nov.ai or any network service.

## Tasks
- task-1: RED: in `tests/compile-test.py`, add a `write_models_json` helper that builds models.json from `tests/fixtures/novai/get_model_video.json`, `get_model_image.json`, `get_model_audio.json`. Update `sample_bible` (drop rung, entity_id, rung_blocker, voice; add voice_descriptor and voice_id from the tts fixture options) and `sample_shots` (durations valid for seedance-2.5-3). Add failing tests for constraint normalization of each fixture, the fail-closed case with `get_model_video_no_duration.json` as defaults.video, and `extend` rejection. Replace `bad_chain_omni` and `bad_retired_model` with: duration not in durations, too many references, i2v on a model without first_frame, unknown model id.
- task-2: GREEN: implement normalization, models.json loading, and shot validation; remove the deleted constants and functions.
- task-3: RED then GREEN: tests and implementation for requests.json (video, image start-frame, voice entries, chain with chain_from, depends_on), the hash rule (changing a reference file's bytes changes the hash; a media.json file with different URLs does not), voice descriptor insertion, and rebill on request hashes.

## Done When
- `grep -n -i 'gflow\|omni-1.2\|veo-lite\|toml' skills/film-studio/scripts/compile_film.py` prints nothing.
- A models.json whose `defaults.video` is the google-veo-3.1 fixture makes `compile_film.py` exit non-zero with `COMPILE ERROR` naming the missing duration.
- Changing only URLs in `<film>/media.json` does not change any request hash.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py` (Baseline: exit 0)
  - `bash tests/check-bundled.sh` (Baseline: exit 0)
  - `python3 tests/compile-test.py` (Baseline: exit 0)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.4/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`; write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-02/`. Leave Coordinator skills and Refract job submission to the Coordinator. Do not commit, stage, reset, or stash.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/novai-integration/phase-02/journal.md`, then return that block and the matching status line from `erp.md`.
