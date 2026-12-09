<!-- refract-shared-version: 4.1.5 -->

# Phase 5 Journal: Dialogue fidelity, multilingual units, and voiceover lip policy

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/stage2-4-hardening/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 6ef90cd6-29fc-4be2-9388-a49cbb9a91d7
- Review Job: 7cec0996-7d72-4b37-bcf8-2e50dd263906
- Started: 2026-12-09T09:03:33.261Z
- Finished: 2026-12-09T09:20:00Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase 5 / Started 2026-12-09T09:03:33.261Z / Finished 2026-12-09T09:20:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Dialogue rows now consume `script.md` lines in order with speaker, wording, and density checks in speech units, `speech_units` supports Thai, Lao, Khmer, and Myanmar, and the docs state the voiceover lip policy.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | Script parser, ordered consumption, `count_speech_units`, `speech_units`, new density text |
| Modified | tests/compile-test.py | 33 new tests in `DialogueFidelityTest`, 6 fixture updates, `NO_DIALOGUE_SCRIPT` |
| Modified | skills/film-studio/references/directorial-vision.md | D1 voiceover rule |
| Modified | skills/film-studio/references/cinematic-language.md | Speech units, Pellegrino basis, `speech_units`, ordered consumption |
| Modified | skills/film-studio/references/assembly-and-review.md | D1 QA rule |
| Modified | skills/film-studio/SKILL.md | D1 rule, QA text, Stage 0 voice language |
| Modified | agents/script-breakdown.md | D1 rule, speech units, `Name` rule |
| Modified | agents/cinematographer.md | Speech units, `speech_units`, ordered consumption |
| Modified | agents/qa-reviewer.md | D1 QA check |
| Modified | commands/new.md | Stage 0 voice language |
| Modified | docs/plans/stage2-4-hardening/phase-05/notes.md | Task 1 to 3 blocks and final checks |
| Modified | docs/plans/stage2-4-hardening/phase-05/journal.md | META and this response |
## NOTES
- phase-05/notes.md  (## Task 1, ## Task 2, ## Task 3, ## Final checks)
- Fresh checks: spec-check exit 0 with 83 OK and 0 BAD. compile-test `Ran 170 tests`, OK. clip-check-test `Ran 11 tests`, OK. agent-and-install-test `Ran 2 tests`, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: use cases 1 to 5 and the Reviewer Checklist have passing tests, the docs state D1, D3, and D10 with the Pellegrino citation, and 4 valid fixtures compile byte-identical to the base.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 5 fix 1 / Started 2026-12-09T09:30:00Z / Finished 2026-12-09T09:50:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 1 makes `speech_units: null` mean absent, removes the float overflow and the regex backtracking, parses bracket names longest first, reports the missing script before blank words, reads a BOM, hardens the test helper, and fixes 2 doc lines.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | `null` speech_units, exact density compare with `Decimal` text, new script line parser, missing-script order, `utf-8-sig` |
| Modified | tests/compile-test.py | 13 new tests, `None` removed from the bad-type list, `_run` requires `build/requests.json`, 2 tests use `--check-only` guards |
| Modified | skills/film-studio/references/cinematic-language.md | Speaker bullet states the D1 rule for `voiceover_post` |
| Modified | agents/cinematographer.md | `silent_strip` skips consumption, partly consumed line is an error in other modes |
| Modified | docs/plans/stage2-4-hardening/phase-05/notes.md | `## Fix 1` block |
| Modified | docs/plans/stage2-4-hardening/phase-05/journal.md | This response |
## NOTES
- phase-05/notes.md  (## Fix 1, ## Fix 1 final checks)
- Fresh checks: spec-check exit 0 with 83 OK and 0 BAD. compile-test `Ran 183 tests`, OK. clip-check-test `Ran 11 tests`, OK. agent-and-install-test `Ran 2 tests`, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: each code item has a RED test and a GREEN result, the 2 doc items are done, and all 4 checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 5 fix 2 / Started 2026-12-09T09:20:00Z / Finished 2026-12-09T09:45:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 2 bounds `speech_units` to 1 to 1000, compares density with exact `Fraction` arithmetic so a huge `duration` no longer overflows, and ignores padded cast names in the script line parser.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | `MAX_SPEECH_UNITS_PER_ROW`, new `speech_units` error text, `Fraction` density compare, `_script_names` keeps stripped names only |
| Modified | tests/compile-test.py | 4 new tests, 1 test replaced, error text updated |
| Modified | skills/film-studio/references/cinematic-language.md | `speech_units` rule is an integer from 1 to 1000 |
| Modified | agents/cinematographer.md | `speech_units` rule is an integer from 1 to 1000 |
| Modified | docs/plans/stage2-4-hardening/phase-05/notes.md | `## Fix 2` block |
| Modified | docs/plans/stage2-4-hardening/phase-05/journal.md | This response |
## NOTES
- phase-05/notes.md  (## Fix 2, ## Fix 2 final checks)
- Fresh checks: spec-check exit 0 with 83 OK and 0 BAD. compile-test `Ran 187 tests`, OK. clip-check-test `Ran 11 tests`, OK. agent-and-install-test `Ran 2 tests`, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: each of the 3 items has a RED test and a GREEN result, the 2 doc lines are done, and all 4 checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

### Coordinator spec review

- Files: every changed path is in the Phase 5 file set. Checks at `e716c7c2830e94df81c84fda63cd51e713bae005`: spec-check 83 OK, 0 BAD; compile-test 170 tests OK; clip-check-test 11 OK; agent-and-install-test 2 OK.
- Acceptance: no doc in `skills/`, `agents/`, or `commands/` says that `voiceover_post` has no on-camera lip-sync. `cinematic-language.md` line 128 cites Pellegrino, Coupé, and Marsico 2011, Table 1.
- Spec finding S1: `speech_units: null` gives `field speech_units must be a positive integer`. Phases 2 to 4 set that `null` means absent for an optional field. Fix: treat `null` as absent in the type check and in the density count.


### Review 1: 7cec0996-7d72-4b37-bcf8-2e50dd263906 (gpt-6.2-sol)

# CODE QUALITY REVIEW

- Status: FAIL — Phase 5 does not meet the contract.
- Findings:

  **Blocking**

  1. [compile_film.py:1791](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1791) — An 8-second shot with `speech_units` set to the JSON integer `10^400` passes type validation but raises `OverflowError` in both compile modes. Compare the ceiling with exact integer arithmetic and format the C3 density error without converting the ratio to a float.
  2. [compile_film.py:835](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:835) — A non-dialogue line consisting of `Mara`, a long run of spaces, and `!` triggers cubic regex backtracking instead of being promptly ignored. Parse the header without overlapping whitespace matches.
  3. [compile_film.py:851](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:851) — With `Mara_coat.base_character` set to `Mara [Retired]`, the line `Mara [Retired]: Wait.` is assigned to `Mara` as a delivery annotation, and a matching `Mara_coat` row is rejected. Match the complete header against known cast and base names before interpreting a bracket suffix as metadata.
  4. [compile_film.py:926](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:926) — With no `script.md` and a dialogue row whose `words` is `"  "`, the compiler reports only the Phase 4 empty-words error. C3 requires the missing-script error for the first shot with any dialogue row. Check for a missing or blank script before skipping blank words, and keep the Phase 4 error.
  5. [compile_film.py:1752](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1752) and [compile_film.py:2102](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:2102) — A row with `"  Wait.  "` compiles as `"Wait."` in both the video prompt and voice request. The phase contract requires those outputs to keep the shot text as written. Use stripped or normalized copies for validation, matching, and counting, but emit the original `words`.
  6. [cinematic-language.md:120](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/cinematic-language.md:120) — “`voiceover_post` allows an off-screen speaker” reads as staging guidance and conflicts with D1 and the QA requirement to see the speaker visibly speak. State that the compiler does not enforce on-screen casting for `voiceover_post`, but D1 still requires staging the speaker on camera. This does not require tightening the Phase 4 validator.

  **Non-blocking**

  1. [compile_film.py:804](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:804) — A UTF-8 BOM immediately before a first-line `Mara: Wait.` hides that dialogue line from the parser. Read `script.md` with `utf-8-sig` and test a BOM-prefixed first dialogue line.
  2. [compile-test.py:6384](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:6384) — If a writing compile returns success but does not create `build/requests.json`, both the voiceover test and the NFD output test skip their payload assertions. Make the helper require `build/requests.json` after a successful writing compile and skip payload checks only for explicit `--check-only` runs.
  3. [cinematographer.md:26](/home/ngosi/projects/scene-flow-film-studio/agents/cinematographer.md:26) — “A line that no row consumes is a compile error” omits C1. A `silent_strip` project can retain `Mara: Wait.` for captions with no dialogue rows. State that `silent_strip` skips consumption and that a partly consumed line also fails in other modes.

- Scope checked: `compile_film.py`, `tests/compile-test.py`, all eight changed docs, and a stale-policy scan across `skills/`, `agents/`, and `commands/`. Read-only in-memory checks confirmed byte-identical prompts, requests, and hashes for four fixtures, plus normal `voiceover_post` output and `--bible-only` source isolation. The full suites were not run because they create files.

Coordinator decisions on Review 1:
- Blocking findings 1, 2, 3, 4, and 6: accepted.
- Blocking finding 5 rejected: the dialogue loop stripped outer whitespace from `words` before this plan. The Phase 5 invariant "keep the shot text as written" forbids NFC normalization and paraphrase in the prompt and the voice request. It does not ask for outer whitespace. Emitting `"  Wait.  "` inside the prompt quotes would make the prompt worse.
- Non-blocking findings 1, 2, and 3: accepted, because each fix is small.
- Spec finding S1 (`speech_units: null` means absent): fixed in the same job.

### Review 2: 0e7e660a-ea29-4646-8120-ab03f230799d (gpt-6.2-sol), after fix 1 a743073e-cecd-44f5-a5fa-93b680a34d01

# CODE QUALITY REVIEW

- Status: **FAIL**
- Findings:
  1. **Blocking — [compile_film.py:1810](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1810).** A shot with `duration` set to the JSON integer `10**400` now raises `OverflowError` instead of reporting that the duration is not allowed by the model. Compare `2 * spoken_units > 5 * dur` with integer arithmetic.
  2. **Blocking — [compile_film.py:1812](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1812).** Two matching dialogue rows in an 8-second shot, each with `speech_units` set to `9 * 10**4299`, are accepted individually but crash when the 4,301-digit sum is formatted. Format the count with `format(Decimal(spoken_units), "f")` and compute the rate to two decimal places with integer quotient and remainder so large counts neither crash nor lose precision.
  3. **Blocking — [compile_film.py:849](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:849).** With cast key `Mara` and `Mara_coat.base_character` set to `"Mara "`, `Mara : Wait.` is attributed to the padded name and rejects a valid `Mara` row. With only `base_character: "Harbor "`, the parser also accepts `Harbor : Wait.` even though the stripped name `Harbor` is not in the cast. Match only names that equal their stripped NFC form. Keep longest-first matching for names with brackets.
- Scope checked: `skills/film-studio/scripts/compile_film.py`, `tests/compile-test.py`, `skills/film-studio/references/cinematic-language.md`, and `agents/cinematographer.md`, against the Phase 5 contract. The other reported fixes hold, and the tail regex has no super-linear backtracking for a fixed cast. Read-only in-memory checks reproduced the findings and confirmed byte-identical prompts, requests JSON, and hashes for the canonical fixture. The file-writing suite was not run.

Coordinator decisions on Review 2:
- Findings 1 and 2 accepted. Root cause: `speech_units` and `duration` have no upper bound, and the density check uses float math and string conversion of unbounded integers. Decision: `speech_units` must be an integer from 1 to 1000, and the density check compares with exact rational arithmetic, so a huge `duration` cannot crash it. A dialogue row with more than 1000 syllables cannot fit any shot at 2.5 units per second.
- Finding 3 accepted: a cast key or `base_character` with outer whitespace does not act as a script `Name`.
- Decision: close fix 2 as local fixes with regression tests and no further re-review. Each fix is a local bound, comparison, or name filter. None concerns security, data loss, migration, or a public interface beyond the new `speech_units` field.

## Review Result

- Spec Status: PASS
- Quality Status: PASS_WITH_DEBT
- Implementation job `6ef90cd6-29fc-4be2-9388-a49cbb9a91d7` (claude-sonnet-5-5). Coordinator spec finding S1 (`speech_units: null` means absent) was fixed in fix 1.
- Review 1 `7cec0996-7d72-4b37-bcf8-2e50dd263906` (gpt-6.2-sol): FAIL with 6 blocking and 3 non-blocking findings. Blocking finding 5 (emit `words` with outer whitespace) was rejected, because the loop stripped outer whitespace before this plan and the invariant covers wording only. Fix 1 `a743073e-cecd-44f5-a5fa-93b680a34d01` fixed the other 8 findings and S1.
- Review 2 `0e7e660a-ea29-4646-8120-ab03f230799d` (gpt-6.2-sol): FAIL with 3 blocking findings: a huge `duration`, a huge `speech_units` sum, and padded cast names. Fix 2 `10bd4b6e-658d-4304-a9c0-ac8077e2d5b7` bounds `speech_units` to 1 to 1000, compares density with `Fraction`, and ignores padded names.
- Decision: close fix 2 as local fixes with regression tests and no third review. Each fix is a local bound, comparison, or name filter with RED and GREEN evidence. None concerns security, data loss, migration, or a public interface beyond the new `speech_units` field.
- Coordinator decisions C1 to C3 in `prompt.md`: `silent_strip` skips ordered consumption, the first consumption error stops further consumption errors, and the exact error texts.
- Debt (owner: user): age and format checks and prompt-facing prose stay English-only, per DESIGN.md D3.
- Fresh checks after the last fix, at `6641d3c24286c473df847f990abb55137e9c791e`:
  - `python3 tests/spec-check.py`: exit 0; OK  command yaml shots.md | OK  commands/run.md requires --max-vnd | OK  no tracked file outside docs/plans/ contains gflow | OK  no tracked file outside docs/plans/ matches cmsnt_[A-Za-z0-9]{8,} (83 OK lines, 0 BAD)
  - `python3 tests/compile-test.py`: exit 0; Ran 187 tests in 87.323s | OK
  - `python3 tests/clip-check-test.py`: exit 0; Ran 11 tests in 13.888s | OK
  - `python3 tests/agent-and-install-test.py`: exit 0; Ran 2 tests in 1.420s | OK

## Final Checkpoint

- Phase base ref: refs/plans/stage2-4-hardening/phase-05/base
- Phase implementation ref: refs/plans/stage2-4-hardening/phase-05/impl
- Plan commit ref: refs/plans/stage2-4-hardening/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
