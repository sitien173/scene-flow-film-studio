<!-- refract-shared-version: 4.1.4 -->

# Phase 6 Journal: Remove upstream content and switch MCP config to nov.ai

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/novai-integration/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 95bc96d8-bbf5-4377-bf2f-0f764f3489ce
- Review Job: 5aa98539-beb7-43be-be42-75df31dca683
- Started: 2026-12-08T18:37:18+07:00
- Finished: 2026-12-08T18:44:13+07:00

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 6 | Started: 2026-12-08T18:37:18+07:00 | Finished: 2026-12-08T18:44:13+07:00 | Plan dir: docs/plans/novai-integration
## SUMMARY
Removed all bundled upstream gflow-cli content, switched `.mcp.json` and `mcp_config.json` to the nov.ai MCP server using `NOVAI_API_KEY`, bumped all five manifests to version `0.2.0` with the shared nov.ai description, updated `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `install-agy-ide.py`, and tightened `tests/spec-check.py` and `tests/agent-and-install-test.py`.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| deleted | `skills/gflow-cli/SKILL.md` | Removed bundled upstream gflow-cli skill directory |
| deleted | `skills/video-production/SKILL.md` | Removed bundled upstream video-production skill directory |
| deleted | `skills/video-production/clip_qa.py` | Removed bundled upstream clip QA script |
| deleted | `skills/video-production/composition.md` | Removed bundled upstream reference doc |
| deleted | `skills/video-production/consistency.md` | Removed bundled upstream reference doc |
| deleted | `skills/video-production/failure-modes.md` | Removed bundled upstream reference doc |
| deleted | `skills/video-production/fixtures/README.md` | Removed bundled upstream fixture readme |
| deleted | `skills/video-production/tasks.json` | Removed bundled upstream tasks manifest |
| deleted | `LICENSE-gflow-cli` | Removed upstream MIT license file |
| deleted | `tests/check-bundled.sh` | Removed upstream checksum verification script |
| deleted | `tests/bundled.sha256` | Removed upstream checksum manifest |
| modified | `.mcp.json` | Switched to nov.ai HTTP MCP config with `Authorization: Bearer ${NOVAI_API_KEY}` and `bearer_token_env_var: "NOVAI_API_KEY"` |
| modified | `mcp_config.json` | Switched to Antigravity nov.ai `serverUrl` config with `Authorization: Bearer ${NOVAI_API_KEY}` |
| modified | `plugin.json` | Bumped version to `0.2.0` and updated description for nov.ai |
| modified | `.claude-plugin/plugin.json` | Bumped version to `0.2.0` and updated description for nov.ai |
| modified | `.claude-plugin/marketplace.json` | Bumped plugin entry version to `0.2.0`, set shared plugin description, and replaced Google Flow in top-level description with nov.ai |
| modified | `.codex-plugin/plugin.json` | Bumped version to `0.2.0`, updated description for nov.ai, kept `mcpServers: "./.mcp.json"` |
| modified | `package.json` | Bumped version to `0.2.0`, updated description, replaced `gflow` keyword with `novai`, removed `LICENSE-gflow-cli` from `files` |
| modified | `THIRD_PARTY_NOTICES.md` | Replaced upstream notices with statement that no third-party content is bundled and `LICENSE` (Apache License 2.0) covers all content |
| modified | `AGENTS.md` | Updated Overview, Repository Layout, Invariants, and Verification Checks for nov.ai and the four offline test scripts |
| modified | `install-agy-ide.py` | Removed `LICENSE-gflow-cli` from `ALLOWLIST` |
| modified | `tests/spec-check.py` | Set `EXPECTED_SKILLS = {"film-studio"}`, added exact nov.ai MCP config and auth-field checks, manifest description and `package.json` `files` checks, and tracked-file `git grep` hygiene checks for legacy name and `cmsnt_[A-Za-z0-9]{8,}` |
| modified | `tests/agent-and-install-test.py` | Dropped upstream paths and `LICENSE-gflow-cli` from staging assertions, asserted exact staged `mcp_config.json`, reworded comment to nov.ai tools |
| modified | `docs/plans/novai-integration/phase-06/notes.md` | Recorded Task 1, Task 2, and Task 3 decisions and RED->GREEN test evidence |
| modified | `docs/plans/novai-integration/phase-06/journal.md` | Filled phase META and appended `# EXTERNAL RESPONSE` |
## NOTES
- `docs/plans/novai-integration/phase-06/notes.md` (`## Task 1`, `## Task 2`, `## Task 3`)
- Fresh checks: `python3 tests/spec-check.py` (82 OK, 0 BAD, rc=0); `python3 tests/compile-test.py` (31 tests OK, rc=0); `python3 tests/clip-check-test.py` (11 tests OK, rc=0); `python3 tests/agent-and-install-test.py` (2 tests OK, rc=0); `! git grep -n -i gflow -- . ':!docs/plans'` (0 matches, rc=0); `python3 install-agy-ide.py --stage <tmpdir>` (rc=0); all 5 manifests version `0.2.0`.
## SPEC COMPLIANCE
- Meets Spec? YES: All 9 required end states and all Done When checks pass with behavioral RED->GREEN evidence and zero tracked `gflow` matches outside `docs/plans/`.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, tests/spec-check.py, line 116: The version check only tests that the 5 versions match each other. It does not pin `0.2.0`. The description check also tests only parity, not the exact string in the spec. Add `check(next(iter(ver_set)) == "0.2.0", ...)` and compare `desc_set` to the exact required description. This turns the Done When items into regression checks.
  - non-blocking, tests/spec-check.py, line 160: The `shutil.which("git")` skip logic appears in both `check_mcp` and `check_tracked_hygiene`. Extract one helper. This is minor duplication.
  - non-blocking, tests/spec-check.py, line 170: `git grep` scans tracked files only. A new, untracked file that holds a key would pass until it is staged. This matches the spec wording "tracked file", so no change is required.

**Facts**
- `.mcp.json` and `mcp_config.json` equal the exact objects in prompt.md items 2 and 3 and in spike.md section 1.
- Neither config holds a literal key. Both read the key from `${NOVAI_API_KEY}`.
- The spec-check legacy and key-pattern greps pass only when `git grep` returns rc 1 with empty output. An error such as rc 128 fails the check. The skip path runs only when git is missing or the directory is not a work tree. The checks cannot pass vacuously.
- The legacy token is built as `"g" + "flow"`, so `spec-check.py` itself does not match the grep.
- The AGENTS.md Verification Checks list matches the 4 required commands. All 4 test files exist.
- AGENTS.md no longer protects the deleted folders. The Invariants section matches item 7.
- `install-agy-ide.py` changes only by removing `LICENSE-gflow-cli` from `ALLOWLIST`. It still stages `skills`, `mcp_config.json`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `README.md`, and `plugin.json`.
- The updated installer test asserts that the staged skills equal `{"film-studio"}`, that `LICENSE` is the only license file, and that the staged `mcp_config.json` equals the exact object.
- My `git grep` for `video-production`, `check-bundled`, `bundled.sha256`, `clip_qa`, `LICENSE-`, `upstream`, and `ffroliva` found no reference to a deleted path. The only hits are the Apache URL and the word "upstream" in the QA docs, which are unrelated.
- All 5 manifests carry version `0.2.0` and the identical description. The `package.json` keyword is now `novai`. Every `files` entry exists, and a new check enforces this.
- The `.codex-plugin/plugin.json` `mcpServers` field is unchanged at `./.mcp.json`.
- `THIRD_PARTY_NOTICES.md` states that no third-party content is bundled and that `LICENSE` covers all content. It does not mention gflow.
- I ran `python3 tests/spec-check.py` and the grep-related checks passed. I did not rerun the other test files. The Coordinator reported them as passing.

**Specification**: The change meets the specification. Items 1 to 9 and all Done When criteria are satisfied. The Coordinator's fresh check results agree with this review.

- Scope checked: `git diff refs/plans/novai-integration/phase-06/base..HEAD` for `.mcp.json`, `mcp_config.json`, `plugin.json`, `.claude-plugin/*`, `.codex-plugin/plugin.json`, `package.json`, `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `install-agy-ide.py`, `tests/spec-check.py`, `tests/agent-and-install-test.py`, and the deletions under `skills/`, `LICENSE-gflow-cli`, and `tests/`. I did not review the phase records.

Coordinator decision: no fix cycle. The version and description checks stay parity checks, because pinning 0.2.0 in spec-check would break every later version bump. The git skip-helper duplication and the tracked-only scope are accepted as debt, owner user.


## Review Result

- Spec Status: PASS
- Quality Status: PASS_WITH_DEBT
- Debt: spec-check git skip helper duplicated; key scan covers tracked files only (owner user)

## Final Checkpoint

- Phase base ref: refs/plans/novai-integration/phase-06/base
- Phase implementation ref: refs/plans/novai-integration/phase-06/impl
- Plan commit ref: refs/plans/novai-integration/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
