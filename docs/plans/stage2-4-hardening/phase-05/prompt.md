# Phase 5: Dialogue fidelity, multilingual units, and voiceover lip policy

## Goal & Outcome
- Plan Goal: Enforce the Stage 2 and Stage 4 contracts of the film-studio plugin and add multilingual dialogue, per DESIGN.md.
- Phase Outcome: Dialogue in any language is checked for exact wording, order, speaker, and density. `voiceover_post` keeps on-camera lip movement. Design decisions D1, D3, and D10 apply.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/stage2-4-hardening/phase-05/base`
- Design: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/DESIGN.md`. Read the decisions that this phase names. The design is the source of truth for behavior.
- Plan: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/PLAN.md`, section "Phase 5".
- Project rules: `/home/ngosi/projects/scene-flow-film-studio/AGENTS.md`.
- Prior State: Phases 1 to 4 are complete at commit `78cd250`. Phase 4 added `_validate_shots_doc`, `_validate_dialogue_types`, reference path safety, the empty-words and `silent_strip` dialogue errors, and the on-screen speaker check for `native_dialogue`. `tests/compile-test.py` has 137 tests.
- Code Context:
  - `skills/film-studio/scripts/compile_film.py` (line numbers at the phase base `78cd250`):
    - Line 72: `MAX_WPS = 2.5`. Line 129: `count_words(text)` counts `re.findall(r"[A-Za-z0-9']+", text)`. It is the only word counter, and only the dialogue density check uses it.
    - Line 759: `_read_script_text(path)` returns `""` when `script.md` is not a file, and gives `script.md is not valid UTF-8: ...` for bad bytes. Lines 1372-1377: `script.md` is read only when the mode is not `--bible-only`. Keep that rule.
    - Line 781: `_base_key(key, cast)` returns the `base_character` of a cast key (exact string), or the key when the field is missing or `null`. Line 789: `matches_axis_owner(subject, axis_owner, cast)` compares base keys.
    - Line 968: `_validate_dialogue_types(entity, rows, errors)` checks dialogue row types before the shot loop (called from `_validate_shots_doc` at line 1016). Add the `speech_units` type check here.
    - Line 1447: `missing_voice_reported`. Line 1449: the shot loop `for shot_index, shot in enumerate(shots_list)`.
    - Lines 1589-1641: dialogue rows per shot. Line 1632: `if script_text and wds not in script_text` is the current verbatim check (substring only, no order, no speaker, skipped when `script.md` is missing or empty). Line 1634: `spoken_words += count_words(wds)`. Lines 1637-1641: the density error `... wps exceeds 2.5 wps ...`.
    - Lines 1675-1681: `slot_dialogue` keeps the formatted spoken lines (`<speaker> says, <delivery>: "<words>"`) in every audio mode with dialogue, including `voiceover_post`. Line 1889: `vid_params["audio"] = audio_mode == "native_dialogue"`, so `voiceover_post` video stays `audio: false`. Keep both.
    - Lines 1941-1979: `voiceover_post` emits one `voice` request per dialogue row with `text` set to the row words as written.
  - `tests/compile-test.py`: `SAMPLE_SCRIPT` (line 260) has one dialogue line, `Mara: You came before the tide turned.`. The sample shot `ka01` consumes it in its single dialogue row. Tests at lines 398, 1306, 1641, 1707, 3078, 4280, 4374, and 5270 append script lines or dialogue rows. Line 1213 `bad_wps` and line 1281 expect the substring `wps` in the density error.
  - Docs that state the old voiceover rule: `skills/film-studio/references/directorial-vision.md` line 46 ("runs without on-camera lip-sync") and `agents/script-breakdown.md` line 28 ("without on-camera lip-sync"). Lip-sync QA text: `agents/qa-reviewer.md` lines 18-19, `skills/film-studio/references/assembly-and-review.md` lines 29 and 38, `skills/film-studio/SKILL.md` lines 81, 181, and 190. Stage 0 voice model choice: `SKILL.md` line 106 and `commands/new.md` line 10.

## Invariants & Boundaries
- Preserve:
  - Keep `MAX_WPS = 2.5` as the ceiling, now in speech units per second.
  - Never rewrite or paraphrase `script.md`. NFC normalization applies to comparisons and counts only. The compiled prompt and the `voice` request `text` keep the shot words as written.
  - For the existing valid test fixtures, the compiled prompts, `build/requests.json`, and every request hash stay byte-identical.
  - Age and format checks stay English-only. Prompt-facing prose fields stay English.
  - `voiceover_post` video keeps `audio: false` and keeps the spoken line in the prompt.
  - All Phase 1 to 4 behavior stays: `pending_ids`, `request_digest`, the production lock, the `--check-only` and `--bible-only` no-write rules, `--bible-only` never reads `script.md` or `shots.json`, bible, setup, and shot input validation, reference path safety, and the Phase 4 dialogue row checks.
  - `compile_film.py` stays Python 3.11+ standard library only. Root `agents/*.md` frontmatter keeps only `name`, `description`, and `model: inherit`, contains no `'''` sequence, and never calls nov.ai tools.
- Out of Scope:
  - Language detection, translation, and non-English age or format checks.
  - Automatic lip-sync measurement. QA stays visual.
  - `gate_state.py`, `clip_check.py`, `tests/spec-check.py`, and every file that the Files list does not name.

## Files
Allowed production and test paths:
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py`
- `/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/directorial-vision.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/cinematic-language.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/assembly-and-review.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/SKILL.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/script-breakdown.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/cinematographer.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/qa-reviewer.md`
- `/home/ngosi/projects/scene-flow-film-studio/commands/new.md`

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-05/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-05/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `.handover.md`, `prompt.md`, other phases, dependencies, or secrets.
- Do not read or print the `NOVAI_API_KEY` environment variable. Do not call nov.ai MCP tools or any network service.
- Do not commit, stash, reset, or change Git refs. The Coordinator owns Git.

## Tasks
Coordinator decisions that apply to all tasks:
- C1. `silent_strip` skips ordered consumption and the unconsumed-line check. Phase 4 already rejects dialogue rows in `silent_strip`, and its `script.md` lines can feed captions.
- C2. After the first ordered-consumption error, stop the consumption checks for the rest of the compile and skip the unconsumed-line check. This prevents a cascade of errors from one bad row. Other checks continue.
- C3. Error texts. Keep these exact forms:
  - `script.md is missing or empty, but shot '<sid>' has dialogue` (once, for the first shot with dialogue).
  - `shot '<sid>' dialogue row <n> does not match script.md; expected <Name>: "<remaining text of the current line>"` (wrong text, skipped text, wrong order, or wrong speaker).
  - `shot '<sid>' dialogue row <n> has no script.md dialogue line left to consume`.
  - `script.md line <k> is not consumed by any shot: <Name>: "<remaining text>"` (`<k>` is the 1-based line number in `script.md`; one error per unconsumed line).
  - `shot '<sid>' dialogue row <n> needs speech_units, because Thai, Lao, Khmer, and Myanmar text has no word spaces`.
  - `shot '<sid>' dialogue row <n> field speech_units must be a positive integer` (type stage, before the shot loop; `bool` is not an integer).
  - `shot '<sid>' dialogue density <x.xx> units/s exceeds 2.5 units/s (<n> speech units in <dur>s); split across shots without rewriting script.md`.

### Task 1: Script parser and ordered dialogue consumption (D10, use cases 1 and 2)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Parse `script.md` into dialogue lines. A dialogue line has the form `Name: words` or `Name [ ... ]: words`. The bracket part can contain a colon, for example `Mara [VO, delivery: calm]: words`. After NFC normalization and stripping, `Name` must equal a cast key or a `base_character` value in `bible.json`. Ignore every other line: headings, prose, and lines such as `Props: chronometer, loupe` whose name is not a cast key or `base_character`. Keep the 1-based file line number of each parsed line.
3. When any shot has a dialogue row and `script.md` is missing or has only whitespace, report the C3 error.
4. Consume the parsed lines in order. Read dialogue rows across shots in `shots.json` order and in row order. Compare after NFC normalization with all whitespace removed. Each row must be a prefix of the remaining part of the current line, and its speaker must match the line `Name`: equal strings, or `_base_key(speaker) == Name`, or equal base keys when `Name` is a cast key. When the consumed parts equal the whole line, the next row starts the next line. A row cannot finish one line and start the next.
5. Repeated identical lines are consumed in order. A row never matches an earlier, already consumed line.
6. Tests: wrong speaker, skipped text, out-of-order rows, an extra row, a long line split across 2 consecutive shots (passes), a repeated identical line consumed twice in order (passes), an unconsumed line, a partly consumed line, an inventory line with a colon (ignored), a `[VO, delivery: ...]` bracket line (passes), a `base_character` name in `script.md` with a costume cast key as speaker (passes), missing `script.md` and empty `script.md` with dialogue, and `silent_strip` with dialogue lines in `script.md` and no dialogue rows (passes). Run each error test in `--check-only` and in the writing compile.
7. Existing tests that append `script.md` lines that no shot consumes, or add rows out of order, must be updated so they test only their own subject. Record each fixture change and its reason in `notes.md`.

### Task 2: Speech units and `speech_units` (D3, use cases 3 and 4)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Replace `count_words` with `count_speech_units(text)`. Remove `count_words` if nothing else uses it. Rules, after NFC normalization:
   - A letter character (Unicode category `L*`) whose `unicodedata.name` starts with `CJK UNIFIED IDEOGRAPH`, `CJK COMPATIBILITY IDEOGRAPH`, `HIRAGANA`, `KATAKANA`, or `HALFWIDTH KATAKANA` counts 1 unit and ends any open word token.
   - Other characters of category `L*`, `M*`, or `N*` form word tokens. `'` and `’` join 2 word characters into one token. Each word token counts 1 unit. All other characters end a token and count 0.
   - ASCII English counts stay as before for normal text. Test the existing fixture lines.
3. Expected counts: `Bạn đến trước khi thủy triều đổi.` is 7 units. `你赶在潮水转向之前来了。` is 11 units. A Japanese line counts each kana and kanji character, and a Latin word in it, such as `OK`, counts 1 more. The NFC and NFD forms of the same text count the same and match the same `script.md` line.
4. A dialogue row that contains a Thai, Lao, Khmer, or Myanmar character (`unicodedata.name` starts with `THAI`, `LAO`, `KHMER`, or `MYANMAR`) must carry `speech_units`. Otherwise report the C3 error. Any row may carry `speech_units`, and its value replaces the automatic count. Validate the type in `_validate_dialogue_types`.
5. The density check sums the row units of the shot and compares the sum per second with `MAX_WPS`. Use the C3 density error text. Update the existing `bad_wps` test expectation to the new text.
6. Tests: the counts in step 3, a Thai row without `speech_units` (error), a Thai row with `speech_units` (the density check uses that value: one value that passes and one that fails), a wrong `speech_units` type, and an NFD Vietnamese row that matches an NFC `script.md` line.

### Task 3: Voiceover lip policy and docs (D1, D3, D10, use cases 5 and 6)
1. Write a test for use case 5: in `voiceover_post`, the compiled video prompt of `ka01` contains `Mara says, quiet, measured: "You came before the tide turned."`, and the video request sets `audio` to `false` when the video model has an `audio` param.
2. D1 docs. Characters speak on camera and move their lips in `voiceover_post`. The video prompt keeps the spoken line. The nov.ai voice model makes the audio, and Stage 6 aligns it to the shot. Sync is approximate. QA checks that the speaker visibly speaks during the line and reports a gross mismatch. Update `directorial-vision.md`, `agents/script-breakdown.md`, `agents/qa-reviewer.md`, `assembly-and-review.md`, and `SKILL.md`. After this task, no file in `skills/`, `agents/`, or `commands/` says that `voiceover_post` has no on-camera lip-sync or lip movement.
3. D3 and D10 docs in `cinematic-language.md` and `agents/cinematographer.md`: speech units and the counting rules, the 2.5 units per second ceiling, `speech_units` for Thai, Lao, Khmer, and Myanmar, the `script.md` dialogue line form, and ordered consumption with the split-line rule. `cinematic-language.md` cites the basis: Pellegrino, Coupé, and Marsico, "A cross-language perspective on speech information rate", *Language* 87(3), 2011, Table 1, accepted manuscript at https://www.livinglanguage.com/fulltext/pellegrino/Pellegrino_to%20appear_Language.pdf. State the measured syllable rates from DESIGN.md D3 exactly: 5.22 syllables per second for Vietnamese, 5.18 for Mandarin, 6.19 for English, and 7.84 for Japanese, in read speech. State that prompt-facing prose stays English and that the age and format checks are English-only.
4. `SKILL.md` Stage 0 and `commands/new.md`: require a voice model and a `voice_id` that support the dialogue language.

## Done When
- New tests cover use cases 1 to 5 and the Reviewer Checklist in PLAN.md Phase 5, and all pass.
- No doc in `skills/`, `agents/`, or `commands/` says that `voiceover_post` has no on-camera lip-sync.
- `cinematic-language.md` cites Pellegrino, Coupé, and Marsico 2011, Table 1, for the speech-unit ceiling.
- The compiled prompts and request hashes of the existing valid fixtures do not change.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py` (Baseline: exit 0, 83 `OK` lines, 0 `BAD` lines)
  - `python3 tests/compile-test.py` (Baseline: exit 0, `Ran 137 tests`, `OK`. More tests are expected after this phase.)
  - `python3 tests/clip-check-test.py` (Baseline: exit 0, `Ran 11 tests`, `OK`)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0, `Ran 2 tests`, `OK`)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`. Write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-05/`. Leave Coordinator skills and Refract job submission to the Coordinator.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-05/journal.md`, then return that block and the matching status line from `erp.md`.
