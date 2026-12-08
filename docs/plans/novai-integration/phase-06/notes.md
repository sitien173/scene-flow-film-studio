<!-- refract-shared-version: 4.1.4 -->

# Phase 6 Decision Notes

<!-- Created by the worker per worker-contract.md. Append one `## Task <M>` block per task. -->

## Task 1

### Decisions made
- Constructed the legacy-name grep token as `"g" + "flow"` inside `tests/spec-check.py` so `tests/spec-check.py` itself does not trigger `git grep -n -i gflow -- . ':!docs/plans'`.
- Used `git grep -l -E` for the `cmsnt_[A-Za-z0-9]{8,}` check so a failing run reports only file paths and never logs secret contents.
- Added manifest description parity and `package.json` `files` existence checks in `check_manifests`, plus staged skill-set and `LICENSE*` assertions in `tests/agent-and-install-test.py`.
- Skipped git-backed checks with a printed `SKIP` note when `git` is unavailable or `ROOT` is outside a git work tree.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Manifest version parity in `tests/spec-check.py` stays version-agnostic (`len(ver_set) == 1`), while the phase Done When check confirms all 5 manifests report `0.2.0`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/spec-check.py` -> exit code 1 with 5 `BAD` checks: `mcp_config.json matches nov.ai MCP config using NOVAI_API_KEY`, `.mcp.json matches nov.ai MCP config using NOVAI_API_KEY`, `.mcp.json novai entry declares both headers and bearer_token_env_var`, `skills set == ['film-studio']`, and `no tracked file outside docs/plans/ contains gflow (220 match(es), rc=0)`.
  - RED: `python3 tests/agent-and-install-test.py` -> exit code 1 (`Ran 2 tests`, `FAILED (failures=1)`): `AssertionError: Lists differ: ['LICENSE', 'LICENSE-gflow-cli'] != ['LICENSE']` in `test_install_agy_ide_stage_install_update_refusal_and_uninstall`.
  - GREEN: pending Task 2 and Task 3 (RED-only task).
- Root cause (bugfix only): none

## Task 2

### Decisions made
- Used `git -C /home/ngosi/projects/scene-flow-film-studio rm -r` for the five listed upstream paths exactly as required by item 1 of `prompt.md` (`rm -rf` outside the command working directory is also blocked by the safety hook). Did not run any other git write command (`commit`, `add`, `reset`, or `stash`).
- Left manifest `version` and `description` changes in `package.json` for Task 3 so Task 2 scopes strictly to upstream removal, MCP configs, installer allowlist, and `package.json` `keywords`/`files`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- Kept `"veo"` in `package.json` `keywords` because nov.ai hosts Veo models and the spec asked only to remove the legacy keyword and add `novai`.

### Follow-ups for human
- none

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/agent-and-install-test.py` -> exit code 1 (`Ran 2 tests`, `FAILED (failures=1)`): `AssertionError: Lists differ: ['LICENSE', 'LICENSE-gflow-cli'] != ['LICENSE']`.
  - RED: `python3 tests/spec-check.py` -> exit code 1 with 5 `BAD` checks (`mcp_config.json`, `.mcp.json`, `.mcp.json` auth fields, `skills set`, and 220 legacy-string matches).
  - GREEN: `python3 tests/agent-and-install-test.py` -> exit code 0 (`Ran 2 tests in 0.738s`, `OK`).
  - PARTIAL GREEN: `python3 tests/spec-check.py` -> MCP config checks (`mcp_config.json`, `.mcp.json`, auth fields), `skills set == ['film-studio']`, and `package.json` `files` checks all `OK`; only 15 legacy-string matches remain in manifests, `THIRD_PARTY_NOTICES.md`, and `AGENTS.md` (resolved in Task 3).
- Root cause (bugfix only): none

## Task 3

### Decisions made
- Also updated the top-level marketplace `description` field in `.claude-plugin/marketplace.json` to replace `Google Flow` with `nov.ai`, keeping the repository free of stale Google Flow metadata outside `docs/plans/`.

### Spec deviations
- none

### Tradeoffs accepted
- none

### Assumptions
- none

### Follow-ups for human
- Human licensing review for removal of `LICENSE-gflow-cli`, as noted in `DESIGN.md` Risks.

### Test evidence
- RED -> GREEN:
  - RED: `python3 tests/spec-check.py` -> exit code 1 with 1 remaining `BAD` check: `no tracked file outside docs/plans/ contains gflow (15 match(es), rc=0)`.
  - GREEN: `python3 tests/spec-check.py` -> exit code 0 (all 82 checks `OK`, 0 `BAD`).
- Root cause (bugfix only): none
