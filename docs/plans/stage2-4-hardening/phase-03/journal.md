<!-- refract-shared-version: 4.1.5 -->

# Phase 3 Journal: Prompt assembly and staging

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/stage2-4-hardening/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 1ab13a7b-ce84-4336-83c9-cae28431dc50
- Review Job: 2790d592-577d-4d56-b434-30c585798b06
- Started: 2026-12-09T06:43:11.657Z
- Finished: 2026-12-09T06:56:05Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase 3 / Started 2026-12-09T06:43:11.657Z / Finished 2026-12-09T06:56:05Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Compiled prompts now carry a separate start-frame prompt, a cast-matched axis phrase, an eyeline phrase, and no empty optics sentence, while setups, scenes, and light journeys are validated and the docs and fixtures use people-free geometry.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modify | skills/film-studio/scripts/compile_film.py | Added `matches_axis_owner`, start-frame prompt, axis and eyeline phrases, setup and scene validation, light-journey check, optics handling |
| Modify | tests/compile-test.py | Added `PromptStagingTest` with 18 tests, people-free fixture geometry, updated one old start-prompt assertion |
| Modify | skills/film-studio/references/cinematic-language.md | Added setup schema, axis, eyeline, light-journey, start-frame rules, D2 wording |
| Modify | skills/film-studio/references/world-and-cast.md | People-free geometry rule and example |
| Modify | skills/film-studio/references/directorial-vision.md | Geometry is people-free |
| Modify | agents/cinematographer.md | All setup fields, beat table, same-setup cut table |
| Modify | agents/director.md | People-free geometry rule |
| Modify | commands/shots.md | Step 3 presents both tables at Gate 3 |
| Modify | docs/plans/stage2-4-hardening/phase-03/notes.md | Task 1 to 3 blocks and final verification |
| Modify | docs/plans/stage2-4-hardening/phase-03/journal.md | Finished time and this response |
## NOTES
- phase-03/notes.md  (## Task 1, ## Task 2, ## Task 3, ## Final verification)
- Fresh checks: `python3 tests/spec-check.py` exit 0, 83 OK, 0 BAD. `python3 tests/compile-test.py` Ran 69 tests, OK. `python3 tests/clip-check-test.py` Ran 11 tests, OK. `python3 tests/agent-and-install-test.py` Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 3 / Started 2026-12-09T06:58:00Z / Finished 2026-12-09T07:15:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 1 rejects `null` and non-string `start_state` and `action` values, limits the light-journey check to light nouns that are the subject of the travel verb, treats `null` `plate_key` as absent, and adds the `ka02` start-frame hash test.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modify | skills/film-studio/scripts/compile_film.py | Added `_shot_text`, rewrote `LIGHT_JOURNEY_RE`, `plate_key` null read |
| Modify | tests/compile-test.py | 3 new tests and 2 extended light-journey case lists in `PromptStagingTest` |
| Modify | skills/film-studio/references/cinematic-language.md | Light journey rule text matches the new regex |
| Modify | docs/plans/stage2-4-hardening/phase-03/notes.md | Appended `## Fix 1` |
| Modify | docs/plans/stage2-4-hardening/phase-03/journal.md | Appended this response |
## NOTES
- phase-03/notes.md  (## Fix 1)
- Fresh checks: `python3 tests/spec-check.py` exit 0, 83 OK, 0 BAD. `python3 tests/compile-test.py` Ran 72 tests, OK. `python3 tests/clip-check-test.py` Ran 11 tests, OK. `python3 tests/agent-and-install-test.py` Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 3 / Started 2026-12-09T07:20:00Z / Finished 2026-12-09T07:45:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 2 replaces the light-journey regex with `_light_journey_match`, so `In the light of dawn Mara rises` passes and `The light is moving across the bench` fails, and the docs state that the check is narrow.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modify | skills/film-studio/scripts/compile_film.py | Removed `LIGHT_JOURNEY_RE` and its helper constants, added `_light_journey_match` and 3 small helpers, new light constants |
| Modify | tests/compile-test.py | Shared 21-row light table, `test_light_journey_match_unit`, compile table test uses the shared lists |
| Modify | skills/film-studio/references/cinematic-language.md | Light journey rule states narrow check, no check after a preposition, 2 failing and 2 passing examples |
| Modify | docs/plans/stage2-4-hardening/phase-03/notes.md | Appended `## Fix 2` |
| Modify | docs/plans/stage2-4-hardening/phase-03/journal.md | Appended this response |
## NOTES
- phase-03/notes.md  (## Fix 2)
- Fresh checks: `python3 tests/spec-check.py` exit 0, 83 OK, 0 BAD. `python3 tests/compile-test.py` Ran 73 tests, OK. `python3 tests/clip-check-test.py` Ran 11 tests, OK. `python3 tests/agent-and-install-test.py` Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

### Review 1: 2790d592-577d-4d56-b434-30c585798b06 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings:
  - **High, blocking** — [compile_film.py:1181](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1181): A `composited_i2v` shot with `"start_state": null` compiles and emits `Start state: None.` Validate the raw value as a non-empty string before assembling either prompt. Add regression cases for `null` and other non-string values.
  - **Medium, blocking** — [compile_film.py:29](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:29): The light-journey check rejects ordinary actor motion. `From the shadows Mara rises` fails because the regex matches `shadows Mara rises`. Distinguish a light noun acting as the subject from one in a location phrase, and add this case to the passing tests for both `action` and `start_state`.
  - **Medium, blocking** — [compile_film.py:611](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:611) and [compile_film.py:630](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:630): `--bible-only` accepts explicit `null` for `eyeline`, `plate_key`, and `optics`, although the Phase 3 contract permits omission but requires strings when present. Treat missing keys as optional and report present non-strings as setup field type errors before the shot loop.
- Scope checked: `refs/plans/stage2-4-hardening/phase-03/base..HEAD`, limited to the eight assigned files. Checked against `DESIGN.md` D8, `PLAN.md` Phase 3, the full task statement in `phase-03/prompt.md`, and `AGENTS.md`.

**Non-blocking:** [tests/compile-test.py:4520](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:4520) checks that video-only edits leave `ka02_start` unchanged, but not that changing the staging changes its hash. Add a `start_state` edit and assert that the composited image hash changes while the independent `i2v` and `chain` start-frame metadata stay unchanged.

**Verification:** Three targeted, in-memory checks reproduced the three blocking findings without writing files. The Coordinator’s four checks passed at HEAD: `python3 tests/spec-check.py` (83 OK), `python3 tests/compile-test.py` (69 passed), `python3 tests/clip-check-test.py` (11 passed), and `python3 tests/agent-and-install-test.py` (2 passed). Phase 3 does not yet meet the specification.

Coordinator decision on finding 3: rejected. Phase 2 set the rule that an optional string field accepts a missing key, `null`, or a string. Setup fields follow the same rule. Fix 1 makes every shot-loop read of an optional setup field treat `null` as absent.


### Review 2: a1d7e4a4-802a-41e0-88c9-cbdde2cd63a0 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings:
  - **Medium, blocking** — [compile_film.py:32](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:32): `In the light of dawn Mara rises` is rejected in both `action` and `start_state`. The pattern consumes `Mara` as part of the light phrase and mistakes her movement for light travel. Exclude light nouns inside introductory location phrases from subject matching, and add a passing regression case for both fields.
  - **Medium, blocking** — [compile_film.py:31](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:31): `The light is moving across the bench` passes in both fields, even though `moving across` is a listed travel verb and `is` is within the three-word limit. Allow auxiliary verbs between a light subject and its travel verb, while preserving the clause and word limits. Add a rejection test for both fields.
- Scope checked: `refs/plans/stage2-4-hardening/phase-03/base..HEAD`, limited to `agents/{cinematographer,director}.md`, `commands/shots.md`, `skills/film-studio/references/{cinematic-language,directorial-vision,world-and-cast}.md`, `skills/film-studio/scripts/compile_film.py`, and `tests/compile-test.py`.

**Non-blocking suggestion:** [cinematic-language.md:40](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/cinematic-language.md:40) should distinguish the field validation done by `--bible-only` from the scene and plate reference checks done when compiling shots.

**Verification:** The `null` `start_state` fix is in place, and `From the shadows Mara rises` now passes. A read-only `python3 -B -` probe ran six compiler cases: two passed and four reproduced the blockers above. The Coordinator reported all four verification checks passing at HEAD: 83 spec checks, 72 compiler tests, 11 clip-check tests, and 2 agent/install tests. Those results do not cover the reproduced cases, so Phase 3 does not yet meet the specification.

## Review Result

- Spec Status: PASS
- Quality Status: PASS_WITH_DEBT
- Review 1 `2790d592-577d-4d56-b434-30c585798b06` (gpt-6.2-sol): FAIL with 3 findings. Finding 3 (`null` for optional setup fields) was rejected by design: Phase 2 set that an optional string field accepts a missing key, `null`, or a string. Fix 1 `baf9dccf-1699-44bc-9a50-832565fe83ba` (claude-sonnet-5-5) fixed findings 1 and 2, made shot-loop reads treat `null` as absent, and added the start-frame hash test.
- Review 2 `a1d7e4a4-802a-41e0-88c9-cbdde2cd63a0` (gpt-6.2-sol): FAIL with 2 light-journey findings. Fix 2 `d7083a43-7393-47c5-b549-22dfa89f6099` (claude-sonnet-5-5) replaced the regex with `_light_journey_match` and a 21-row case table.
- Decision: close the Fix 2 findings without a third review. The fix is a local logic change with a regression table for each finding, and it concerns no security, data loss, migration, concurrency, authentication, or public interface.
- Debt (owner: user, editorial review at Gate 3): The light-journey check is a narrow pattern check. A prepositional phrase of 3 or more words between the light noun and the verb is not caught, for example "The sunlight from the high window sweeps across the bench". cinematic-language.md states this limit.
- Coordinator probe after Fix 2: `Moonlight is slowly creeping across the floor`, `Shadows sweep across the wall`, and `The beam of the torch travels across the ceiling` are rejected. `In the light Mara sweeps the floor` and `With the glow behind her Mara rises` pass.
- Fresh checks after the last fix:
  - `python3 tests/spec-check.py`: exit 0; OK  command yaml shots.md | OK  commands/run.md requires --max-vnd | OK  no tracked file outside docs/plans/ contains gflow | OK  no tracked file outside docs/plans/ matches cmsnt_[A-Za-z0-9]{8,} (83 OK lines, 0 BAD)
  - `python3 tests/compile-test.py`: exit 0; Ran 73 tests in 122.602s | OK
  - `python3 tests/clip-check-test.py`: exit 0; Ran 11 tests in 40.689s | OK
  - `python3 tests/agent-and-install-test.py`: exit 0; Ran 2 tests in 3.888s | OK
- Debt: none

## Final Checkpoint

- Phase base ref: refs/plans/stage2-4-hardening/phase-03/base
- Phase implementation ref: refs/plans/stage2-4-hardening/phase-03/impl
- Plan commit ref: refs/plans/stage2-4-hardening/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
