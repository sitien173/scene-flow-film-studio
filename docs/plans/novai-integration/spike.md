# Phase 1 Spike: Harness Config and nov.ai Schema

**Date:** 2026-12-08
**Executor:** inline (Coordinator)

## 1. MCP config per harness

| Harness | File | Accepted format | Evidence |
|---|---|---|---|
| Claude Code 2.1.331 | `.mcp.json` | `"type": "http"`, `"url"`, `"headers": {"Authorization": "Bearer ${NOVAI_API_KEY}"}` | Docs https://code.claude.com/docs/en/mcp: `${VAR}` expands in `command`, `args`, `env`, `url`, and `headers`. Test: `claude mcp get novai` in a copy of the repo parsed the combined file below with exit 0. |
| Codex CLI 0.173.0 | `.mcp.json`, through `.codex-plugin/plugin.json` `"mcpServers": "./.mcp.json"` | `"url"` plus `"bearer_token_env_var": "NOVAI_API_KEY"` | Source `codex-rs/config/src/mcp_types.rs`: no `${VAR}` interpolation, `bearer_token_env_var` names the variable. Test: plugin installed in a temporary `CODEX_HOME`. `codex mcp get novai --json` showed `"type": "streamable_http"`, `"bearer_token_env_var": "NOVAI_API_KEY"`, `"http_headers": null`. |
| Antigravity CLI 1.5.26 | `mcp_config.json` | `"serverUrl"` plus `"headers": {"Authorization": "Bearer ${NOVAI_API_KEY}"}` | Test: `agy mcp add --header 'Authorization: Bearer ${NOVAI_API_KEY}' novai https://nov.ai.vn/api/mcp` in a temporary `HOME` wrote `serverUrl` and `headers`. CHANGELOG 1.4.0: plugin MCP header variables such as `"Bearer ${TOKEN}"` now expand. |

### Decision

One shared `.mcp.json` serves Claude Code and Codex:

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

Claude Code uses `headers` and accepts the extra key. Codex uses `bearer_token_env_var` and ignores `headers`. No Codex-specific file is needed.

`mcp_config.json` for Antigravity:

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

Antigravity before 1.4.0 sends the literal placeholder. README must state Antigravity 1.4.0 or later.

### Not verified

- A live authenticated connection in any harness. `NOVAI_API_KEY` was not set in the session. Tests used a dummy value or no value.
- Pi harness MCP config. The repository has no Pi-specific MCP file.

## 2. nov.ai model schema

### Source

`GET https://nov.ai.vn/api/v1/models` and `GET https://nov.ai.vn/api/v1/models/{id}` need no key per api.md. Fixtures were captured from these public endpoints on 2026-12-08. They contain no account data.

| Fixture | Model id | Server | Purpose |
|---|---|---|---|
| `tests/fixtures/novai/get_model_video.json` | `seedance-2.5-3` | `sv18` | Video with `duration` enum, `image_mode`, `image_urls` (max 30) |
| `tests/fixtures/novai/get_model_video_no_duration.json` | `google-veo-3.1` | `sv3` | Video without a duration param, for fail-closed tests |
| `tests/fixtures/novai/get_model_image.json` | `nano-banana-2.1` | `sv3` | Image with `reference_image_urls` (max 20) |
| `tests/fixtures/novai/get_model_audio.json` | `tts` | `sv3` | Voice model with `voice` enum and `text` |
| `tests/fixtures/novai/list_models.json` | 4 video entries | various | Catalog shape: `object`, `catalog_version`, `synced_at`, `data` |

Top-level keys of a model detail: `available_servers`, `canonical_model`, `created_at`, `description`, `disabled_reason`, `enabled`, `eta_seconds`, `group_id`, `group_name`, `groups`, `id`, `maintenance`, `maintenance_until`, `name`, `object`, `output`, `params`, `pricing`, `queue`, `requires_exact_model_id`, `server_id`, `server_name`, `server_status`, `sort_order`, `status`, `type`, `updated_at`, `version_hash`.

Each `params[]` item has `name`, `type`, `required`, and optional `default`, `options[{value,label}]`, `min`, `max`, `file_type`, `multiple`, `max_files`, `only_if`, `options_by`. api.md also documents a model-level `combinations` field. None of the 4 fixtures has it.

### `constraints` mapping

| Constraint | Derivation from `raw` | When missing |
|---|---|---|
| `durations` | Param named `duration` or `seconds`. Enum: integer values of `options[].value`. Integer or number with `min` and `max`: every integer in that range. | `COMPILE ERROR` for a video model. Not needed for image or audio. |
| `duration_param` | The name of that param. | As above. |
| `aspect_ratios` | Param named `aspect_ratio`: `options[].value` without `auto`. | `COMPILE ERROR` for image and video models. A `size` param alone is not mapped. |
| `image_param` | First `file_url` param with `file_type: image`, in this order: `reference_image_urls`, `image_urls`, `image_url`, then any other name. | `null`. A shot with references fails. |
| `max_reference_images` | `max_files` of `image_param` when `multiple` is true, else 1. | 0. |
| `first_frame` | True when an `image_mode` enum has `first_frame`, or when `image_param` is single and required. | False. `i2v`, `composited_i2v`, and `chain` shots fail. |
| `param_names` | Every `params[].name`. | Empty set. |
| `required_params` | Every name with `required: true`. | Empty set. |
| `combinations` | Model-level `combinations` when present. | `null`. No combination check. |

`google-veo-3.1` has `image_urls` with `multiple: true`, `required: false`, and no `image_mode`. The rule gives `first_frame: false` for it, so start-frame shots fail on that model. This is intended fail-closed behavior. Only `t2v` and `r2v` shots may use such a model.

### Mode to parameter mapping

| Shot mode | Request params |
|---|---|
| `t2v` | `prompt`, duration param, `aspect_ratio` |
| `r2v` | plus `image_param` with reference URLs. If `image_mode` exists: `reference`. |
| `i2v`, `composited_i2v`, `chain` | `image_param` with one start frame. If `image_mode` exists: `first_frame`. |

## 3. MCP tool input schemas

Not verified. `tools/list` returns HTTP 401 without a key. The documented REST equivalents are:

| MCP tool | REST equivalent | Documented input |
|---|---|---|
| `estimate_price` | `POST /v1/estimate` | `model`, `server_id`, model params flat |
| `create_generation` | `POST /v1/generations` | `model`, `server_id` or `server`, `strict`, `idempotency_key`, model params flat |
| `wait_generation` | none | generation id; waits up to 50 s per call |
| `upload_media` | `POST /account/ai/uploads` | base64 up to 10 MB or https URL up to 25 MB; returns `url` |
| `stitch_videos` | none | 2 to 20 clip URLs, transition `fade`, `dissolve`, or `slideleft`, optional music |

The generation object returns `id`, `code`, `status`, `progress`, `cost`, `currency`, `refunded`, `output.files[].url`, and `error`.

## 4. Decisions and debt

- Decision: Fixtures come from the public REST catalog, not from the MCP `get_model` tool, because no key was available. Assumption: the MCP `get_model` reply carries the same model object. Debt owner: user. Verify with one `get_model` call once `NOVAI_API_KEY` is set.
- Decision: Two extra fixtures, `get_model_video_no_duration.json` and `get_model_audio.json`, are added beyond the plan file list. They support the fail-closed test and `voiceover_post`.
- Debt owner user: capture the exact `tools/list` input schemas for the 5 tools above.
