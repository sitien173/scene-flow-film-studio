# Cinematic Language and Shot Selection

Reference module for Stage 4 of [`../SKILL.md`](../SKILL.md). Used by `cinematographer` (`agents/cinematographer.md`) to turn `<film>/script.md`, `<film>/treatment.md`, `<film>/bible.json`, and `<film>/models.json` into named setups and `<film>/shots.json` before running [`../scripts/compile_film.py`](../scripts/compile_film.py).

## 1. Spatial Geography and the 180-Degree Axis Law

Audience orientation across cuts depends on consistent screen direction:

1. **Declare `axis_owner` per scene:** Every entry in `shots.json["scenes"]` names the character or focal anchor owning **screen-left** (`"axis_owner": "Mara"`). The opposing subject owns **screen-right**.
2. **Match setups to `axis_owner`:** Every named camera setup in `bible.json["setups"]` used within that scene must carry the identical `axis_owner` (`compile_film.py` rejects mismatches).
3. **Preserve eyelines across reverse cuts:** When Mara owns screen-left, her close-up (`C_CU_MARA`) looks screen-right (`looking toward screen-right`), and the reverse close-up on Visitor (`C_CU_VISITOR`) looks screen-left (`looking toward screen-left`), each paired with its matching chained location plate (`wide` vs `reverse`).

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

## 3. Camera Angle, Optical Feel, and Named Setups

Define 3 to 6 recurring named setups per scene (`A_WIDE`, `B_MED_<NAME>`, `C_CU_<NAME>`, `D_OTS_<NAME>`, `E_INSERT_<PROP>`) rather than inventing a new camera position on every beat. Returning to established setups makes separate clips edit together like one physical room.

- **Vertical angle motivation:**
  - `eye_level`: neutral observational parity (default).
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
| Staged focal prop or exact physical start pose drives the beat | `composited_i2v` | Compiler emits two linked requests: `<id>_start` (`kind: "image"`, using `defaults.image` + references) saved to `plates/<id>_start.png`, then `<id>` (`kind: "video"`, `depends_on: ["<id>_start"]`) animating that frame (`image_mode: "first_frame"`, requires model `first_frame: true`) |
| Animate an existing local hero keyframe | `i2v` | Requires relative local `initial_frame` path; hashes local file bytes (`source: "file"`) and requires model `first_frame: true` |
| Continuity cut seeded from an earlier clip's final frame | `chain` | Requires `chain_from` naming an earlier shot ID; agent extracts the last frame locally via `ffmpeg` into `plates/<id>_start.png`, uploads it, and submits an `i2v` request (`image_mode: "first_frame"`, requires `first_frame: true`) |
| Unanchored atmospheric cutaway | `t2v` | Prompt-only video request (`prompt`, duration param, `aspect_ratio`); never use for recurring cast |

For `chain` shots, extract the previous clip's final frame locally before uploading it as the start frame:

```bash
ffmpeg -y -sseof -0.1 -i <film>/clips/<chain_from>.mp4 -update 1 -frames:v 1 <film>/plates/<id>_start.png
```

All shots validate fail-closed against the pinned entries in `<film>/models.json`: allowed `durations`, allowed `aspect_ratios`, `max_reference_images`, `first_frame`, `param_names`, `required_params`, and `combinations` (when present, requiring an explicit `resolution` on the shot or in `production.json`). A shot may select a non-default model from `models.json` via `"model": "<model_id>"`.

## 6. Two-Handers, Prop Physics, and Dialogue Budgeting

1. **One face-bearing reference per shot:** In a two-character shot, set `primary_subject` to the **speaker** (attaching their turnaround plate) and list the listener in `secondary_cast` (carried via gender-explicit prose plus verbatim `wardrobe_token`, staged in `OTS` or profile). Alternate `primary_subject` on reverse cuts. Setting `extra_face_ref` is rejected by `compile_film.py`.
2. **`<= 2.5` spoken words per second ceiling:** Budget at most `2.5` spoken words per second (`18..20` words at `8` s) and at most 2 speakers per shot. Split longer speeches from `script.md` across consecutive shots while keeping every spoken word verbatim from `script.md`. Never paraphrase or trim `script.md`.
3. **Physical prop staging and exits:** In `start_state`, place movable props an arm's length away from walls or panes they must leave, and include `"already fully visible from the first frame"` for background landmarks. End prop beats by placing the object inside a container or out of reach; `compile_film.py` rejects `disappears`, `vanishes`, `dissolves away`, and `teleports`.
4. **Prompt length cap (`1400` chars):** `compile_film.py` enforces `MAX_PROMPT_CHARS = 1400`. Split dense beats across shots rather than truncating verbatim geometry or wardrobe tokens.
5. **Voiceover requests (`voiceover_post`):** When `audio_mode == "voiceover_post"`, each entry in `shot.dialogue` compiles into a `kind: "voice"` request (`<id>-vo01`, ...) targeting `models.defaults.voice` with `text` and the speaker's `voice_id`, while video models with an `audio` param receive `audio: false`.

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

Run `python3 skills/film-studio/scripts/compile_film.py <film> --json` (or `--check-only --json` for read-only validation):

- `<film>/build/prompts/<id>.txt`: compiled 8-slot prompt per shot.
- `<film>/build/model_constraints.json`: normalized constraints derived from `models.json`.
- `<film>/build/requests.json`: `{"requests": [...], "rebill_ids": [...]}` containing each request's `id`, `kind`, `model`, `server_id`, `strict: true`, `params`, `image_param`, `reference_files` (local path + SHA-256), `start_frame`, `depends_on`, and deterministic `hash`.
- `--json` stdout fields: `film_dir`, `shot_count`, `request_count`, `rebill_count`, `rebill_ids`, and `defaulted_params` (required model params filled from schema defaults).
