# Phase 1 Journal: Harness config syntax and real nov.ai schema sample

## META

- Plan: docs/plans/novai-integration/PLAN.md
- Implementation Profile: n/a (inline)
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: n/a (inline)
- Review Job: f062c70f-e423-4bb3-942f-2ab28c4a61dd
- Started: 2026-12-08T09:45:19Z
- Finished: 2026-12-08T09:48:45.789Z

## Implementation Response

# EXTERNAL RESPONSE
- STATUS: TASK_COMPLETE
- FILES MODIFIED: docs/plans/novai-integration/spike.md, tests/fixtures/novai/get_model_video.json, tests/fixtures/novai/get_model_video_no_duration.json, tests/fixtures/novai/get_model_image.json, tests/fixtures/novai/get_model_audio.json, tests/fixtures/novai/list_models.json
- NEXT: TASK_COMPLETE

## Quality Review

# CODE QUALITY REVIEW
- Status: PASS_WITH_DEBT
- Findings:
  - non-blocking, docs/plans/novai-integration/spike.md, section 1 Decision (Claude Code row and shared `.mcp.json`): The shared file puts `"type": "http"` and `bearer_token_env_var` in one entry. The tests only show that `claude mcp get` parses it and that Codex reads `bearer_token_env_var`. They do not show that a live request sends the header. The Not verified list covers live connections, so this is acceptable. Fix: in Phase 2, add a test that parses `.mcp.json` and asserts that both keys exist.
  - non-blocking, docs/plans/novai-integration/spike.md, section 2 mapping table, `first_frame` row: `google-veo-3.1` has `image_urls` with `multiple: true`, `required: false`, and no `image_mode`. The rule gives `first_frame` False, so every image-to-video shot fails on that model. The spike does not say whether this is intended. Fix: add one line to section 2 that states the outcome is intended and fail-closed, or add a rule for it.
  - non-blocking, docs/plans/novai-integration/spike.md, section 4: The MCP `get_model` equivalence and the 5 tool input schemas are unverified. The Coordinator recorded both as user-owned debt, and the spike marks them unverified. No fix is needed in this phase. Keep the debt visible in Phase 2 handover.
  - non-blocking, docs/plans/novai-integration/PLAN.md, line 61: The new grep matches only `cmsnt_` followed by 8 or more alphanumeric characters. The PLAN check passes, but a shorter key would pass the scan. This is low risk. I ran a broader scan for tokens, `sk-`, JWT-shaped strings, emails, account fields, and URLs with query strings. It found nothing in the fixtures or the spike.
- Scope checked: `git diff refs/plans/novai-integration/phase-01/base..HEAD`: `docs/plans/novai-integration/spike.md`, `docs/plans/novai-integration/PLAN.md`, `docs/plans/novai-integration/phase-01/{journal,notes,prompt}.md`, `tests/fixtures/novai/*.json` (5 files)

**Facts**
- All 5 fixtures load as JSON. None has a `combinations` key, which matches the spike text.
- The fixtures contain no key, balance, or account identifier. The grep for `cmsnt`, `balance`, and email patterns found nothing in the fixtures, the spike, or the phase-01 records.
- The section 2 mapping matches the fixture params:

| Fixture | Mapping outcome |
|---|---|
| `seedance-2.5-3` | `duration` enum 4 to 15. `aspect_ratio` values without `auto`. `image_param` is `image_urls` with max 30. `first_frame` is true through `image_mode`. |
| `google-veo-3.1` | No `duration`, so `COMPILE ERROR`. This works for the fail-closed test. |
| `nano-banana-2.1` | `image_param` is `reference_image_urls` with max 20. |
| `tts` | Has `voice` and `text`. It has no video constraints. |

- Section 3 marks the MCP schemas as unverified and lists the REST equivalents.
- Each config claim in section 1 has a cited source or test result. The Pi harness and live connections are marked unverified.
- `git status` shows only `.handover.md` as modified. It is not part of the reviewed range.
- I did not re-run the Coordinator's checks. I ran only the fixture inspection and the scans above.

**Spec conformance**
- The change meets the Phase 1 acceptance criteria, with the known gap on MCP tool schemas.
- The gap is recorded as user-owned debt.

Coordinator decision: finding 2 fixed by one line in spike.md section 2 (documentation, closed without re-review). Finding 1 carried to Phase 6 as a test requirement. Findings 3 and 4 accepted as debt.

## Review Result

- Spec Status: PASS_WITH_DEBT
- Quality Status: PASS_WITH_DEBT
- Debt: MCP get_model equivalence and tools/list input schemas unverified (owner user); live authenticated connection per harness unverified (owner user)

## Final Checkpoint

- Phase base ref: refs/plans/novai-integration/phase-01/base
- Phase implementation ref: refs/plans/novai-integration/phase-01/impl
- Plan commit ref: pending
- State checkpoint: temporary commit
