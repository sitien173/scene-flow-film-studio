# Phase 1 Decision Notes

## Task 1

### Decisions made
- One shared `.mcp.json` with both `headers` and `bearer_token_env_var`. Evidence in spike.md section 1.

### Spec deviations
- Configs were tested with a dummy key and without a live authenticated connection.

### Assumptions
- Claude Code expands `${NOVAI_API_KEY}` at connection time. `claude mcp get` shows the unexpanded template.

### Follow-ups for human
- Run one live connection per harness with a real key.

### Test evidence
- `claude mcp get novai` in a repo copy -> exit 0, Type http, header template shown.
- `codex mcp get novai --json` with plugin installed in temp CODEX_HOME -> bearer_token_env_var NOVAI_API_KEY, http_headers null.
- `agy mcp add` in temp HOME -> mcp_config.json with serverUrl and headers.

## Task 2

### Decisions made
- Fixtures from public REST endpoints `/v1/models` and `/v1/models/{id}`, which need no key.

### Spec deviations
- NOVAI_API_KEY was unset, so no MCP tool call ran. Added 2 fixtures beyond the plan list.

### Follow-ups for human
- Verify that MCP `get_model` returns the same object.

## Task 3

### Decisions made
- `constraints` mapping in spike.md section 2.

### Spec deviations
- MCP tool input schemas are not captured. REST equivalents are recorded instead.

### Follow-ups for human
- Capture `tools/list` with a real key.
