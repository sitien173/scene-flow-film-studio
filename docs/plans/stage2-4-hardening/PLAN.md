# Stage 2 and Stage 4 Hardening Plan

**Design:** [DESIGN.md](DESIGN.md)
**Context key:** `stage2-4-hardening`
**Base:** `refs/plans/stage2-4-hardening/base` (`e1a294cf3b8c24c0f55880d9ba735e747eee1aeb`)
**Commit:** `feat(film-studio)!: enforce stage 2 and stage 4 contracts and add multilingual dialogue`

## Outcome & Scope

Close every gap in the [DESIGN.md](DESIGN.md) Gap Index, F1 to F18 and N1 to N16, through decisions D1 to D10. After this plan:

- Stage 5 quotes and shoots exactly the unfinished requests.
- Gates bind the compiled request set.
- `bible.json` is validated before paid plates.
- Compiled prompts match the 180-degree, staging, and start-frame contracts.
- Shot inputs fail closed.
- Dialogue in any language is checked for fidelity and density.

Preserved invariants for every phase are listed in [DESIGN.md](DESIGN.md) "Invariants". Each phase also keeps these rules:

- Add tests to `tests/compile-test.py` only. Do not create a new test runner.
- Keep the existing test fixtures valid, or update them in the same phase with a reason in `notes.md`.
- A `COMPILE ERROR` message names the shot, setup, scene, cast, or prop ID and the field.

Out of scope: see [DESIGN.md](DESIGN.md) "Out of Scope".

## Baseline Evidence

Recorded at plan base `e1a294cf3b8c24c0f55880d9ba735e747eee1aeb` on 2026-12-09:

- `python3 tests/spec-check.py`: exit 0, 82 `OK` lines, 0 `BAD` lines.
- `python3 tests/compile-test.py`: exit 0, `Ran 31 tests`, `OK`.
- `python3 tests/clip-check-test.py`: exit 0, `Ran 11 tests`, `OK`.
- `python3 tests/agent-and-install-test.py`: exit 0, `Ran 2 tests`, `OK`.

### Phase 1: Ledger-based pending work and gates bound to the compiled request set

**Phase Request:** Implement [DESIGN.md](DESIGN.md) D4, D5, and D6. Use cases:
1. Compile twice with no shooting. `pending_ids` lists every request both times. `rebill_ids` is empty the second time.
2. A succeeded video submit whose hash matches and whose `qa_status` is `pass` removes that request from `pending_ids`. A `qa_status` of `fail`, a hash mismatch, or a non-succeeded state keeps the request pending.
3. A `chain` request leaves `pending_ids` only when its done submit has `source_sha256` equal to the current SHA-256 of `clips/<chain_from>.mp4`. Replacing that clip makes the request pending again.
4. Approving gate `shots` stores `request_digest`. Changing a plate file's bytes, or changing `production.json` `audio_mode`, opens the gate on `check`.
5. Approving gate `canary` fails without a done video request in the current compiled set. Editing that shot's `action` after the QA pass makes approval fail.
6. Approving `shots` fails while `script` or `vision` is open. Approving `vision` fails while `script` is open.
7. `compile_film.py` writes `production.json` only inside `gate_state.production_lock`.
8. Update the Stage 5 and gate docs to use `pending_ids` from `compile_film.py <film> --check-only --json`. Update `log-submit --source-sha256` and the QA flow docs to match.
**Goal:** Stage 5 quotes and shoots exactly the unfinished requests, and gates detect any change to the compiled request set.
**Depends on:** none
**Invariants & Boundaries:**
- Keep `rebill_ids` and `compiled_hashes` behavior for the Gate 3 diff.
- Keep the idempotency key format and the `MAX_REROLLS = 2` rule.
- Do not add `version_hash` to the request hash.
- Import `production_lock` from `gate_state.py`. Do not copy it.
- Do not change prompt text or validation rules in this phase.
**Files:**
- Modify: `skills/film-studio/scripts/compile_film.py`
- Modify: `skills/film-studio/scripts/gate_state.py`
- Modify: `tests/compile-test.py`
- Modify: `skills/film-studio/SKILL.md`
- Modify: `commands/shoot.md`
- Modify: `commands/run.md`
- Modify: `commands/shots.md`
- Modify: `skills/film-studio/references/assembly-and-review.md`
- Modify: `skills/film-studio/references/cinematic-language.md`
**Tasks:**
1. Write failing tests for use cases 1 to 3. Then add `pending_ids` and `pending_count` to `compile_project`, to `--json` output, and to `build/requests.json`. Store `qa_status` on submit records in `record-result`, and add `log-submit --source-sha256`.
2. Write failing tests for use cases 4 to 6. Then add `request_digest` to `approve` and `check` for gates `shots` and `canary`, the canary done-request rule, and prerequisite gate checks.
3. Write a test for use case 7. Then wrap the `compile_film.py` read-modify-write of `production.json` in `production_lock`.
4. Update the 6 doc files for use case 8.
**Acceptance Criteria:**
- New tests cover use cases 1 to 7 and pass.
- `compile_film.py <film> --check-only --json` prints `pending_ids` and leaves every file unchanged.
- `SKILL.md` Stage 5, `commands/shoot.md`, and `commands/run.md` quote and shoot `pending_ids`. They no longer tell the agent to shoot `rebill_ids`.
- `assembly-and-review.md` and `SKILL.md` tell the agent to pass `--source-sha256` for `chain` submits.
- All 4 verification checks pass.
**Reviewer Checklist:**
- A QA-failed take never counts as done. A non-video request needs no QA status.
- `check` handles a missing `build/requests.json` and a compile failure as an open gate, with no traceback.
- Existing `production.json` files without `qa_status` on submits still load.
- The lock is not taken twice on one thread, so no deadlock occurs.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `python3 tests/clip-check-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 2: Bible preflight and canon validation

**Phase Request:** Implement [DESIGN.md](DESIGN.md) D2 and D7. Use cases:
1. `compile_film.py <film> --bible-only --json` runs without `shots.json`. It reports every bible error and writes nothing.
2. A list `style_tokens`, a string `avoid_tokens`, malformed JSON, or a missing `audio_mode` gives a `COMPILE ERROR` with exit 1, with no traceback.
3. These inputs each give a `COMPILE ERROR`:
   - `letterbox` in a positive prose field.
   - A format or age term in `wardrobe_token`, `body_prompt`, `voice_descriptor`, or a prop `description` or `scale_anchor`.
   - Two entries with one `base_character` but different `voice_id` or `voice_descriptor`.
4. `gender_noun` `a non-binary adult` with a `face_prompt` that contains `adult` passes. A `face_prompt` with no adult descriptor fails.
5. A voice model whose `voice` param has no enum options accepts a non-empty `voice_id` and rejects an empty one.
6. `agents/director.md` adds a verification step that runs `--bible-only` before it returns. `SKILL.md` Stage 2 and Stage 3, `commands/direct.md`, and `commands/design.md` run it before Gate 2 and before the first paid plate.
7. Docs replace "adult gender noun" with the D2 adult descriptor rule. They state that prompt prose stays in English.
**Goal:** No invalid `bible.json` content can reach a paid Stage 3 plate or a compiled prompt.
**Depends on:** Phase 1
**Invariants & Boundaries:**
- `--check-only` keeps its meaning and still requires `shots.json`.
- `FORMAT_TRAP_RE` never applies to `avoid_tokens`.
- Keep the field name `gender_noun`.
- Do not change gate file sets.
**Files:**
- Modify: `skills/film-studio/scripts/compile_film.py`
- Modify: `tests/compile-test.py`
- Modify: `agents/director.md`
- Modify: `agents/script-breakdown.md`
- Modify: `commands/direct.md`
- Modify: `commands/design.md`
- Modify: `skills/film-studio/SKILL.md`
- Modify: `skills/film-studio/references/directorial-vision.md`
- Modify: `skills/film-studio/references/world-and-cast.md`
**Tasks:**
1. Write failing tests for use cases 1 and 2. Then add `--bible-only`, field type checks, `JSONDecodeError` handling, and the missing `audio_mode` error.
2. Write failing tests for use cases 3 to 5. Then extend `validate_bible` with prose-field format and age checks, `letterbox`, the D2 adult descriptor, `base_character` voice parity, and the optional voice enum rule.
3. Update the 7 doc files for use cases 6 and 7.
**Acceptance Criteria:**
- New tests cover use cases 1 to 5 and pass.
- `directorial-vision.md` lists only tokens that the compiler rejects as "Rejected by `compile_film.py`".
- `agents/director.md` ends with a verification command that uses `--bible-only`.
- All 4 verification checks pass.
**Reviewer Checklist:**
- Every new error message names the entity and the field.
- The D2 descriptor check uses whole-word matching. `adulthood` must not count.
- `--bible-only` makes no file writes and takes no lock.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `python3 tests/clip-check-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 3: Prompt assembly and staging

**Phase Request:** Implement [DESIGN.md](DESIGN.md) D8. Use cases:
1. The `composited_i2v` start-frame prompt contains `start_state` and the avoid slot. It contains no camera move text, no action text, and no `Dialogue:` slot. A `composited_i2v` shot without `start_state` is a `COMPILE ERROR`.
2. A shot whose cast does not match the axis owner by cast key or `base_character` has no axis-owner phrase. A shot whose cast matches has `<axis_owner> holds screen-left`.
3. A missing or blank `axis_owner` on a scene or a setup is a `COMPILE ERROR`.
4. A missing `scale`, a missing or blank `framing`, or an `angle` outside the 4 allowed values is a `COMPILE ERROR`. So is `framing` that fails the format, age, or vanish checks.
5. If `eyeline` is set, the prompt says `looking toward screen-left` or `looking toward screen-right`. An `MCU`, `CU`, `ECU`, or `OTS` shot on the axis owner with `eyeline: screen_left` is a `COMPILE ERROR`.
6. `action` `sunlight sweeps across the bench` is a `COMPILE ERROR`. `Mara rises from the bench` passes.
7. Docs:
   - Location `geometry` becomes people-free in `world-and-cast.md`, `directorial-vision.md`, and `agents/director.md`.
   - `cinematic-language.md` documents the setup object and the location-prefix naming advice.
   - The cinematographer report and `commands/shots.md` add the D8 beat and same-setup cut table.
**Goal:** Compiled prompts carry only the staging that each shot needs, and setup data is complete and checked.
**Depends on:** Phase 2
**Invariants & Boundaries:**
- Keep the 8-slot order and the full-frame prefix of the video prompt.
- Keep `MAX_PROMPT_CHARS = 1400`.
- Do not add compiler checks for stillness, turn, payoff, or same-scale cuts.
**Files:**
- Modify: `skills/film-studio/scripts/compile_film.py`
- Modify: `tests/compile-test.py`
- Modify: `skills/film-studio/references/cinematic-language.md`
- Modify: `skills/film-studio/references/world-and-cast.md`
- Modify: `skills/film-studio/references/directorial-vision.md`
- Modify: `agents/cinematographer.md`
- Modify: `agents/director.md`
- Modify: `commands/shots.md`
**Tasks:**
1. Write failing tests for use cases 1 and 2. Then build a separate start-frame prompt, and emit the axis phrase only when the cast matches.
2. Write failing tests for use cases 3 to 6. Then add the setup field checks, the `eyeline` slot and check, and the light-journey check on `action` and `start_state`.
3. Update the test fixtures so that location `geometry` is people-free, and update the 6 doc files for use case 7.
**Acceptance Criteria:**
- New tests cover use cases 1 to 6 and pass.
- No compiled prompt in the test suite contains `None on screen-left`, `, ,`, or a character name in the `Geometry:` slot.
- `cinematic-language.md` has a setup object schema with all 8 fields.
- All 4 verification checks pass.
**Reviewer Checklist:**
- The light-journey pattern does not reject ordinary actor motion.
- Matching by `base_character` lets a costume variant such as `Mara_coat` match axis owner `Mara`.
- Start-frame request hashes change only for `composited_i2v` start frames.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `python3 tests/clip-check-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 4: Shot input validation

**Phase Request:** Implement [DESIGN.md](DESIGN.md) D9. Use cases:
1. A `t2v` shot with `primary_subject` or `secondary_cast` is a `COMPILE ERROR`.
2. A missing reference file or a missing `i2v` `initial_frame` is a `COMPILE ERROR`. Generated start frames of `composited_i2v` and `chain` are exempt.
3. An `r2v` or `composited_i2v` shot whose `primary_subject` has an empty `plate` is a `COMPILE ERROR`.
4. A duplicate `scene_id`, a scene without `scene_id`, or a duplicate key in any input JSON object is a `COMPILE ERROR`.
5. Empty dialogue `words` is a `COMPILE ERROR`. So is any dialogue row in a `silent_strip` film.
6. In `native_dialogue`, a speaker who is neither `primary_subject` nor in `secondary_cast` is a `COMPILE ERROR`. Matching uses cast key or `base_character`. The same input passes in `voiceover_post`.
7. A prop with `has_text: true` attaches `glyph_master` after its sheet, and the reference count includes it.
8. Update `cinematic-language.md` and `agents/cinematographer.md` to state these rules.
**Goal:** Every shot input that would waste a paid call or break a contract fails at compile time.
**Depends on:** Phase 3
**Invariants & Boundaries:**
- Keep the reference order: face plate, location plate, prop sheets, then glyph masters.
- Do not require files that a later request generates.
**Files:**
- Modify: `skills/film-studio/scripts/compile_film.py`
- Modify: `tests/compile-test.py`
- Modify: `skills/film-studio/references/cinematic-language.md`
- Modify: `agents/cinematographer.md`
**Tasks:**
1. Write failing tests for use cases 1 to 4. Then add the mode, file, plate, scene, and duplicate-key checks.
2. Write failing tests for use cases 5 to 7. Then add the dialogue row checks, the speaker presence rule, and `glyph_master` attachment.
3. Update the 2 doc files for use case 8.
**Acceptance Criteria:**
- New tests cover use cases 1 to 7 and pass.
- Every test fixture that compiles writes the reference files it names.
- All 4 verification checks pass.
**Reviewer Checklist:**
- Duplicate-key detection applies to `bible.json`, `shots.json`, `models.json`, and `production.json`.
- `glyph_master` paths go through the same path safety checks as other references.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `python3 tests/clip-check-test.py`
- `python3 tests/agent-and-install-test.py`

### Phase 5: Dialogue fidelity, multilingual units, and voiceover lip policy

**Phase Request:** Implement [DESIGN.md](DESIGN.md) D1, D3, and D10. Use cases:
1. A dialogue row assigned to the wrong speaker, a row that skips text, or a row out of script order is a `COMPILE ERROR` that names the expected text. A long line split across 2 consecutive shots passes.
2. A script dialogue line that no shot consumes is a `COMPILE ERROR`. A missing or empty `script.md` is a `COMPILE ERROR` when any shot has dialogue.
3. Speech units:
   - `Bạn đến trước khi thủy triều đổi.` counts 7 units.
   - `你赶在潮水转向之前来了。` counts 11 units.
   - A Japanese line counts each kana and kanji character.
   - ASCII English lines count the same as before.
   - The same text in NFC and in NFD form matches `script.md` and counts the same.
4. A Thai line without `speech_units` is a `COMPILE ERROR`. With `speech_units` set, the density check uses that value.
5. In `voiceover_post`, the video prompt keeps the spoken line, and the docs state D1.
6. Docs:
   - `directorial-vision.md`, `agents/script-breakdown.md`, `agents/qa-reviewer.md`, `assembly-and-review.md`, and `SKILL.md` describe on-camera lip movement under the voiceover.
   - `cinematic-language.md` and `agents/cinematographer.md` describe speech units, `speech_units`, and ordered dialogue consumption.
   - `SKILL.md` Stage 0 and `commands/new.md` require a voice model and `voice_id` that support the dialogue language.
**Goal:** Dialogue in any language is checked for exact wording, order, speaker, and density.
**Depends on:** Phase 4
**Invariants & Boundaries:**
- Keep `MAX_WPS = 2.5` as the ceiling in units per second.
- Never rewrite or paraphrase `script.md` text. NFC normalization applies to comparisons and counts only, and the compiled prompt keeps the shot text as written.
- Age and format checks stay English-only.
**Files:**
- Modify: `skills/film-studio/scripts/compile_film.py`
- Modify: `tests/compile-test.py`
- Modify: `skills/film-studio/references/directorial-vision.md`
- Modify: `skills/film-studio/references/cinematic-language.md`
- Modify: `skills/film-studio/references/assembly-and-review.md`
- Modify: `skills/film-studio/SKILL.md`
- Modify: `agents/script-breakdown.md`
- Modify: `agents/cinematographer.md`
- Modify: `agents/qa-reviewer.md`
- Modify: `commands/new.md`
**Tasks:**
1. Write failing tests for use cases 1 and 2. Then add the script line parser and ordered dialogue consumption.
2. Write failing tests for use cases 3 and 4. Then replace `count_words` with the D3 speech-unit counter and add `speech_units` support.
3. Write a test for use case 5. Then update the 8 doc files for use cases 5 and 6.
**Acceptance Criteria:**
- New tests cover use cases 1 to 5 and pass.
- No doc in `skills/`, `agents/`, or `commands/` says that `voiceover_post` has no on-camera lip-sync.
- `cinematic-language.md` cites Pellegrino, Coupé, and Marsico 2011, Table 1, for the speech-unit ceiling.
- All 4 verification checks pass.
**Reviewer Checklist:**
- The script parser ignores non-dialogue lines, such as inventory lines that contain a colon.
- Repeated identical lines are consumed in order and do not match an earlier line.
- Japanese text that mixes Latin words counts both parts.
**Verification Checks:**
- `python3 tests/spec-check.py`
- `python3 tests/compile-test.py`
- `python3 tests/clip-check-test.py`
- `python3 tests/agent-and-install-test.py`
