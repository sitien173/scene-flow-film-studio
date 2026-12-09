# Stage 2 and Stage 4 Hardening Design

**Status:** Confirmed on 2026-12-09. The user approved the review recommendations, answered F3 and N13, and delegated every other decision to the Coordinator.
**Context key:** `stage2-4-hardening`

## Context

A review of Stage 2, Directorial Vision, and Stage 4, Cinematic Language and Shot Selection, found 18 gaps, F1 to F18. Two independent Refract `adviser` jobs confirmed them and found 16 more, N1 to N16:

- `c29462f1-a5fc-491c-b716-efab1d9c4c50`, profile `openai`.
- `56146032-e13b-4817-ad4a-1ad893832998`, profile `google`.

The Coordinator reproduced each gap that this design marks "reproduced" with probe scripts outside the repository. The probes are not part of the deliverable.

## Gap Index

| ID | Gap | Phase |
|---|---|---|
| F1 | `rebill_ids` diffs against the last compile, so Stage 5 can skip unshot requests and underquote. | 1 |
| F2 | The `composited_i2v` start-frame prompt reuses the full video prompt with action, move, and dialogue. | 3 |
| F3 | `voiceover_post` docs claim no on-camera lip-sync while prompts carry spoken lines. | 5 |
| F4 | Every prompt states the axis owner on screen-left, and location geometry carries character positions. | 3 |
| F5 | `validate_bible` runs only after `shots.json` exists, after paid Stage 3 plates. | 2 |
| F6 | A missing `axis_owner` on scene and setup passes and prints `None on screen-left`. | 3 |
| F7 | A `t2v` shot with recurring cast compiles with no references. | 4 |
| F8 | `setup.framing` and `setup.angle` enter the prompt unchecked. | 3 |
| F9 | Docs say `letterbox` is rejected, but `FORMAT_TRAP_RE` lacks it. | 2 |
| F10 | A list in `style_tokens` crashes with `AttributeError`. | 2 |
| F11 | Eyeline direction is free text only. | 3 |
| F12 | Dialogue fidelity is a substring test with no speaker or coverage check. | 5 |
| F13 | Light-travel verbs are checked only in `lighting_states`. | 3 |
| F14 | The setup object is undocumented, and a missing `framing` prints `, ,`. | 3 |
| F15 | Stillness, turn, payoff, and same-scale cut rules have no review step. | 3 |
| F16 | Gate `vision` does not cover `bible.json`. | 2 |
| F17 | Cast validation accepts only binary gender words. | 2 |
| F18 | A missing `audio_mode` defaults to `native_dialogue`, and a missing `scale` defaults to `MS`. | 2, 3 |
| N1 | Missing reference files compile with `sha256: null`, and an empty cast `plate` drops the face reference. | 4 |
| N2 | Cast and prop prose fields skip age and format checks. | 2 |
| N3 | Gate `shots` does not bind plate bytes, `production.json`, or the compiled request set. | 1 |
| N4 | Gate `canary` accepts any earlier QA pass. | 1 |
| N5 | `approve` does not check prerequisite gates. | 1 |
| N6 | `compile_film.py` writes `production.json` without the ledger lock. | 1 |
| N7 | A `chain` shot is not marked for reshoot when its upstream take changes. | 1 |
| N8 | Costume variants of one `base_character` can have different voices. | 2 |
| N9 | A duplicate `scene_id` silently overwrites the earlier scene. | 4 |
| N10 | A string `avoid_tokens` value is joined character by character. | 2 |
| N11 | Empty dialogue `words` create a paid voice request with empty text. | 4 |
| N12 | A missing `script.md` skips the dialogue fidelity check. | 5 |
| N13 | The word counter is ASCII-only, so non-English dialogue is miscounted. | 5 |
| N14 | `silent_strip` prompts carry dialogue, and a `native_dialogue` speaker need not be in the shot. | 4 |
| N15 | `glyph_master` is required but never attached. | 4 |
| N16 | A voice model without `voice` enum options rejects every `voice_id`. | 2 |

## Decisions

### D1. Voiceover with on-camera lip movement (F3, user decision)

In `voiceover_post`, characters speak on camera and move their lips. The video prompt keeps the spoken line. The nov.ai voice model produces the audio, and Stage 6 aligns it to the shot. Sync is approximate. QA checks that the speaker visibly speaks during the line and reports gross mismatch. Docs that say "without on-camera lip-sync" change to this rule.

### D2. Adult descriptor (F17, Coordinator decision)

`gender_noun` and `face_prompt` must each contain one adult descriptor word: `man`, `woman`, `male`, `female`, `gentleman`, `lady`, or `adult`. Use `adult` for a non-binary character or when gender is not stated, for example `a non-binary adult`. The field name `gender_noun` stays for schema stability. `AGE_TRAP_RE` stays. Reason: the rule exists to signal adulthood to the model, and `adult` signals adulthood without forcing a binary gender.

### D3. Multilingual dialogue (N13, user decision: support non-English dialogue)

- Normalize `script.md` text and dialogue `words` to Unicode NFC before every comparison and count.
- Speech units: each CJK Unified Ideograph, Hiragana, or Katakana character counts as one unit. Other text counts as Unicode word tokens: runs of letters, marks, and digits, joined by `'` or `’`. ASCII English counts stay the same as today.
- The ceiling stays `MAX_WPS = 2.5` units per second. Basis: Table 1 of Pellegrino, Coupé, and Marsico, "A cross-language perspective on speech information rate", *Language* 87(3), 2011, accepted manuscript at https://www.livinglanguage.com/fulltext/pellegrino/Pellegrino_to%20appear_Language.pdf. It reports syllable rates of 5.22 syllables per second for Vietnamese, 5.18 for Mandarin, 6.19 for English, and 7.84 for Japanese in read speech. Vietnamese words and Mandarin characters are single syllables, so 2.5 units per second is about 48 percent of the measured rate for both. Japanese gets a stricter margin. This is accepted, because a strict margin only forces more shot splits.
- Thai, Lao, Khmer, and Myanmar text has no word spaces, and characters are not syllables. A dialogue row that contains such characters must carry an integer `speech_units` field, which is its syllable count. Otherwise the compiler reports a `COMPILE ERROR`. Any dialogue row may carry `speech_units`, and it overrides the automatic count.
- Prompt-facing prose fields stay in English: bible, setup, and shot fields. Only `script.md` dialogue and dialogue `words` may use another language. The age and format checks are English-only. This limit is recorded as debt.
- Stage 0 picks a voice model and `voice_id` that support the dialogue language.

### D4. Ledger-based pending work (F1, N7)

- `compile_film.py` computes `pending_ids` from `production.json` `submits`. A request is done when a submit with the same `id` and the current compiled `hash` has `state` `succeeded`, and, for `kind` `video`, `qa_status` `pass`. Every other request is pending, in compiled request order.
- A `chain` request is done only when its done submit also records `source_sha256` equal to the current SHA-256 of `clips/<chain_from>.mp4`.
- `gate_state.py record-result` stores `qa_status` on the submit record as well as in `qa_verdicts`. `gate_state.py log-submit` accepts an optional `--source-sha256 <hex>`.
- `--json` output and `build/requests.json` include `pending_ids` and `pending_count`. `--check-only --json` also prints them and writes nothing.
- Stage 5 reads `pending_ids` from `compile_film.py <film> --check-only --json` before the quote and before each batch step, and quotes and shoots only `pending_ids`. `rebill_ids` stays as the Gate 3 diff.
- `version_hash` stays out of the request hash. The OpenAI reviewer proposed adding it. That is rejected, because every finished clip would need a reshoot after any model drift.

### D5. Gates bind the compiled request set (N3, N4, N5)

- `approve --gate shots` and `approve --gate canary` also store `request_digest`. This is the SHA-256 of the canonical JSON of the sorted `[id, hash]` pairs from an in-process `compile_project(film_dir, check_only=True)`. `check` recomputes the digest. A mismatch or a compile failure leaves the gate open with a reason.
- `approve --gate canary` requires at least one `video` request in the current compiled set that is done under D4.
- `approve` requires its prerequisite gates to pass `check`. `vision` needs `script`. `shots` needs `script` and `vision`. `canary` needs `shots`.

### D6. Ledger lock (N6)

`compile_film.py` reads and writes `production.json` inside `gate_state.production_lock` whenever it writes files. Reuse the lock from `gate_state.py`. Do not copy it.

### D7. Bible preflight (F5, F16, F9, F10, N2, N8, N10, N16, F18 audio)

- A new flag `compile_film.py <film> --bible-only [--json]` validates `production.json`, `models.json`, and `bible.json` without `shots.json`. It writes nothing. `--check-only` keeps its meaning.
- The bible check covers these items:
  - The type of every field. `style_tokens` is a string, and `avoid_tokens` is a list of strings.
  - Format and age checks on every prose field of cast and props.
  - The D2 adult descriptor.
  - Voice fields per `audio_mode`.
  - Identical `voice_id` and `voice_descriptor` across one `base_character`.
- Every malformed input is reported as a `COMPILE ERROR`, with no traceback. Malformed JSON is reported the same way.
- `FORMAT_TRAP_RE` adds `letterbox`. The check applies to positive prose fields, never to `avoid_tokens`.
- A missing or invalid `audio_mode` is a `COMPILE ERROR`. There is no default.
- If the voice model's `voice` param has no enum options, skip the membership check, but still require a non-empty `voice_id`.
- The director runs `--bible-only` before Gate 2. The main session runs it before the first Stage 3 plate. Gate `vision` keeps its file set, because Stage 3 and Stage 4 must edit `bible.json`.

### D8. Prompt assembly and staging (F2, F4, F6, F8, F11, F13, F14, F15, F18 scale)

- The `composited_i2v` start-frame prompt contains style, setting, geometry, cast, setup scale, angle, framing, the D8 axis phrase, `start_state`, and avoid. It omits the camera move, the action, the dialogue, and the acoustics. `start_state` is required for `composited_i2v`.
- Location `geometry` is room-relative and people-free. Character positions go in setup `framing` or shot `start_state`. The docs and the director and cinematographer agents change to match.
- The axis phrase `<axis_owner> holds screen-left` appears only when a shot's `primary_subject` or `secondary_cast` matches the axis owner by cast key or by `base_character`.
- `axis_owner` must be a non-empty string on every scene and every setup. It may name a focal anchor that is not cast.
- The setup object is documented with these fields:
  - `location`, `plate_key`, and `optics`.
  - `scale`: required, with no default.
  - `angle`: required. Allowed values are `eye_level`, `low_angle`, `high_angle`, and `top_down`.
  - `axis_owner`.
  - `framing`: a required non-empty string that passes the format, age, and vanish checks.
  - `eyeline`: optional. Allowed values are `screen_left` and `screen_right`.
- When `eyeline` is set, the prompt says `looking toward screen-left` or `looking toward screen-right`. A shot needs `scale` in `MCU`, `CU`, `ECU`, or `OTS` and a cast `primary_subject` for the eyeline check. The check requires `screen_right` when that subject matches the axis owner, and `screen_left` otherwise.
- Docs recommend a location prefix for setup names, such as `WORKSHOP_A_WIDE`. The compiler does not enforce it.
- A light-journey check runs on `action` and `start_state`. It rejects a light noun followed in the same clause by a travel verb. Light nouns: `light`, `sunlight`, `daylight`, `moonlight`, `lamplight`, `shadow`, `beam`, `glow`, `shaft`, and their plurals. Travel verbs are the `LIGHT_TRAVEL_RE` verbs. `Mara rises from the bench` must pass.
- The cinematographer report adds a table that maps the treatment's stillness, turn, and payoff beats to shot IDs. The table also lists each adjacent same-setup cut on the same subject. The compiler adds no check for these editorial rules.

### D9. Shot input validation (F7, N1, N9, N11, N14, N15)

- A `t2v` shot with `primary_subject` or `secondary_cast` is a `COMPILE ERROR`.
- Every reference path and every `i2v` `initial_frame` must exist as a file at compile time. Start frames that later requests generate are exempt.
- An `r2v` or `composited_i2v` shot whose `primary_subject` cast entry has an empty `plate` is a `COMPILE ERROR`.
- A duplicate `scene_id`, a scene without `scene_id`, or a duplicate JSON object key in any input file is a `COMPILE ERROR`.
- Empty dialogue `words` is a `COMPILE ERROR`.
- Dialogue in a `silent_strip` film is a `COMPILE ERROR`.
- In `native_dialogue`, each speaker must be the shot's `primary_subject` or be in its `secondary_cast`, matched by cast key or `base_character`. `voiceover_post` allows an off-screen speaker.
- If a prop has `has_text: true`, its `glyph_master` is attached after its sheet and counts toward `max_reference_images`.

### D10. Dialogue fidelity (F12, N12)

- `script.md` is required and non-empty when any shot has dialogue.
- A script dialogue line has the form `Name: words` or `Name [ ... ]: words`. `Name` must equal a cast key or a `base_character` in `bible.json`. All other lines are ignored.
- The compiler reads dialogue rows across shots in `shots.json` order. The rows consume parsed script lines in order. Each row takes the next contiguous span of the current line, and the speaker must match by cast key or `base_character`. A line is complete when its consumed spans, with whitespace removed, equal the line with whitespace removed. Then the next row starts the next line.
- A mismatch is a `COMPILE ERROR` that names the expected next text.
- A script line that remains unconsumed at the end is a `COMPILE ERROR`.

## Invariants

- `skills/film-studio/scripts/*.py` use the Python 3.11+ standard library only.
- The 5 manifests keep one identical version. This plan does not change the version.
- Root `agents/*.md` frontmatter holds only `name`, `description`, and `model: inherit`. The files contain no `'''`, and no agent calls nov.ai tools.
- No `.agents/` directory at the repository root. No literal API key in any file. No test calls nov.ai or any network service.
- Existing request hash inputs stay the same, except where D3 and D9 change the compiled params on purpose.
- Every phase leaves the 4 checks from AGENTS.md passing.

## Out of Scope

- Automatic lip-sync measurement.
- Changes to Stages 0, 1, 3, and 6 beyond the doc lines that D1, D3, D4, and D7 name.
- Non-English age and format checks.
- Migration tools for existing film projects.
- A version bump.
- The stale `docs/plans/film-studio-plugin/` plan.

## Debt Recorded at Design

- Age and format checks match English text only. Prompt prose must stay in English. Owner: user.
- The 2.5 units per second ceiling is a conservative proxy. Real speech fit is known only after voice generation. Owner: user.
