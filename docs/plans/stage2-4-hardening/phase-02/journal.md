<!-- refract-shared-version: 4.1.5 -->

# Phase 2 Journal: Bible preflight and canon validation

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/stage2-4-hardening/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: c858195c-759d-4930-b013-57628dc62f6c
- Review Job: 01403c9c-e2da-446a-a136-3961b6880d6c
- Started: 2026-12-09T05:57:52.436Z
- Finished: 2026-12-09T06:18:30Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase: 2
- Started: 2026-12-09T05:57:52.436Z
- Finished: 2026-12-09T06:18:30Z
- Plan dir: docs/plans/stage2-4-hardening

## SUMMARY
Implemented `--bible-only` preflight validation, single-path JSON error handling, strict `audio_mode` and `bible.json` type checks, expanded prose/adult-descriptor/voice-parity/optional-voice-enum validation, Stage 2/3 documentation updates, and regression tests covering Phase 2 use cases 1 to 7.

## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/compile_film.py` | Added `--bible-only` (mutually exclusive with `--check-only`), `_load_json_object` and writing-path JSON/UTF-8 error handling, missing `audio_mode` rejection, strict `validate_bible` type checks with pre-shot-loop abort, `letterbox`/`letterboxed` in `FORMAT_TRAP_RE`, cast/prop format and age prose checks, D2 `ADULT_DESCRIPTOR_RE`, `base_character` `voice_id`/`voice_descriptor` parity, and `validate_bible` `voice_id` membership with empty `voice_options` support. |
| Modified | `tests/compile-test.py` | Added 7 tests covering `--bible-only` no-write/no-lock/no-`gate_state` behavior, malformed/non-UTF-8/non-object JSON and missing `audio_mode`, all bible field type checks and `null` optional strings, `letterbox` and cast/prop prose checks, D2 adult descriptor whole-word checks and `base_character` voice parity, `voice_id` membership with empty enum options, and `directorial-vision.md` banned tokens plus `agents/director.md` `--bible-only` ending. |
| Modified | `agents/director.md` | Added `letterbox`/`letterboxed`, English bible prose rule, D2 adult descriptor rule, and final `## Verification` section ending with `python3 skills/film-studio/scripts/compile_film.py <film> --bible-only`. |
| Modified | `agents/script-breakdown.md` | Replaced adult gender wording on lines 14 and 21 with the D2 adult descriptor rule and `a non-binary adult` example. |
| Modified | `commands/direct.md` | Added `compile_film.py <film> --bible-only` preflight before sign-off and Gate 2 approval. |
| Modified | `commands/design.md` | Required `compile_film.py <film> --bible-only` exit 0 before the first paid plate and after recording plates and voice settings in `bible.json`. |
| Modified | `skills/film-studio/SKILL.md` | Required `--bible-only` in Stage 2 before Gate 2 and in Stage 3 before paid plates and after `bible.json` updates; replaced "adult gender nouns" with D2 adult descriptor rule. |
| Modified | `skills/film-studio/references/directorial-vision.md` | Added `letterboxed` to the banned-tokens table column, replaced line 60 with D2 adult descriptor wording, and stated bible prose stays in English. |
| Modified | `skills/film-studio/references/world-and-cast.md` | Updated Section 1 and Section 2 with `--bible-only` preflight, D2 adult descriptor and `a non-binary adult` example, checked cast/prop fields, `base_character` voice parity rejection, empty `voice_options` rule, and English-only prose rule. |
| Modified | `docs/plans/stage2-4-hardening/phase-02/notes.md` | Recorded decisions, assumptions, and RED to GREEN evidence for Tasks 1, 2, and 3. |
| Modified | `docs/plans/stage2-4-hardening/phase-02/journal.md` | Updated META finish timestamp and appended Phase 2 `# EXTERNAL RESPONSE`. |

## NOTES
- `phase-02/notes.md` (`## Task 1`, `## Task 2`, `## Task 3`)
- Fresh verification runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0 (`83 OK`, `0 BAD`)
  - `python3 tests/compile-test.py`: exit 0 (`Ran 47 tests`, `OK`)
  - `python3 tests/clip-check-test.py`: exit 0 (`Ran 11 tests`, `OK`)
  - `python3 tests/agent-and-install-test.py`: exit 0 (`Ran 2 tests`, `OK`)

## SPEC COMPLIANCE
- Meets Spec? YES: All Phase 2 tasks, use cases 1 to 7, invariants, RED to GREEN checks, and all 4 repository verification suites pass.

## CLARIFICATIONS NEEDED
None

## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 2 (Fix 1)
- Started: not recorded
- Finished: 2026-12-09T06:31:00Z
- Plan dir: docs/plans/stage2-4-hardening

## SUMMARY
Fixed the 4 blocking review findings: strict JSON loading with file-named decoder errors in every mode, one shared `production.json` read path inside the lock, per-cast-key voice error dedup, and field paths in non-object entry errors.

## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/compile_film.py` | `_load_json_object` rejects `NaN`, `Infinity`, `-Infinity` and converts decoder `ValueError` to `CompileFailure`. The writing path reads `production.json` through it inside the lock. Missing voice errors dedupe per cast key. Non-object entry errors carry `bible.<field>['<key>']`. |
| Modified | `tests/compile-test.py` | Added 2 tests, extended the non-object and type-error tests, and moved the lock-held probe from `gate_state.load_prod` to `compile_film._load_json_object`. |
| Modified | `docs/plans/stage2-4-hardening/phase-02/notes.md` | Appended `## Fix 1` with RED and GREEN evidence. |
| Modified | `docs/plans/stage2-4-hardening/phase-02/journal.md` | Appended this response. |

## NOTES
- phase-02/notes.md  (## Fix 1)
- Fresh runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD
  - `python3 tests/compile-test.py`: exit 0, `Ran 49 tests`, `OK`
  - `python3 tests/clip-check-test.py`: exit 0, `Ran 11 tests`, `OK`
  - `python3 tests/agent-and-install-test.py`: exit 0, `Ran 2 tests`, `OK`

## SPEC COMPLIANCE
- Meets Spec? YES: all 4 findings have a RED to GREEN regression test and all 4 checks pass.

## CLARIFICATIONS NEEDED
None

## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase: 2 (Fix 2)
- Started: not recorded
- Finished: 2026-12-09T07:00:00Z
- Plan dir: docs/plans/stage2-4-hardening

## SUMMARY
Fixed the 2 blocking findings: `RecursionError` from deeply nested JSON now gives a file-named `CompileFailure`, and `base_character` grouping uses the exact string with a cast key fallback only for a missing or `null` field.

## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | `skills/film-studio/scripts/compile_film.py` | `_load_json_object` catches `RecursionError` and reports `<file> is not valid JSON: nesting is too deep`. `validate_bible` uses the exact `base_character` string as the group key. |
| Modified | `tests/compile-test.py` | Added `test_compile_film_deeply_nested_json_reports_file_without_traceback` and `test_compile_film_base_character_group_key_is_exact_string`. |
| Modified | `docs/plans/stage2-4-hardening/phase-02/notes.md` | Appended `## Fix 2` with RED and GREEN evidence. |
| Modified | `docs/plans/stage2-4-hardening/phase-02/journal.md` | Appended this response. |

## NOTES
- phase-02/notes.md  (## Fix 2)
- Fresh runs from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD
  - `python3 tests/compile-test.py`: exit 0, `Ran 51 tests`, `OK`
  - `python3 tests/clip-check-test.py`: exit 0, `Ran 11 tests`, `OK`
  - `python3 tests/agent-and-install-test.py`: exit 0, `Ran 2 tests`, `OK`
- The nesting test uses 1000000 `[` characters. 30000 does not raise `RecursionError` on Python 3.14.4.

## SPEC COMPLIANCE
- Meets Spec? YES: both findings have a RED to GREEN regression test and all 4 checks pass.

## CLARIFICATIONS NEEDED
None

## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

### Review 1: 01403c9c-e2da-446a-a136-3961b6880d6c (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 4 blocking findings. See severity, path, line, and fix below.
- Scope checked: `refs/plans/stage2-4-hardening/phase-02/base..HEAD`; the nine assigned agent, command, skill, reference, compiler, and test files. Reviewed against `DESIGN.md`, `PLAN.md` Phase 2, `phase-02/prompt.md`, and `AGENTS.md`.

## Blocking findings

1. **Medium — Malformed JSON can pass preflight, and decoder failures can escape as tracebacks.** [compile_film.py:505](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:505) accepts `NaN`, which is not valid JSON. A preflight probe with `NaN` in `bible.json` exited 0. The loader also lets the decoder’s `ValueError` for an oversized integer escape `main()`. **Fix:** Reject non-JSON constants and convert decoder limit errors to file-specific `CompileFailure`s. Apply the same decoding rules to writing-mode `production.json` without moving the read outside the lock.
2. **Low — The writing compile gives the wrong diagnostic for non-object `production.json`.** [compile_film.py:904](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:904) reports an unsupported schema version for `[]`. Both read-only modes correctly report `production.json must contain a JSON object`. **Fix:** Make the locked writing path distinguish a non-object document from an object with an invalid `schema_version`. Extend the non-object regression test to cover writing mode.
3. **Low — Missing `voice_id` is reported once per dialogue row, not once per cast entry.** [compile_film.py:1142](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1142) emitted three identical errors for one speaker with three rows. The current exactly-once test counts enum membership errors, not missing IDs. **Fix:** Deduplicate missing-ID errors by cast key across the compile. Add a test with the same speaker in multiple rows and shots.
4. **Low — Non-object entry errors omit the containing field.** [compile_film.py:618](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:618), [670](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:670), [685](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:685), and [727](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:727) name the entry but not its field path. **Fix:** Include paths such as `bible.locations['workshop']` in these diagnostics and assert them in the type-error tests.

## Verification

The Coordinator reported all four checks passing at HEAD: 83 spec checks, 47 compiler tests, 11 clip tests, and 2 agent/install tests. Targeted in-memory `python3 -B` probes confirmed findings 1–3 without writing files. The preflight’s read-only behavior, whole-word adult descriptors, banned-token table, and director verification command meet the requirements, but the change does not meet the full Phase 2 specification.


### Review 2: bbf5e0ca-4eb1-4cf3-bb84-a4f5d6b887c2 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 2 medium-severity blocking findings. The shared JSON loader leaks a decoder traceback, and `base_character` normalization changes which cast entries must match.
- Scope checked: `refs/plans/stage2-4-hardening/phase-02/base..HEAD`, limited to the nine assigned agent, command, skill, reference, compiler, and test files. Reviewed against the Phase 2 prompt, design, plan, and project rules.

## Blocking findings

1. **Medium — Deeply nested malformed JSON produces a traceback in all three modes.** [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:509) catches `ValueError` but not the `RecursionError` raised by the JSON decoder. A malformed `production.json` with 30,000 nested array openings reproduced this on Python 3.12 in `--bible-only`, `--check-only`, and writing mode. All three exited 1 without a `COMPILE ERROR`. **Fix:** Catch decoder `RecursionError` in `_load_json_object`, report it as a file-specific `CompileFailure`, and add a regression case across all three modes.

2. **Medium — `base_character` normalization changes existing face parity and bypasses new voice parity.** [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:783) uses `base_raw.strip() or cast_key`. Two entries with the same explicit empty `base_character` now fall into different groups. A targeted validator probe confirmed that different `face_prompt` and `voice_id` values pass. The old face check grouped explicit strings by their exact value. **Fix:** Preserve explicit `base_character` strings as group keys. Fall back to the cast key only when the field is missing or `null`. Add regression cases for shared empty strings and distinct strings that differ only in surrounding whitespace.

## Verification

The four original findings are fixed as reported: nonstandard JSON constants and decoder `ValueError` are handled, non-object `production.json` gets the correct diagnostic in writing mode, missing voice fields are reported once per cast key, and non-object bible entries name their field paths.

The updated [lock test](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:3190) still verifies the production lock at both the `production.json` read and the save. It requires both probes in order and checks that the lock is released afterward. The preflight path reads only the three specified JSON files, takes no lock, writes nothing, and does not check plate existence. The whole-word descriptor and documentation checks also meet the requirements.

All four verification checks passed in the Coordinator’s HEAD runs. I did not rerun the suites. The phase does not meet the specification until the two blockers above are fixed.

## Review Result

- Spec Status: PASS
- Quality Status: PASS
- Review 1 `01403c9c-e2da-446a-a136-3961b6880d6c` (gpt-6.2-sol): FAIL with 4 findings. Fix 1 `b152a2b3-ca4e-457e-a99c-24e35d97b752` (claude-sonnet-5-5, after transient failure of `0a71c8d7-88d6-4e60-9a16-a49977493462`) fixed all 4.
- Review 2 `bbf5e0ca-4eb1-4cf3-bb84-a4f5d6b887c2` (gpt-6.2-sol): FAIL with 2 findings. Fix 2 `c17ccdee-526b-476f-9b32-9c93ee0e79e5` (claude-sonnet-5-5) fixed both.
- Decision: close the Fix 2 findings without a third review. Both are local logic fixes with regression tests. Neither concerns security, data loss, migration, concurrency, authentication, or a public interface. The `base_character` fix restores the grouping semantics of the plan base.
- Decision: keep the reviewer's `base_character` rule (exact string, cast key only when missing or null) instead of a new error for an empty string, because it keeps the existing bible contract.
- Deferred to Phase 4: invalid UTF-8 in `script.md` gives a traceback in `--check-only` and the writing compile. This is pre-existing behavior outside the Phase 2 JSON scope.
- Fresh checks after the last fix:
  - `python3 tests/spec-check.py`: exit 0; OK  command yaml shots.md | OK  commands/run.md requires --max-vnd | OK  no tracked file outside docs/plans/ contains gflow | OK  no tracked file outside docs/plans/ matches cmsnt_[A-Za-z0-9]{8,} (83 OK lines, 0 BAD)
  - `python3 tests/compile-test.py`: exit 0; Ran 51 tests in 115.073s | OK
  - `python3 tests/clip-check-test.py`: exit 0; Ran 11 tests in 51.315s | OK
  - `python3 tests/agent-and-install-test.py`: exit 0; Ran 2 tests in 5.275s | OK
- Debt: none

## Final Checkpoint

- Phase base ref: refs/plans/stage2-4-hardening/phase-02/base
- Phase implementation ref: refs/plans/stage2-4-hardening/phase-02/impl
- Plan commit ref: refs/plans/stage2-4-hardening/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
