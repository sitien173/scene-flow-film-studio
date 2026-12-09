# Cinematic Language and Shot Selection

Reference module for Stage 4 of [`../SKILL.md`](../SKILL.md). Used by `cinematographer` (`agents/cinematographer.md`) to turn `<film>/script.md`, `<film>/treatment.md`, `<film>/bible.json`, and `<film>/models.json` into named setups and `<film>/shots.json` before running [`../scripts/compile_film.py`](../scripts/compile_film.py).

## 1. Spatial Geography and the 180-Degree Axis Law

Audience orientation across cuts depends on consistent screen direction:

1. **Declare `axis_owner` per scene:** Every entry in `shots.json["scenes"]` carries `axis_owner` as a non-empty string naming the character or focal anchor owning **screen-left** (`"axis_owner": "Mara"`). The opposing subject owns **screen-right**. The anchor may be an object that is not in `bible.cast`.
2. **Match setups to `axis_owner`:** Every named camera setup in `bible.json["setups"]` used within that scene must carry the identical `axis_owner` (`compile_film.py` rejects mismatches).
3. **Preserve eyelines across reverse cuts:** When Mara owns screen-left, her close-up (`C_CU_MARA`) looks screen-right (`looking toward screen-right`), and the reverse close-up on Visitor (`C_CU_VISITOR`) looks screen-left (`looking toward screen-left`), each paired with its matching chained location plate (`wide` vs `reverse`). Set `eyeline` on the setup (`screen_left` or `screen_right`) so the compiler writes the direction into the prompt.
4. **Axis phrase:** The setup slot of the video prompt and of the start-frame prompt contains `<axis_owner> holds screen-left` only when the shot `primary_subject` or a `secondary_cast` entry matches the scene `axis_owner`. A cast key matches by its `base_character`, so `Mara_coat` with `base_character` `Mara` matches `axis_owner` `Mara`. Otherwise the slot has no axis phrase.
5. **Eyeline rule:** When a setup sets `eyeline`, the setup slot says `looking toward screen-left` or `looking toward screen-right`. When the setup `scale` is `MCU`, `CU`, `ECU`, or `OTS` and the shot has a cast `primary_subject`, `compile_film.py` requires `screen_right` if that subject matches the axis owner and `screen_left` otherwise.

## 2. Closed Shot-Scale Vocabulary and Cut Progression

Every setup in `bible.json["setups"]` selects from seven canonical shot scales (`VALID_SCALES` in `compile_film.py`):

| Scale | Framing | Dramatic Purpose |
|---|---|---|
| `WS` | Full environment + full body blocking | Establish geography, isolation, or physical distance between characters |
| `MS` | Waist-up single or two-shot | Physical interaction, gesture, and balanced conversational exchange |
| `MCU` | Chest-up portrait | Shift focus from environment mechanics onto spoken subtext |
| `CU` | Head and shoulders | Emotional turn, withheld reaction, or decisive line delivery |
| `ECU` | Eyes, fingers, or micro-detail | Peak sensory tension or tactile mechanism |
| `OTS` | Over listener's shoulder onto speaker | Lock spatial relationship in two-handers while keeping one face-bearing reference |
| `INSERT` | Dedicated prop or mechanism framing | Clarify plot mechanics cleanly without actor-prop physics collisions |

**Editorial Cut Discipline:**
- Progress shot scale deliberately across a scene (`WS -> MS -> OTS -> CU -> INSERT -> MCU`). Avoid cutting between two shots of identical scale and angle on the same subject, which reads as an accidental jump cut.
- Reserve `CU` and `ECU` for the scene's emotional turn or payoff beat identified in `treatment.md`.
- The compiler does not check stillness, turn, payoff, or same-scale cuts. These are editorial rules. The cinematographer reports them in a table for Gate 3.

## 3. Camera Angle, Optical Feel, and Named Setups

Define 3 to 6 recurring named setups per scene (`A_WIDE`, `B_MED_<NAME>`, `C_CU_<NAME>`, `D_OTS_<NAME>`, `E_INSERT_<PROP>`) rather than inventing a new camera position on every beat. Returning to established setups makes separate clips edit together like one physical room. Prefix each setup name with its location, such as `WORKSHOP_A_WIDE`, so setups from different rooms never collide. The compiler does not enforce this prefix.

### Setup object schema

Every entry in `bible.json["setups"]` is an object with these fields. `compile_film.py` validates them in `--bible-only` and in a full compile. A wrong JSON type stops the compile before any shot is processed.

| Field | Type | Required | Allowed values |
|---|---|---|---|
| `location` | string | Yes | Non-empty key of `bible.locations`. It must equal the `location` of each scene that uses the setup. |
| `plate_key` | string | No | Key of `bible.locations.<loc>.plates`. Shots in `r2v` and `composited_i2v` mode need a valid plate. |
| `optics` | string | No | Format-safe optical phrasing. The compiler omits an empty value from the prompt. |
| `scale` | string | Yes | `WS`, `MS`, `MCU`, `CU`, `ECU`, `OTS`, `INSERT`. No default. |
| `angle` | string | Yes | `eye_level`, `low_angle`, `high_angle`, `top_down`. No default. |
| `axis_owner` | string | Yes | Non-empty. Must equal the scene `axis_owner`. It may name a focal anchor that is not cast. |
| `framing` | string | Yes | Non-empty prose. It passes the format, age, and vanish checks. Put character positions here. |
| `eyeline` | string | No | `screen_left`, `screen_right`. |

```json
"WORKSHOP_C_CU_MARA": {
  "location": "workshop",
  "plate_key": "reverse",
  "optics": "shallow depth of field, medium-telephoto portrait compression",
  "scale": "CU",
  "angle": "eye_level",
  "axis_owner": "Mara",
  "framing": "close-up on Mara",
  "eyeline": "screen_right"
}
```

- **Vertical angle motivation:**
  - `eye_level`: neutral observational parity.
  - `low_angle`: authority, looming threat, or monumental scale.
  - `high_angle`: vulnerability, entrapment, or spatial overview.
  - `top_down`: geometric tabletop or prop-assembly clarity (`INSERT`).
- **Optical phrasing (`setup.optics`, zero format-trap tokens):**
  - Wide geography (`WS`, `MS`): `"deep focus, natural standard perspective"` or `"deep focus, wide-angle spatial perspective"`.
  - Intimate singles (`MCU`, `CU`, `OTS`, `ECU`): `"shallow depth of field, medium-telephoto portrait compression"`.

## 4. Camera Movement Restraint and Motivation

Unmotivated camera motion compounds background morphing and scale drift in generative video. `compile_film.py` enforces six closed movement values and requires a non-empty `move_motivation` whenever `camera_move != "locked_still"`:

| `camera_move` | When to Select | When to Avoid |
|---|---|---|
| `locked_still` | Default for dialogue singles, `OTS`, intricate geometry, and stillness-before-climax beats | Never requires justification |
| `slow_push_in` | Internal realization, rising tension, or narrowing attention onto a decision | Multi-person blocking or tall background monuments |
| `pull_back` | Ending reveal of isolation or aftermath | Short dialogue beats |
| `lateral_track` | Following a character walking parallel to a wall plate | Static seated scenes |
| `pan_reveal` | Connecting cause on screen-left to effect on screen-right within one plate | Fast whip-pans across unplated regions |
| `tilt_reveal` | Vertical reveal of an object already fully visible in frame | Combined with downward/upward lighting prose |

## 5. Selecting the Right Shot Mode per Beat

Match each shot's dramatic priority to one of the five supported modes validated against `<film>/models.json`:

| Dramatic Priority of the Shot | `mode` in `shots.json` | Compilation & Execution Mechanics |
|---|---|---|
| Recurring character performs or speaks in a known space | `r2v` | Attaches `primary_subject` plate + location plate + prop sheets (up to the model's `max_reference_images`) under `image_param`; sets `image_mode: "reference"` when the model exposes `image_mode` |
| Staged focal prop or exact physical start pose drives the beat | `composited_i2v` | Compiler emits two linked requests: `<id>_start` (`kind: "image"`, using `defaults.image` + references) saved to `plates/<id>_start.png`, then `<id>` (`kind: "video"`, `depends_on: ["<id>_start"]`) animating that frame (`image_mode: "first_frame"`, requires model `first_frame: true`). `start_state` is required and a missing or blank value is a compile error |
| Animate an existing local hero keyframe | `i2v` | Requires relative local `initial_frame` path; hashes local file bytes (`source: "file"`) and requires model `first_frame: true` |
| Continuity cut seeded from an earlier clip's final frame | `chain` | Requires `chain_from` naming an earlier shot ID; agent extracts the last frame locally via `ffmpeg` into `plates/<id>_start.png`, uploads it, and submits an `i2v` request (`image_mode: "first_frame"`, requires `first_frame: true`) |
| Unanchored atmospheric cutaway | `t2v` | Prompt-only video request (`prompt`, duration param, `aspect_ratio`); never use for recurring cast |

**Start-frame prompt (`composited_i2v`):** The `<id>_start` image request uses its own prompt, not the video prompt. In order, it holds the style slot, `Setting: <description>; <lighting state>.` without acoustics, the geometry slot, the cast slot, `Setup <setup_id>: <scale>, <angle>, <framing>` with the axis phrase and the eyeline phrase when they apply, `Start state: <start_state>.`, and the avoid slot. It has no camera move, no `Action:` slot, no `Dialogue:` slot, and no acoustics text. The `1400` character cap applies to it. The video prompt keeps all 8 slots.

For `chain` shots, extract the previous clip's final frame locally before uploading it as the start frame:

```bash
ffmpeg -y -sseof -0.1 -i <film>/clips/<chain_from>.mp4 -update 1 -frames:v 1 <film>/plates/<id>_start.png
```

All shots validate fail-closed against the pinned entries in `<film>/models.json`: allowed `durations`, allowed `aspect_ratios`, `max_reference_images`, `first_frame`, `param_names`, `required_params`, and `combinations` (when present, requiring an explicit `resolution` on the shot or in `production.json`). A shot may select a non-default model from `models.json` via `"model": "<model_id>"`.

**Shot input rules (compile time):** `compile_film.py` rejects each of these inputs with a `COMPILE ERROR` before any paid call:

- **Cast in `t2v`:** `t2v` names no cast. A `t2v` shot with a non-empty `primary_subject` or `secondary_cast` is an error.
- **Reference files:** reference files must exist at compile time. This covers `r2v` and `composited_i2v` references and the `i2v` `initial_frame`. The `plates/<id>_start.png` paths of `composited_i2v` and `chain` shots are generated start frames, so they are exempt.
- **Generated start frames:** a reference to a generated start frame `plates/<P>_start.png` is valid only when shot `P` is earlier in `shots.json`. The consumer then depends on the producer request. Path safety checks (URL, absolute path, escape) apply to these paths too.
- **Plate:** the `primary_subject` plate is required for `r2v` and `composited_i2v`. The cast entry needs a non-empty `plate`.
- **Scenes:** scene IDs are unique and required. A scene without `scene_id` and a repeated `scene_id` are errors.
- **JSON input:** duplicate JSON keys are rejected in `production.json`, `bible.json`, `models.json`, and `shots.json`. A wrong JSON type in `shots.json` stops the compile before any shot is processed.
- **Dialogue words:** dialogue `words` must be non-empty. A blank or whitespace-only value is an error.
- **Silent film:** `silent_strip` has no dialogue. Any dialogue row in a `silent_strip` film is an error.
- **Speaker:** a dialogue `speaker` must be a cast key. In `native_dialogue`, the speaker cast entry must match the `primary_subject` or a `secondary_cast` entry by cast key or `base_character`, so the `native_dialogue` speaker must be on screen. In `voiceover_post`, the compiler does not require the speaker on screen. An on-screen speaker speaks on camera and moves their lips (D1).
- **Glyph masters:** glyph masters attach after the prop sheets when the prop has `has_text: true`. The reference order is face plate, location plate, all prop sheets, then all glyph masters. Glyph masters count toward `max_reference_images` of the video model and of the start-frame image model.

## 6. Two-Handers, Prop Physics, and Dialogue Budgeting

1. **One face-bearing reference per shot:** In a two-character shot, set `primary_subject` to the **speaker** (attaching their turnaround plate) and list the listener in `secondary_cast` (carried via prose that holds the adult descriptor from their `gender_noun` (`man`, `woman`, `male`, `female`, `gentleman`, `lady`, or `adult`) plus verbatim `wardrobe_token`, staged in `OTS` or profile). Alternate `primary_subject` on reverse cuts. Setting `extra_face_ref` is rejected by `compile_film.py`.
2. **`<= 2.5` speech units per second ceiling:** Budget at most 2.5 speech units per second (`18..20` units at `8` s) and at most 2 speakers per shot. Split longer speeches from `script.md` across consecutive shots while keeping every spoken word verbatim from `script.md`. Never paraphrase or trim `script.md`.
   - **Speech units:** After NFC normalization, each CJK ideograph, Hiragana, and Katakana character counts 1 speech unit. Every other run of letters, marks, and digits counts 1 unit, and `'` or `’` between two word characters joins a run. Punctuation counts 0. ASCII English counts as words. NFC and NFD forms of the same text count the same.
   - **Basis:** Pellegrino, Coupé, and Marsico, "A cross-language perspective on speech information rate", *Language* 87(3), 2011, Table 1. The accepted manuscript is at https://www.livinglanguage.com/fulltext/pellegrino/Pellegrino_to%20appear_Language.pdf. Table 1 reports 5.22 syllables per second for Vietnamese, 5.18 for Mandarin, 6.19 for English, and 7.84 for Japanese, in read speech. Vietnamese words and Mandarin characters are single syllables, so 2.5 units per second is about 48 percent of the measured rate for both. Japanese gets a stricter margin, and a strict margin only forces more shot splits.
   - **`speech_units`:** Thai, Lao, Khmer, and Myanmar text has no word spaces, and its characters are not syllables. A dialogue row that contains such a character must carry `speech_units`, an integer from 1 to 1000, which is its syllable count. Otherwise `compile_film.py` reports a compile error. Any row may carry `speech_units`, and it replaces the automatic count.
   - **Language scope:** Prompt-facing prose stays English: bible, setup, and shot fields. Only `script.md` dialogue and dialogue `words` may use another language. The age and format checks are English-only.
3. **Physical prop staging and exits:** In `start_state`, place movable props an arm's length away from walls or panes they must leave, and include `"already fully visible from the first frame"` for background landmarks. End prop beats by placing the object inside a container or out of reach; `compile_film.py` rejects `disappears`, `vanishes`, `dissolves away`, and `teleports`.
   **Light journey rule:** Keep light steady within a shot. `compile_film.py` runs a narrow pattern check on `action` and `start_state`. The check rejects a light noun (`light`, `sunlight`, `daylight`, `moonlight`, `lamplight`, `shadow`, `beam`, `glow`, `shaft`, or a plural) when it is the subject of a travel verb in the same clause. A short prepositional phrase or up to 2 auxiliaries or adverbs that end in `ly` may sit between the noun and the verb. A clause break ends the match: `.`, `,`, `;`, `:`, `!`, `?`, or the words `and`, `but`, `or`, `while`, `as`, `when`, `then`, `before`, `after`, `until`, `so`. The check does not look at a light noun that follows a preposition, such as `In the light of dawn Mara rises`. The check cannot catch every phrasing, so authors must still keep light steady in prose that the check does not catch. Failing examples: `sunlight sweeps across the bench` and `The light is moving across the bench`. Passing examples: `In the light of dawn Mara rises` and `The light holds steady as Mara rises`.
4. **Prompt length cap (`1400` chars):** `compile_film.py` enforces `MAX_PROMPT_CHARS = 1400`. Split dense beats across shots rather than truncating verbatim geometry or wardrobe tokens.
5. **Voiceover requests (`voiceover_post`):** When `audio_mode == "voiceover_post"`, each entry in `shot.dialogue` compiles into a `kind: "voice"` request (`<id>-vo01`, ...) targeting `models.defaults.voice` with `text` and the speaker's `voice_id`, while video models with an `audio` param receive `audio: false`.
6. **Dialogue lines and ordered consumption (`script.md`):** A dialogue line of `script.md` has the form `Name: words` or `Name [ ... ]: words`. The bracket part may contain a colon, as in `Mara [VO, delivery: calm]: words`. `Name` must equal a cast key or a `base_character` in `bible.json`. The compiler ignores every other line, such as headings, prose, and `Props: chronometer, loupe`. `script.md` must exist and be non-empty when any shot has dialogue. `compile_film.py` applies ordered consumption: it reads the dialogue rows across shots in `shots.json` order and in row order, and each row takes the next contiguous span of the current line. The comparison uses NFC and ignores whitespace. The row speaker must match `Name` by cast key or `base_character`. A long line may be split across consecutive shots, but one row cannot finish one line and start the next. A mismatch names the expected next text, and a line that no row consumes is a compile error. `silent_strip` skips these checks.

## 7. `<film>/shots.json` Schema

```json
{
  "scenes": [
    {
      "scene_id": "sc01",
      "location": "workshop",
      "axis_owner": "Mara"
    }
  ],
  "shots": [
    {
      "id": "ka01",
      "scene_id": "sc01",
      "setup": "A_WIDE",
      "lighting_state": "lamp_warm",
      "mode": "r2v",
      "duration": 8,
      "camera_move": "locked_still",
      "move_motivation": "",
      "primary_subject": "Mara",
      "secondary_cast": ["Visitor"],
      "props": ["chronometer"],
      "start_state": "chronometer resting an arm's length from Mara's hand, fully visible from frame one",
      "action": "Mara sets her brass loupe down on the oak bench and looks toward the Visitor on screen-right",
      "dialogue": [
        {
          "speaker": "Mara",
          "delivery": "quiet, measured",
          "words": "You came before the tide turned."
        }
      ]
    }
  ]
}
```

Optional shot fields: `"model"` (key in `models.json`, defaults to `defaults.video`), `"resolution"` (required when the model defines `combinations`), `"initial_frame"` (required relative path for `i2v`), and `"chain_from"` (required earlier shot ID for `chain`). Shot IDs must match `^[a-z]{2}\d{2}$`.

## 8. Compiler Outputs (`compile_film.py`)

Run `python3 skills/film-studio/scripts/compile_film.py <film> --json` (or `--check-only --json` for read-only validation and Stage 5 `pending_ids` inspection without writing any file or taking `.production.lock`):

- `<film>/build/prompts/<id>.txt`: compiled 8-slot prompt per shot.
- `<film>/build/model_constraints.json`: normalized constraints derived from `models.json`.
- `<film>/build/requests.json`: `{"requests": [...], "rebill_ids": [...], "pending_ids": [...], "pending_count": N}` containing each request's `id`, `kind`, `model`, `server_id`, `strict: true`, `params`, `image_param`, `reference_files` (local path + SHA-256), `start_frame`, `depends_on`, and deterministic `hash`.
- `--json` stdout fields (including `--check-only --json`): `film_dir`, `shot_count`, `request_count`, `rebill_count`, `rebill_ids`, `pending_count`, `pending_ids`, and `defaulted_params` (required model params filled from schema defaults).
- `rebill_ids` is the Gate 3 change diff against `production.json["compiled_hashes"]` from the previous writing compile. `pending_ids` is the Stage 5 work list of unfinished requests computed from `production.json["submits"]` (requiring `state == "succeeded"` and matching `request_hash`, plus `qa_status == "pass"` for `video` requests and matching `source_sha256` against `clips/<chain_from>.mp4` for `chain` requests).
