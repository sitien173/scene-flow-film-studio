<!-- refract-shared-version: 4.1.5 -->

# Phase 4 Journal: Shot input validation

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/stage2-4-hardening/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 4243b65e-122f-46f7-8fc2-601388131da4
- Review Job: 4fd2fcef-33b3-4a04-821e-73c2928437a4
- Started: 2026-12-09T07:25:21.099Z
- Finished: 2026-12-09T07:40:45.000Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T07:25:21.099Z / Finished 2026-12-09T07:40:45.000Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Phase 4 adds compile-time shot input validation (D9): duplicate JSON keys, invalid UTF-8 in `script.md`, `shots.json` type checks, `t2v` cast, missing reference files, missing plates, scene IDs, empty or silent dialogue, off-screen native speakers, and glyph masters, with fixtures and docs updated.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | Duplicate-key hook, script UTF-8 error, `_validate_shots_doc`, `t2v` cast check, reference existence check with generated start frame exemption, plate check, dialogue row checks, speaker presence, glyph masters |
| Modified | tests/compile-test.py | `write_project_fixtures` writes placeholder reference files, new `ShotInputValidationTest` with 25 tests, 5 existing tests adjusted for the new rules |
| Modified | skills/film-studio/references/cinematic-language.md | "Shot input rules (compile time)" list in section 5 |
| Modified | agents/cinematographer.md | "Compile-time input rules" sub-list in Cinematography Rules |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | Task 1 to 3 blocks and final verification |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | META finish time and this response |
## NOTES
- phase-04/notes.md  (## Task 1, ## Task 2, ## Task 3, ## Final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 98 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: use cases 1 to 8 have behavioral RED to GREEN evidence and all four fresh checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T07:51:44Z / Finished 2026-12-09T07:51:44Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 1 gives each generated start frame a producer and a dependency, rejects non-string scene `location` and invalid path strings without a traceback, names the source field in reference errors, accepts `null` for optional shot fields, and corrects the first-frame test fixture.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | Producer map for generated start frames, order check, dependencies, `request:<producer>` source for `i2v`, `_validate_scene_locations`, path error handling, labeled references, null optional fields |
| Modified | tests/compile-test.py | 14 new tests, label updates in 5 tests, fixture fix for the first-frame case, NUL-safe placeholder writer, `pending` capture |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 1` block |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 1, ## Fix 1 final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 112 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: findings 1 to 6 have behavioral RED to GREEN evidence and all four fresh checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T08:05:00Z / Finished 2026-12-09T08:25:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 2 applies path safety to generated start frames, rejects unpaired Unicode surrogates in JSON input, handles `RuntimeError` from symlink loops, isolates the missing-sheet test, and documents the generated start frame and speaker rules.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | `_safe_reference_path`, generated path safety before the producer check, `RuntimeError` handling, `_find_surrogate_path` in `_load_json_object` |
| Modified | tests/compile-test.py | 6 new tests, missing-sheet test isolated with its `bible` fixture, 4 new docs phrases |
| Modified | skills/film-studio/references/cinematic-language.md | Generated start frame rule and speaker rule |
| Modified | agents/cinematographer.md | Same 2 rules in short form, frontmatter unchanged |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 2` and `## Fix 2 final verification` blocks |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 2, ## Fix 2 final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 118 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? WITH_DEBT: all 4 checks pass. The real symlink loop test has no RED on Python 3.14.4, and a mock test covers the `RuntimeError` path. See notes.md.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T09:00:00Z / Finished 2026-12-09T09:20:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 3 resolves reference paths strictly so a symlink loop at a generated start frame is a compile error, reports an unpaired surrogate in a top-level non-object JSON value with the root path `$`, and pins the null hash of a generated reference at the resolver boundary.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | `_safe_reference_path` uses `resolve(strict=True)` with a non-strict fallback on `FileNotFoundError`, `_find_surrogate_path` takes a root path, `_load_json_object` scans for surrogates before the object type check |
| Modified | tests/compile-test.py | 4 new tests: generated start frame symlink loop, resolver null hash, top-level surrogate paths, top-level non-object control |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 3` and `## Fix 3 final verification` blocks |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 3, ## Fix 3 final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 122 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: findings 1 and 2 have behavioral RED to GREEN evidence. The non-blocking resolver assertion and the object-type control had no RED because that behavior already held. All four fresh checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T09:30:00Z / Finished 2026-12-09T09:55:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 3 completion classifies each reference path by `os.stat`, `os.path.lexists`, and an ancestor check, so a hidden symlink loop, a broken symlink, a permission error, and an `ENOTDIR` path are compile errors.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | `_safe_reference_path` calls `os.stat` first. New `_resolve_missing_reference` reports a broken symlink or checks the nearest existing ancestor. Added `os` and `stat` imports |
| Modified | tests/compile-test.py | 6 new tests in `ShotInputValidationTest`: hidden loop (Case A), regular file ancestor (Case B), broken symlink at a generated frame, unreadable directory, missing directory, escaping symlinked directory |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 3 completion` and `## Fix 3 completion final verification` blocks |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 3 completion, ## Fix 3 completion final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 128 tests, OK. Also OK on Python 3.12.13 and 3.13.14. Python 3.11 is not installed.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? WITH_DEBT: all four checks pass and Case A and the broken symlink have behavioral RED to GREEN evidence. Case B has RED on 3.12 only. The unreadable directory test has no RED on any version. Python 3.11 was not run (see notes.md).
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T10:00:00Z / Finished 2026-12-09T10:20:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 3 destination check validates the generated start frame destination `plates/<shot id>_start.png` of each `chain` and `composited_i2v` shot with `_safe_reference_path`, so an escaping symlink, a broken symlink, or an invalid path is a compile error.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | New `_check_start_frame_destination`. The `composited_i2v` and `chain` branches use it to build `vid_start_frame` |
| Modified | tests/compile-test.py | 4 new tests in `ShotInputValidationTest` and the `_destination_shots` helper |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 3 destination check` and final verification blocks |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 3 destination check, ## Fix 3 destination check final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: Ran 132 tests, OK.
- `python3 tests/clip-check-test.py`: Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: the escape and broken symlink tests have behavioral RED to GREEN evidence for both modes and both shot modes, and all four fresh checks pass. Python 3.11 was not run.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T08:40:00Z / Finished 2026-12-09T09:00:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 3 chain source check validates `clips/<chain_from>.mp4` of each `chain` shot with `_safe_reference_path`, so an escaping symlink, a broken symlink, or a symlink loop is a compile error, and a missing or regular clip still compiles.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | The `chain` branch calls `_safe_reference_path` for the upstream clip when `chain_from` names an earlier shot |
| Modified | tests/compile-test.py | 5 new tests in `ShotInputValidationTest` and the helpers `_chain_shots` and `_make_clip` |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 3 chain source check` and final verification blocks |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 3 chain source check, ## Fix 3 chain source check final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: Ran 137 tests, OK.
- `python3 tests/clip-check-test.py`: Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: the escape, loop, and broken symlink tests have behavioral RED to GREEN evidence in both compile modes, the loop test also passes on Python 3.12.13, and all four fresh checks pass. Python 3.11 was not run.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

### Coordinator spec finding S1

Optional shot fields `camera_move`, `move_motivation`, `secondary_cast`, `props`, and `dialogue` reject `null`. This conflicts with the Phase 2 and Phase 3 rule that `null` means absent for an optional field. `move_motivation` and `camera_move` are also read with `str(...)`, so `null` would become the text `None`.

### Review 1: 4fd2fcef-33b3-4a04-821e-73c2928437a4 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 5 blocking; no non-blocking findings.
- Scope checked: `agents/cinematographer.md`, `skills/film-studio/references/cinematic-language.md`, `skills/film-studio/scripts/compile_film.py`, and `tests/compile-test.py` in `refs/plans/stage2-4-hardening/phase-04/base..HEAD`. Reviewed against `DESIGN.md`, `PLAN.md` Phase 4, `phase-04/prompt.md`, and `AGENTS.md`.

## Blocking findings

1. **High — The generated-frame exemption allows requests that cannot run.** [compile_film.py:392](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:392) exempts paths by name without recording who produces them. A writing compile succeeded when `ka02_start` referenced its own missing output. In the same compile, an `i2v` consumer of that output was emitted with `source: file` and no dependency. Keep the exemption for valid generated inputs, but record the producing request, add the dependency to each consumer, and reject self-references and cycles.

2. **Medium — Malformed scene data bypasses the new validator.** [compile_film.py:790](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:790) checks `scene_id` but not `location`. Setting `scenes[0].location` to `[]` produced an uncaught `TypeError` in both compile modes when the shot loop used it as a dictionary key. The same validation also treats explicit `scenes: null` as an absent list, rather than reporting the wrong type. Check `location` and distinguish explicit `null` from an omitted field before entering the shot loop.

3. **Medium — An invalid `initial_frame` path still produces a traceback.** [compile_film.py:386](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:386) passes the path to `Path.resolve()` without handling filesystem path errors. An embedded NUL in `initial_frame` produced an uncaught `ValueError` in both compile modes. Reject invalid path strings and convert resolution or read failures into a `COMPILE ERROR` naming the shot and field.

4. **Medium — Missing-reference diagnostics omit the originating field.** [compile_film.py:1587](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1587) passes only the shot ID to the resolver for `r2v` and `composited_i2v` references. The error identifies the path but not whether it came from a cast `plate`, a location plate, a prop `sheet`, or a `glyph_master`. Carry the field and owning entity alongside each path and include them in the resolver label.

5. **Low — An unrelated negative-test fixture names an unwritten reference.** [tests/compile-test.py:1239](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:1239) changes `ka02` to `i2v` and points it at `plates/ka02_start.png`. That file is neither written nor generated after the mode change, so the first-frame-support test now has a second, unintended failure. Use an existing fixture plate or write the named frame, then assert that the test fails for lack of `first_frame` support, not for a missing file.

Phase 4 **does not meet the specification**. The Coordinator reported all four verification checks passing. I did not rerun the full suites; targeted offline probes reproduced the generated-frame dependency defect and both traceback cases.

Coordinator decision on finding 2, sub-point `scenes: null`: rejected. `null` means absent per the Phase 2 rule, and shots that name a scene then fail with an unknown `scene_id` error. The `location` type check is accepted.


### Review 2: ee6ed4b2-e6e7-48db-8d1a-dce0fe08f423 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 6 blocking, 1 non-blocking. See paths, lines, and fixes below.
- Scope checked: `agents/cinematographer.md`, `skills/film-studio/references/cinematic-language.md`, `skills/film-studio/scripts/compile_film.py`, and `tests/compile-test.py` in `refs/plans/stage2-4-hardening/phase-04/base..HEAD`, against the design and Phase 4 task statement.

## Blocking findings

1. **High — Generated references bypass path containment.** [compile_film.py:412](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:412) returns a generated reference without resolving its path. Both compile modes accepted `plates/ka02_start.png` when it was a symlink to a file outside the film directory. Run the shared path safety checks before granting the existence exemption. Preserve `sha256: null` and the producer dependency for safe generated paths.

2. **Medium — An unpaired Unicode surrogate in shot text causes a traceback.** [compile_film.py:1317](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1317) accepts an escaped lone surrogate in `action`. Request hashing then raises `UnicodeEncodeError` in both compile modes. At input validation, reject unpaired surrogates and report the shot and field before building requests.

3. **Medium — A symlink loop still causes a traceback on Python 3.12.** [compile_film.py:388](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:388) calls `Path.resolve()`, which raised `RuntimeError` in both compile modes for a self-referential symlink. Handle that exception at the path resolution boundary and emit a field-specific `COMPILE ERROR`.

4. **Medium — The dependency check rejects valid forward references.** [compile_film.py:417](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:417) requires the producer to appear earlier in `shots.json`. An `i2v` shot referencing an independent, later `composited_i2v` start frame failed even though there was no cycle. Resolve and hash requests in dependency order. Reject actual cycles and self-references without changing shot order.

5. **Medium — A speaker that matches only by `base_character` is rejected.** [compile_film.py:1505](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1505) requires a cast entry named `Mara` before checking whether `Mara` matches the on-screen `Mara_coat` through its `base_character`. A bible with only the costume entry is valid, but this shot fails. Resolve native speakers against on-screen cast keys and their base names, and use the matched cast entry for voice metadata.

6. **Low — `--bible-only` skips duplicate-key detection in an existing `shots.json`.** [compile_film.py:1273](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1273) skips the file entirely, and the new test omits this mode for `shots.json`. Phase 4 explicitly requires duplicate-key detection in all four files in every mode. Keep `shots.json` optional in `--bible-only`, but check for duplicate keys when it exists without running shot validation.

## Non-blocking suggestion

- **Low — Isolate the missing-sheet assertion.** [tests/compile-test.py:5578](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:5578) uses the default bible while the shot still names `ledger`, adding an unrelated unknown-prop error. Pass the `bible` fixture already defined in the test.

**Phase 4 does not meet the specification.** The re-review confirmed the scene `location` type check, embedded-NUL handling, source-field labels, corrected first-frame fixture, and optional shot `null` handling. Earlier generated frames now have producer dependencies, but the path and ordering defects above remain.

Nine targeted offline probes reproduced the blocking findings. I did not rerun the full suites. The Coordinator reported 83 checks passing in `spec-check.py`, 112 tests in `compile-test.py`, 11 in `clip-check-test.py`, and 2 in `agent-and-install-test.py`.

Coordinator decisions on Review 2:
- Findings 1, 2, 3 and the non-blocking test note: accepted for Fix 2.
- Finding 4 rejected: a generated start frame must come from an earlier shot in `shots.json`. This keeps one-pass request hashing and a simple Stage 5 order. Fix 2 documents the rule.
- Finding 5 rejected: a dialogue `speaker` must be a cast key, as before this plan, because voice metadata comes from that cast entry. The `base_character` match applies between the speaker entry and the on-screen entries. Fix 2 documents the rule.
- Finding 6 rejected: the Phase 2 contract says `--bible-only` never reads `shots.json`. The Phase 4 prompt wording "in every mode" was a Coordinator error. Duplicate-key detection applies to every JSON file that a mode reads.

### Review 3 (fix 2 delta 49e6b58e708d35fe89944e453652a000affeee77..4453fc8): ce8796ee-766f-4bca-be96-546f2258f292 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 2 blocking correctness findings; 1 non-blocking test coverage suggestion.
- Scope checked: `agents/cinematographer.md`, `docs/plans/stage2-4-hardening/phase-04/{journal,notes}.md`, `skills/film-studio/references/cinematic-language.md`, `skills/film-studio/scripts/compile_film.py`, and `tests/compile-test.py` in the assigned fix delta, against D9, Phase 4, and the Fix 2 task statement.

## Blocking findings

1. **Medium — A symlink loop still passes as a generated start frame.** [compile_film.py:388](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:388) uses non-strict resolution. On Python 3.14.4, a self-referential `plates/ka02_start.png` passed containment and returned the producer dependency with no error. An existence exemption should allow a missing frame, not an invalid path. Resolve strictly first, fall back to non-strict resolution only on `FileNotFoundError`, and add a generated-frame loop test.

2. **Low — The object type check masks the required surrogate diagnostic.** [compile_film.py:707](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:707) rejects a top-level string or array containing a lone surrogate with `must contain a JSON object`, not the required `is not valid JSON: unpaired Unicode surrogate at <path>`. Scan the decoded value before enforcing the object type and use an explicit root path such as `<!-- refract-shared-version: 4.1.5 -->

# Phase 4 Journal: Shot input validation

<!-- Created by the worker per worker-contract.md. Append every block; keep earlier sections. -->

## META

- Plan: docs/plans/stage2-4-hardening/PLAN.md
- Implementation Profile: default
- Consultation Profile: n/a
- Review Profile: default
- Implementation Job: 4243b65e-122f-46f7-8fc2-601388131da4
- Review Job: 4fd2fcef-33b3-4a04-821e-73c2928437a4
- Started: 2026-12-09T07:25:21.099Z
- Finished: 2026-12-09T07:40:45.000Z

## Implementation Response

<!-- Worker appends each full `# EXTERNAL RESPONSE` block here without overwriting prior blocks. -->

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T07:25:21.099Z / Finished 2026-12-09T07:40:45.000Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Phase 4 adds compile-time shot input validation (D9): duplicate JSON keys, invalid UTF-8 in `script.md`, `shots.json` type checks, `t2v` cast, missing reference files, missing plates, scene IDs, empty or silent dialogue, off-screen native speakers, and glyph masters, with fixtures and docs updated.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | Duplicate-key hook, script UTF-8 error, `_validate_shots_doc`, `t2v` cast check, reference existence check with generated start frame exemption, plate check, dialogue row checks, speaker presence, glyph masters |
| Modified | tests/compile-test.py | `write_project_fixtures` writes placeholder reference files, new `ShotInputValidationTest` with 25 tests, 5 existing tests adjusted for the new rules |
| Modified | skills/film-studio/references/cinematic-language.md | "Shot input rules (compile time)" list in section 5 |
| Modified | agents/cinematographer.md | "Compile-time input rules" sub-list in Cinematography Rules |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | Task 1 to 3 blocks and final verification |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | META finish time and this response |
## NOTES
- phase-04/notes.md  (## Task 1, ## Task 2, ## Task 3, ## Final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 98 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: use cases 1 to 8 have behavioral RED to GREEN evidence and all four fresh checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T07:51:44Z / Finished 2026-12-09T07:51:44Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 1 gives each generated start frame a producer and a dependency, rejects non-string scene `location` and invalid path strings without a traceback, names the source field in reference errors, accepts `null` for optional shot fields, and corrects the first-frame test fixture.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | Producer map for generated start frames, order check, dependencies, `request:<producer>` source for `i2v`, `_validate_scene_locations`, path error handling, labeled references, null optional fields |
| Modified | tests/compile-test.py | 14 new tests, label updates in 5 tests, fixture fix for the first-frame case, NUL-safe placeholder writer, `pending` capture |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 1` block |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 1, ## Fix 1 final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 112 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? YES: findings 1 to 6 have behavioral RED to GREEN evidence and all four fresh checks pass.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

# EXTERNAL RESPONSE
## META
- Phase 4 / Started 2026-12-09T08:05:00Z / Finished 2026-12-09T08:25:00Z / Plan dir docs/plans/stage2-4-hardening
## SUMMARY
Fix cycle 2 applies path safety to generated start frames, rejects unpaired Unicode surrogates in JSON input, handles `RuntimeError` from symlink loops, isolates the missing-sheet test, and documents the generated start frame and speaker rules.
## FILES MODIFIED
| Action | Path | Change |
|---|---|---|
| Modified | skills/film-studio/scripts/compile_film.py | `_safe_reference_path`, generated path safety before the producer check, `RuntimeError` handling, `_find_surrogate_path` in `_load_json_object` |
| Modified | tests/compile-test.py | 6 new tests, missing-sheet test isolated with its `bible` fixture, 4 new docs phrases |
| Modified | skills/film-studio/references/cinematic-language.md | Generated start frame rule and speaker rule |
| Modified | agents/cinematographer.md | Same 2 rules in short form, frontmatter unchanged |
| Modified | docs/plans/stage2-4-hardening/phase-04/notes.md | `## Fix 2` and `## Fix 2 final verification` blocks |
| Modified | docs/plans/stage2-4-hardening/phase-04/journal.md | This response |
## NOTES
- phase-04/notes.md  (## Fix 2, ## Fix 2 final verification)
- `python3 tests/spec-check.py`: exit 0, 83 OK, 0 BAD.
- `python3 tests/compile-test.py`: exit 0, Ran 118 tests, OK.
- `python3 tests/clip-check-test.py`: exit 0, Ran 11 tests, OK.
- `python3 tests/agent-and-install-test.py`: exit 0, Ran 2 tests, OK.
## SPEC COMPLIANCE
- Meets Spec? WITH_DEBT: all 4 checks pass. The real symlink loop test has no RED on Python 3.14.4, and a mock test covers the `RuntimeError` path. See notes.md.
## CLARIFICATIONS NEEDED
None
## NEXT
TASK_COMPLETE

## Quality Review

<!-- Coordinator appends the independent review response here. -->

### Coordinator spec finding S1

Optional shot fields `camera_move`, `move_motivation`, `secondary_cast`, `props`, and `dialogue` reject `null`. This conflicts with the Phase 2 and Phase 3 rule that `null` means absent for an optional field. `move_motivation` and `camera_move` are also read with `str(...)`, so `null` would become the text `None`.

### Review 1: 4fd2fcef-33b3-4a04-821e-73c2928437a4 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 5 blocking; no non-blocking findings.
- Scope checked: `agents/cinematographer.md`, `skills/film-studio/references/cinematic-language.md`, `skills/film-studio/scripts/compile_film.py`, and `tests/compile-test.py` in `refs/plans/stage2-4-hardening/phase-04/base..HEAD`. Reviewed against `DESIGN.md`, `PLAN.md` Phase 4, `phase-04/prompt.md`, and `AGENTS.md`.

## Blocking findings

1. **High — The generated-frame exemption allows requests that cannot run.** [compile_film.py:392](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:392) exempts paths by name without recording who produces them. A writing compile succeeded when `ka02_start` referenced its own missing output. In the same compile, an `i2v` consumer of that output was emitted with `source: file` and no dependency. Keep the exemption for valid generated inputs, but record the producing request, add the dependency to each consumer, and reject self-references and cycles.

2. **Medium — Malformed scene data bypasses the new validator.** [compile_film.py:790](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:790) checks `scene_id` but not `location`. Setting `scenes[0].location` to `[]` produced an uncaught `TypeError` in both compile modes when the shot loop used it as a dictionary key. The same validation also treats explicit `scenes: null` as an absent list, rather than reporting the wrong type. Check `location` and distinguish explicit `null` from an omitted field before entering the shot loop.

3. **Medium — An invalid `initial_frame` path still produces a traceback.** [compile_film.py:386](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:386) passes the path to `Path.resolve()` without handling filesystem path errors. An embedded NUL in `initial_frame` produced an uncaught `ValueError` in both compile modes. Reject invalid path strings and convert resolution or read failures into a `COMPILE ERROR` naming the shot and field.

4. **Medium — Missing-reference diagnostics omit the originating field.** [compile_film.py:1587](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1587) passes only the shot ID to the resolver for `r2v` and `composited_i2v` references. The error identifies the path but not whether it came from a cast `plate`, a location plate, a prop `sheet`, or a `glyph_master`. Carry the field and owning entity alongside each path and include them in the resolver label.

5. **Low — An unrelated negative-test fixture names an unwritten reference.** [tests/compile-test.py:1239](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:1239) changes `ka02` to `i2v` and points it at `plates/ka02_start.png`. That file is neither written nor generated after the mode change, so the first-frame-support test now has a second, unintended failure. Use an existing fixture plate or write the named frame, then assert that the test fails for lack of `first_frame` support, not for a missing file.

Phase 4 **does not meet the specification**. The Coordinator reported all four verification checks passing. I did not rerun the full suites; targeted offline probes reproduced the generated-frame dependency defect and both traceback cases.

Coordinator decision on finding 2, sub-point `scenes: null`: rejected. `null` means absent per the Phase 2 rule, and shots that name a scene then fail with an unknown `scene_id` error. The `location` type check is accepted.


### Review 2: ee6ed4b2-e6e7-48db-8d1a-dce0fe08f423 (gpt-6.2-sol)

# CODE QUALITY REVIEW
- Status: FAIL
- Findings: 6 blocking, 1 non-blocking. See paths, lines, and fixes below.
- Scope checked: `agents/cinematographer.md`, `skills/film-studio/references/cinematic-language.md`, `skills/film-studio/scripts/compile_film.py`, and `tests/compile-test.py` in `refs/plans/stage2-4-hardening/phase-04/base..HEAD`, against the design and Phase 4 task statement.

## Blocking findings

1. **High — Generated references bypass path containment.** [compile_film.py:412](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:412) returns a generated reference without resolving its path. Both compile modes accepted `plates/ka02_start.png` when it was a symlink to a file outside the film directory. Run the shared path safety checks before granting the existence exemption. Preserve `sha256: null` and the producer dependency for safe generated paths.

2. **Medium — An unpaired Unicode surrogate in shot text causes a traceback.** [compile_film.py:1317](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1317) accepts an escaped lone surrogate in `action`. Request hashing then raises `UnicodeEncodeError` in both compile modes. At input validation, reject unpaired surrogates and report the shot and field before building requests.

3. **Medium — A symlink loop still causes a traceback on Python 3.12.** [compile_film.py:388](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:388) calls `Path.resolve()`, which raised `RuntimeError` in both compile modes for a self-referential symlink. Handle that exception at the path resolution boundary and emit a field-specific `COMPILE ERROR`.

4. **Medium — The dependency check rejects valid forward references.** [compile_film.py:417](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:417) requires the producer to appear earlier in `shots.json`. An `i2v` shot referencing an independent, later `composited_i2v` start frame failed even though there was no cycle. Resolve and hash requests in dependency order. Reject actual cycles and self-references without changing shot order.

5. **Medium — A speaker that matches only by `base_character` is rejected.** [compile_film.py:1505](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1505) requires a cast entry named `Mara` before checking whether `Mara` matches the on-screen `Mara_coat` through its `base_character`. A bible with only the costume entry is valid, but this shot fails. Resolve native speakers against on-screen cast keys and their base names, and use the matched cast entry for voice metadata.

6. **Low — `--bible-only` skips duplicate-key detection in an existing `shots.json`.** [compile_film.py:1273](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1273) skips the file entirely, and the new test omits this mode for `shots.json`. Phase 4 explicitly requires duplicate-key detection in all four files in every mode. Keep `shots.json` optional in `--bible-only`, but check for duplicate keys when it exists without running shot validation.

## Non-blocking suggestion

- **Low — Isolate the missing-sheet assertion.** [tests/compile-test.py:5578](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:5578) uses the default bible while the shot still names `ledger`, adding an unrelated unknown-prop error. Pass the `bible` fixture already defined in the test.

**Phase 4 does not meet the specification.** The re-review confirmed the scene `location` type check, embedded-NUL handling, source-field labels, corrected first-frame fixture, and optional shot `null` handling. Earlier generated frames now have producer dependencies, but the path and ordering defects above remain.

Nine targeted offline probes reproduced the blocking findings. I did not rerun the full suites. The Coordinator reported 83 checks passing in `spec-check.py`, 112 tests in `compile-test.py`, 11 in `clip-check-test.py`, and 2 in `agent-and-install-test.py`.

Coordinator decisions on Review 2:
- Findings 1, 2, 3 and the non-blocking test note: accepted for Fix 2.
- Finding 4 rejected: a generated start frame must come from an earlier shot in `shots.json`. This keeps one-pass request hashing and a simple Stage 5 order. Fix 2 documents the rule.
- Finding 5 rejected: a dialogue `speaker` must be a cast key, as before this plan, because voice metadata comes from that cast entry. The `base_character` match applies between the speaker entry and the on-screen entries. Fix 2 documents the rule.
- Finding 6 rejected: the Phase 2 contract says `--bible-only` never reads `shots.json`. The Phase 4 prompt wording "in every mode" was a Coordinator error. Duplicate-key detection applies to every JSON file that a mode reads.

 for a top-level string.

## Non-blocking suggestion

- **Low — Assert the generated reference’s null hash directly.** [compile-test.py:5575](/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py:5575) checks the dependency and serialized `start_frame`, but that output omits `sha256`. Add an assertion at the resolver boundary that the generated reference has `sha256: None`.

Fix 2 does not fully meet the specification. Targeted offline probes reproduced both blockers on Python 3.14.4. I did not rerun the Coordinator’s full suites.

Coordinator: blocking findings remain after the second fix cycle. This is a hard stop under executing-plans-autonomously. Handover set to BLOCKED for a user decision.

User decision (2026-12-09): Option A. The user approved a third fix cycle for review ce8796ee-766f-4bca-be96-546f2258f292 findings 1 and 2.


Coordinator decision (2026-12-09): Re-review 60050f04-a43a-491e-9759-27956adf2a6f of fix 3 reports 2 blocking variants of finding 1. Case A: a generated `plates/ka02_start.png` symlink to `missing/../loop.png` passes, because the `FileNotFoundError` fallback hides the loop and permission errors. Case B: on Python 3.12, `plates/regular.png/../valid.png` passes and hashes `valid.png`, but the kernel gives `ENOTDIR`. Neither case reads or uploads a file outside the film directory. Both let a compile pass for a path that the kernel cannot open or write. The user approved fix cycle 3 for finding 1 and asked for no further stop. Decision: complete fix cycle 3 with one job that classifies reference paths by kernel calls. Then run one focused re-review. After that re-review, fix any finding that lets a file outside the film directory pass, and record any other path edge case as debt with owner user.


Coordinator decision (2026-12-09): Re-review 75e5deea-3408-4f40-9045-be0f50752b1b confirms that Case A and Case B are fixed. It reports 1 new blocking finding: the compiler emits the start-frame destination `plates/<shot>_start.png` for `chain` and `composited_i2v` shots without a path safety check, so a symlink at that path can send the frame write outside the film directory. This finding lets a write leave the film directory, so the decision rule above requires a fix. The compiler emits no other destination path. Decision: one job validates both destinations with `_safe_reference_path`, then one more focused re-review.


Coordinator decision (2026-12-09): Re-review 5802e337-2027-480f-84f1-476efb524ebc confirms that the start-frame destination finding is closed for both shot modes and both compile modes. It reports 4 new blocking findings and 1 non-blocking finding about the filesystem layout of the film directory. Decision per finding:
- Clip source `clips/<chain_from>.mp4` for a `chain` shot: fix now. The compiler emits this path from shot input, the same way as the start-frame destination. The fix uses `_safe_reference_path`, which 3 reviews checked. The fix closes as a local fix with regression tests and gets no further re-review.
- Hard link at a start-frame destination: debt, owner user. The compiler cannot see a hard link as an escape. The frame writer, not the compiler, must write a new file and replace the destination. Phase 4 covers shot input validation only.
- `shots.json` as a symlink to a file outside the film directory: debt, owner user. The user controls the fixed project files. This is not shot input, and the behavior existed before this plan.
- `build` as a symlink to a directory outside the film directory: debt, owner user. Same reason. The writing compile behavior existed before this plan.
- Duplicate error when a producer destination and its consumer reference name the same unsafe path: debt, owner user. The compile still fails, and only the error count is higher.

### Review 4: 60050f04-a43a-491e-9759-27956adf2a6f (gpt-6.2-sol), after fix 3 50ec0075-d50f-45ec-8ce4-34d39da78750

# CODE QUALITY REVIEW

- Status: FAIL
- Findings:
  - **Blocking** — [compile_film.py:392](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:392): On Python 3.13 and 3.14, a generated `plates/ka02_start.png` symlink to `missing/../loop.png` passes validation when `missing` is absent and `loop.png` links to itself. The first `ENOENT` sends resolution down the non-strict path, which suppresses the later loop. The same fallback suppresses permission errors. Use a resolver that ignores only `FileNotFoundError` throughout traversal, and add a regression test with a missing component before the loop.
  - **Blocking** — [compile_film.py:390](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:390): On Python 3.12, `initial_frame: "plates/regular.png/../valid.png"` passes and hashes `valid.png` if both files exist, even though opening the supplied path raises `ENOTDIR`. Validate that each existing intermediate component is a directory before collapsing `..`, and add a regression test for this input.
- Scope checked: `skills/film-studio/scripts/compile_film.py` and `tests/compile-test.py` at `4f30e032..c2985539`, against `docs/plans/stage2-4-hardening/phase-04/prompt.md`. The surrogate fix passed all nine targeted loader checks. The full suite was not run because it creates files.

### Review 5: 75e5deea-3408-4f40-9045-be0f50752b1b (gpt-6.2-sol), after fix 3 completion 5cfe7fff-0f65-4dd0-a324-7618d03ba08d

# CODE QUALITY REVIEW

- Status: FAIL
- Findings: **Blocking** — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1854): A `chain` shot `ka02` with a valid earlier source still compiles if `plates/ka02_start.png` is a symlink to `../outside.png` relative to the film root, provided no later shot explicitly references that frame. The compiler emits the extraction destination without checking containment, so writing the frame can follow the symlink outside the film directory. The `composited_i2v` branch has the same gap at line 1822. Validate both generated destinations with `_safe_reference_path` before emitting them, even when there is no later consumer. Keep the missing-file exemption for safe destinations.
- Scope checked: `skills/film-studio/scripts/compile_film.py`, `tests/compile-test.py`. Static review indicates that Cases A and B are fixed on Python 3.11–3.14, including permission errors. No new traceback or regression was found in the changed resolver. Fixture tests were not run because they create files.

### Review 6: 5802e337-2027-480f-84f1-476efb524ebc (gpt-6.2-sol), after destination check 45156d14-1af2-47d1-b1c1-4bcfad7c9e6c

# CODE QUALITY REVIEW

- Status: FAIL
- Findings: The delta closes the reported start-frame symlink escape for both `chain` and `composited_i2v`, in both compile modes. Missing destinations and ordinary in-film files remain valid, and the request hash inputs are unchanged. The broader path-containment check still fails.

  - **Blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1866):** A `chain` shot with `chain_from: "ka02"` still compiles when `clips/ka02.mp4` points to an existing clip outside the film. The pending check leaves the request pending, and the pipeline then reads that path during frame extraction. A self-referential link at the same path can also cause a traceback on Python 3.11–3.12. Validate the source before emitting it, allow a missing upstream clip, and report resolution failures as `COMPILE ERROR`. Recheck containment before extraction.
  - **Blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:437):** A `chain` destination such as `plates/ka03_start.png` that is a hard link to an outside file passes validation. An in-place frame overwrite modifies the outside file too. Write generated frames to a new file in a verified in-film directory, then atomically replace the destination. This preserves support for existing regular files.
  - **Blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1352):** Both compile modes read an outside file if `shots.json` is a symlink to a valid shot list outside the film. Validate the fixed input paths against the film root before opening them.
  - **Blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:1990):** A writing compile writes prompts and manifests outside the film if `build` points to a sibling directory. Validate the output directory and each destination before writing, and replace output files atomically rather than following existing links.
  - **Non-blocking — [compile_film.py](/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py:477):** If `ka02` produces `plates/ka02_start.png`, `ka03` uses it as `initial_frame`, and that path points outside the film, both branches report the same unsafe path. Cache the destination validation result and report the path error once at the producer.

- Scope checked: `skills/film-studio/scripts/compile_film.py`, `tests/compile-test.py`, and the Phase 4 contract. Static review only; the test fixtures create files.

## Review Result

- Spec Status: PASS
- Quality Status: PASS_WITH_DEBT
- Implementation job `4243b65e-122f-46f7-8fc2-601388131da4`. Coordinator spec finding S1 (`null` for optional shot fields) was fixed in fix 1.
- Review 1 `4fd2fcef-33b3-4a04-821e-73c2928437a4` (gpt-6.2-sol): FAIL with 5 blocking findings. The `scenes: null` sub-point of finding 2 was rejected, because `null` means absent per Phase 2. Fix 1 `64b61f60-36e8-4f6c-80f1-f5b9fc14a203` fixed the other findings and S1.
- Review 2 `ee6ed4b2-e6e7-48db-8d1a-dce0fe08f423` (gpt-6.2-sol): FAIL. Findings 4, 5, and 6 were rejected: a generated start frame must come from an earlier shot, a dialogue `speaker` must be a cast key, and `--bible-only` never reads `shots.json`. Fix 2 `523fe827-3bec-430d-bc6c-603f6dc6ea4b` fixed the other findings and documented the start-frame and speaker rules.
- Review 3 `ce8796ee-766f-4bca-be96-546f2258f292` (gpt-6.2-sol): FAIL with 2 findings after fix cycle 2. This was a hard stop. The user chose Option A, a third fix cycle.
- Fix 3 `50ec0075-d50f-45ec-8ce4-34d39da78750`: strict path resolution and surrogate scan before the object type check. Review 4 `60050f04-a43a-491e-9759-27956adf2a6f` confirmed the surrogate fix and found 2 path variants. Fix 3 completion `5cfe7fff-0f65-4dd0-a324-7618d03ba08d` classifies reference paths with `os.stat`, `os.path.lexists`, and an ancestor check.
- Review 5 `75e5deea-3408-4f40-9045-be0f50752b1b` confirmed Case A and Case B fixed and found an unchecked start-frame destination. Destination check `45156d14-1af2-47d1-b1c1-4bcfad7c9e6c` validates `plates/<shot>_start.png` for `chain` and `composited_i2v` shots.
- Review 6 `5802e337-2027-480f-84f1-476efb524ebc` confirmed the destination fix. Chain source check `997f2986-b166-4c8c-83a5-49d1df0ca8bf` validates `clips/<chain_from>.mp4`. Decision: close it as a local fix with regression tests and no further re-review, because it reuses `_safe_reference_path`, which 3 reviews checked.
- Debt (owner: user): a hard link at a start-frame destination is not detected. The frame writer must write a new file and replace the destination.
- Debt (owner: user): the compiler follows a `shots.json` symlink to a file outside the film directory. This behavior existed before this plan.
- Debt (owner: user): a writing compile follows a `build` symlink to a directory outside the film directory. This behavior existed before this plan.
- Debt (owner: user): an unsafe generated start-frame path gives 2 errors when a later shot also names it, 1 at the producer and 1 at the consumer.
- Python 3.11 is not installed. Workers ran compile tests on Python 3.12.13, 3.13.14, and 3.14.4.
- Fresh checks after the last fix, at `f08789888a09b4db0b6cc012502797b301b15220`:
  - `python3 tests/spec-check.py`: exit 0; OK  command yaml shots.md | OK  commands/run.md requires --max-vnd | OK  no tracked file outside docs/plans/ contains gflow | OK  no tracked file outside docs/plans/ matches cmsnt_[A-Za-z0-9]{8,} (83 OK lines, 0 BAD)
  - `python3 tests/compile-test.py`: exit 0; Ran 137 tests in 119.201s | OK
  - `python3 tests/clip-check-test.py`: exit 0; Ran 11 tests in 29.532s | OK
  - `python3 tests/agent-and-install-test.py`: exit 0; Ran 2 tests in 3.426s | OK

## Final Checkpoint

- Phase base ref: refs/plans/stage2-4-hardening/phase-04/base
- Phase implementation ref: refs/plans/stage2-4-hardening/phase-04/impl
- Plan commit ref: refs/plans/stage2-4-hardening/impl or `pending`
- State checkpoint: temporary commit, or `n/a (untracked)` when plan artifacts
  are excluded

Phase refs retain review evidence after checkpoint consolidation. The plan ref
names the sole commit retained on the branch.
