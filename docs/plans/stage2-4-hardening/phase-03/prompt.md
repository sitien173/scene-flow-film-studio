# Phase 3: Prompt assembly and staging

## Goal & Outcome
- Plan Goal: Enforce the Stage 2 and Stage 4 contracts of the film-studio plugin and add multilingual dialogue, per DESIGN.md.
- Phase Outcome: Compiled prompts carry only the staging that each shot needs, and setup data is complete and checked. Design decision D8 applies.

## Context & Architecture
- Code root: `/home/ngosi/projects/scene-flow-film-studio` | Records root: `/home/ngosi/projects/scene-flow-film-studio` | Branch: `main` | Base: `refs/plans/stage2-4-hardening/phase-03/base`
- Design: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/DESIGN.md`. Read the decisions that this phase names. The design is the source of truth for behavior.
- Plan: `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/PLAN.md`, section "Phase 3".
- Project rules: `/home/ngosi/projects/scene-flow-film-studio/AGENTS.md`.
- Prior State: Phases 1 and 2 are complete at commit `46fadb8`. Phase 1 added ledger-based `pending_ids`, `request_digest` gates, and the production lock. Phase 2 added `--bible-only`, the single JSON loader `_load_json_object`, bible type checks, `ADULT_DESCRIPTOR_RE`, and `base_character` voice parity. `tests/compile-test.py` has 51 tests.
- Code Context:
  - `skills/film-studio/scripts/compile_film.py` (line numbers at the phase base):
    - Line 18: `LIGHT_TRAVEL_RE` (travel verbs). Line 26: `VANISH_TRAP_RE`. Line 38: `VALID_SCALES`. Lines 30-37: `VALID_MOVES`.
    - `validate_bible(bible, errors, *, audio_mode, voice_options, voice_model_id) -> bool` returns `has_type_error`. Type errors raise `CompileFailure` before the shot loop. It type-checks `setups` only as an object of objects. Phase 2 base_character rule: the group key is the exact `base_character` string, and the cast key only when the field is missing or `null`.
    - `--bible-only` runs `validate_bible` without `shots.json`.
    - Lines 985-1050: shot loop start. Line 1016: setup and scene `axis_owner` equality check. Line 1021: `scale = str(setup.get("scale", "MS"))` default. Lines 1024-1026: `optics` format check.
    - Lines 1051-1074: `primary_subject` and `secondary_cast` prose.
    - Lines 1100-1110: `start_state` and `action` with format, age, and vanish checks.
    - Lines 1155-1196: 8-slot prompt assembly. Line 1158: `{style_tokens}. {optics}.` leaves an empty sentence when `optics` is empty. Lines 1166-1169: setup slot with `setup.get('angle', 'eye_level')` default, `setup.get('framing', '')` (gives `, ,` when blank), and `{scene.get('axis_owner')} on screen-left` (gives `None on screen-left` when missing). Lines 1192-1196: `MAX_PROMPT_CHARS` check.
    - Lines 1246-1302: `composited_i2v`. Line 1274: the `<sid>_start` image request uses the full video `prompt`, which includes the camera move, action, dialogue, and acoustics.
    - Line 1441: `compiled_prompts.append((sid, prompt))`. Line 1474: `shot_count = len(compiled_prompts)`.
  - `tests/compile-test.py`: `sample_bible()` line 114 (location `geometry` ends with `Mara seated screen-left`; setups `A_WIDE` and `C_CU_MARA`), `sample_shots()` (scene `sc01` with `axis_owner` `Mara`; `ka02` is `composited_i2v` with `start_state`), `write_project_fixtures`, `run_py`. The module imports `compile_film` directly.
  - Docs: `agents/director.md` line 17 and `skills/film-studio/references/world-and-cast.md` line 41 tell authors to put "who owns screen-left" in `geometry`. `world-and-cast.md` line 60 example geometry ends with `Mara seated screen-left`. `skills/film-studio/references/cinematic-language.md` lines 9-11 (axis and eyelines), 33 (named setups), 79 ("gender-explicit prose"). `agents/cinematographer.md` "Cinematography Rules" and "Verification Before Returning". `commands/shots.md` step 3.

## Invariants & Boundaries
- Preserve:
  - Keep the 8-slot order and the full-frame prefix of the video prompt: style, setting, geometry, cast, setup, action, dialogue, avoid.
  - Keep `MAX_PROMPT_CHARS = 1400`.
  - Do not add compiler checks for stillness, turn, payoff, or same-scale cuts. These are editorial rules in docs only.
  - `shot_count` stays the number of shots. Do not add the start-frame prompt to `compiled_prompts`.
  - All Phase 1 and Phase 2 behavior stays: `pending_ids`, `request_digest`, the production lock, `--check-only` and `--bible-only` no-write rules, the single JSON loader, and bible type checks.
  - `compile_film.py` stays Python 3.11+ standard library only. Root `agents/*.md` frontmatter keeps only `name`, `description`, and `model: inherit`, contains no `'''` sequence, and never calls nov.ai tools.
- Out of Scope:
  - Shot input validation: `t2v` cast, reference file existence, empty plates, duplicate scenes and JSON keys, empty dialogue words, `silent_strip` dialogue, `native_dialogue` speaker presence, glyph masters. Phase 4 owns them.
  - Dialogue units, multilingual counts, voiceover lip policy, and ordered dialogue. Phase 5 owns them.
  - A compiler check that geometry is people-free. D8 changes docs and fixtures only.
  - `gate_state.py`, `SKILL.md`, and every file that the Files list does not name.

## Files
Allowed production and test paths:
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/scripts/compile_film.py`
- `/home/ngosi/projects/scene-flow-film-studio/tests/compile-test.py`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/cinematic-language.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/world-and-cast.md`
- `/home/ngosi/projects/scene-flow-film-studio/skills/film-studio/references/directorial-vision.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/cinematographer.md`
- `/home/ngosi/projects/scene-flow-film-studio/agents/director.md`
- `/home/ngosi/projects/scene-flow-film-studio/commands/shots.md`

Worker-owned phase records:
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-03/notes.md` (append `## Task <M>` blocks)
- `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-03/journal.md` (append `# EXTERNAL RESPONSE` under `## Implementation Response`)

Read-only / Forbidden:
- Do not edit `PLAN.md`, `DESIGN.md`, `.handover.md`, `prompt.md`, other phases, dependencies, or secrets.
- Do not read or print the `NOVAI_API_KEY` environment variable. Do not call nov.ai MCP tools or any network service.
- Do not commit, stash, reset, or change Git refs. The Coordinator owns Git.

## Tasks
### Task 1: Start-frame prompt and axis phrase (use cases 1 and 2)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. `start_state` is required for `composited_i2v`. A missing or blank `start_state` gives `shot '<sid>' field start_state is required for composited_i2v`.
3. Build a separate start-frame prompt for the `<sid>_start` image request. It contains, in this order:
   - the style slot, the same as the video prompt,
   - `Setting: <description>; <lighting state>.` with no acoustics text,
   - the geometry slot,
   - the cast slot,
   - `Setup <setup_id>: <scale>, <angle>, <framing>` plus the axis phrase and the eyeline phrase when they apply, ending with `.`, and no camera move,
   - `Start state: <start_state>.`,
   - the avoid slot.
   It contains no camera move text, no `Action:` slot, no action text, no `Dialogue:` slot, and no acoustics text. Apply `MAX_PROMPT_CHARS` to it with an error that names the shot and `start-frame prompt`. The video prompt keeps its 8 slots.
4. Axis phrase, D8: the video setup slot and the start-frame setup slot contain `<axis_owner> holds screen-left` only when the shot `primary_subject` or a `secondary_cast` entry matches the scene `axis_owner`. Otherwise they contain no axis phrase. Remove the old `<axis_owner> on screen-left` text.
   - Matching rule: resolve each side to a base key. For a cast key, the base key is its `base_character` under the Phase 2 rule: the exact string, or the cast key when the field is missing or `null`. For an `axis_owner` that is not a cast key, the base key is the `axis_owner` string. The two sides match when the base keys are equal. So `Mara_coat` with `base_character` `Mara` matches `axis_owner` `Mara`. Put this rule in one helper and reuse it, because Phase 4 will use it for speaker checks.
5. Tests: the `composited_i2v` start request prompt in `build/requests.json` contains `Start state:` and `Avoid:`, and does not contain `camera`, `Action:`, `Dialogue:`, the action text, or `quiet room acoustics`. A shot without a matching cast has no `holds screen-left`. A shot with `Mara_coat` as `primary_subject` in a scene with `axis_owner` `Mara` has `Mara holds screen-left`. Request hashes of non-`composited_i2v` start frames and of `i2v` and `chain` start frames do not depend on the new start-frame prompt.

### Task 2: Setup fields, eyeline, and light journey (use cases 3 to 6)
1. Write failing tests first. Record RED evidence in `notes.md`.
2. Scenes: every scene in `shots.json` `scenes` needs `axis_owner` as a non-empty string. The error names the scene and the field, for example `scene 'sc01' field axis_owner must be a non-empty string`.
3. Setups: validate every setup in `bible.json` `setups` inside `validate_bible`, so `--bible-only` also checks them. Each error names the setup and the field.
   - `location`: required non-empty string.
   - `plate_key` and `optics`: optional strings. `optics` keeps its format check.
   - `scale`: required, one of `VALID_SCALES`. Remove the `"MS"` default.
   - `angle`: required, one of `eye_level`, `low_angle`, `high_angle`, `top_down`. Remove the `eye_level` default.
   - `axis_owner`: required non-empty string. It may name a focal anchor that is not cast.
   - `framing`: required non-empty string. Run `FORMAT_TRAP_RE`, `AGE_TRAP_RE`, and `VANISH_TRAP_RE` on it.
   - `eyeline`: optional, one of `screen_left` and `screen_right`.
   - A wrong JSON type for any of these fields is a type error, so the compile stops before the shot loop.
4. Style slot: when `optics` is empty, omit it and leave no empty sentence such as `. .`.
5. Eyeline, D8: when `eyeline` is set, the setup slot of the video prompt and of the start-frame prompt says `looking toward screen-left` or `looking toward screen-right`. The check applies when `eyeline` is set, the setup `scale` is `MCU`, `CU`, `ECU`, or `OTS`, and the shot has a cast `primary_subject`. It requires `screen_right` when the `primary_subject` matches the axis owner under the Task 1 rule, and `screen_left` otherwise. The error names the shot, the setup, and the field.
6. Light journey, D8: run a light-journey check on `action` and `start_state`. It rejects a light noun followed in the same clause by a `LIGHT_TRAVEL_RE` travel verb.
   - Light nouns: `light`, `sunlight`, `daylight`, `moonlight`, `lamplight`, `shadow`, `beam`, `glow`, `shaft`, and their plurals, as whole words.
   - Same clause: at most 3 words between the noun and the verb, no `.`, `,`, `;`, `:`, `!`, or `?` between them, and none of the words `and`, `but`, `or`, `while`, `as`, `when`, `then`, `before`, `after`, `until`, `so` between them.
   - Must fail: `sunlight sweeps across the bench`, `the lamp's glow creeps toward the door`, `a shaft of light travels down the wall`.
   - Must pass: `Mara rises from the bench`, `the lamp light stays steady while Mara rises`, `Mara stands in the light, then rises`.
   - The error names the shot and the field.

### Task 3: Fixtures and docs (use case 7)
1. Make the location `geometry` in test fixtures people-free. Remove `Mara seated screen-left` from `sample_bible()` and every other fixture. Put character positions in setup `framing` or shot `start_state`. Add a test that compiles the sample project and asserts that no compiled video or start-frame prompt contains `None on screen-left` or `, ,`, and that no `Geometry:` slot contains a cast key.
2. `agents/director.md` line 17 and `world-and-cast.md` line 41: geometry is a room-relative, people-free left-to-right inventory of furniture, doors, windows, and light-source side. Character positions go in setup `framing` or shot `start_state`. Remove "who owns screen-left" from geometry. Fix the `world-and-cast.md` example geometry on line 60. `directorial-vision.md`: say that geometry is people-free where it describes `geometry`.
3. `cinematic-language.md`:
   - Add a setup object schema with all 8 fields: `location`, `plate_key`, `optics`, `scale`, `angle`, `axis_owner`, `framing`, `eyeline`. Give each field its type, whether it is required, and its allowed values.
   - Recommend a location prefix for setup names, such as `WORKSHOP_A_WIDE`. State that the compiler does not enforce it.
   - Document the axis phrase rule, the eyeline rule, the light-journey rule, `start_state` as required for `composited_i2v`, and the start-frame prompt contents.
   - Line 79: replace "gender-explicit prose" with prose that carries the D2 adult descriptor from `gender_noun`.
4. `agents/cinematographer.md`: require all setup fields from the schema. Add to the report a table that maps the treatment stillness, turn, and payoff beats to shot IDs, and that lists each adjacent cut with the same setup on the same subject. State that the compiler does not check these editorial rules.
5. `commands/shots.md` step 3: present the beat and same-setup cut table with the shot plan at Gate 3.

## Done When
- New tests cover use cases 1 to 6 and the Task 3 prompt-hygiene test, and all pass.
- No compiled prompt in the test suite contains `None on screen-left`, `, ,`, or a cast key in the `Geometry:` slot.
- `cinematic-language.md` has a setup object schema with all 8 fields.
- Every new error message names the entity and the field.
- Run from `/home/ngosi/projects/scene-flow-film-studio`:
  - `python3 tests/spec-check.py` (Baseline: exit 0, 83 `OK` lines, 0 `BAD` lines)
  - `python3 tests/compile-test.py` (Baseline: exit 0, `Ran 51 tests`, `OK`. More tests are expected after this phase.)
  - `python3 tests/clip-check-test.py` (Baseline: exit 0, `Ran 11 tests`, `OK`)
  - `python3 tests/agent-and-install-test.py` (Baseline: exit 0, `Ran 2 tests`, `OK`)

## Rules
Read and follow these bundled contracts:
- Contract: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/worker-contract.md`
- Response: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/erp.md`
- Notes: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/notes-template.md`
- Journal: `/home/ngosi/.claude/plugins/cache/refract/refract/4.1.5/shared/journal-template.md`

Role boundary: You are the phase implementer, not Coordinator. Edit code only in `/home/ngosi/projects/scene-flow-film-studio`. Write phase records only under `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-03/`. Leave Coordinator skills and Refract job submission to the Coordinator.

## Response Format
Append the complete `# EXTERNAL RESPONSE` block to `/home/ngosi/projects/scene-flow-film-studio/docs/plans/stage2-4-hardening/phase-03/journal.md`, then return that block and the matching status line from `erp.md`.
