# Cinematic Language and Shot Selection

Reference module for Stage 4 of [`../SKILL.md`](../SKILL.md). Used by `cinematographer` (`agents/cinematographer.md`) to turn `<film>/script.md`, `<film>/treatment.md`, and `<film>/bible.json` into `<film>/shots.json` before running [`../scripts/compile_film.py`](../scripts/compile_film.py).

## 1. Spatial Geography and the 180-Degree Axis Law

Audience orientation across cuts depends on consistent screen direction:

1. **Declare `axis_owner` per scene:** Every entry in `shots.json["scenes"]` names the character or focal anchor owning **screen-left** (`"axis_owner": "Mara"`). The opposing subject owns **screen-right**.
2. **Match setups to `axis_owner`:** Every named camera setup in `bible.json["setups"]` used within that scene must carry the identical `axis_owner` (`compile_film.py` rejects mismatches).
3. **Preserve eyelines across reverse cuts:** When Mara owns screen-left, her close-up (`C_CU_MARA`) looks screen-right (`looking toward screen-right`), and the reverse close-up on Visitor (`C_CU_VISITOR`) looks screen-left (`looking toward screen-left`), each backed by its corresponding chained location plate (`wide` vs `reverse`).

## 2. Closed Shot-Scale Vocabulary and Cut Progression

Every setup in `bible.json["setups"]` chooses from seven canonical shot scales (`VALID_SCALES` in `compile_film.py`):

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

Define 3 to 6 recurring named setups per scene (`A_WIDE`, `B_MED_<NAME>`, `C_CU_<NAME>`, `D_OTS_<NAME>`, `E_INSERT_<PROP>`) rather than inventing a new camera position on every beat. Returning to established setups makes separate AI clips edit together like one physical room.

- **Vertical angle motivation:**
  - `eye_level`: neutral observational parity (default).
  - `low_angle`: authority, looming threat, or monumental scale.
  - `high_angle`: vulnerability, entrapment, or spatial overview.
  - `top_down`: geometric tabletop or prop-assembly clarity (`INSERT`).
- **Optical phrasing (`setup.optics`, zero `"35mm"` tokens):**
  - Wide geography (`WS`, `MS`): `"deep focus, natural standard perspective"` or `"deep focus, wide-angle spatial perspective"`.
  - Intimate singles (`MCU`, `CU`, `OTS`, `ECU`): `"shallow depth of field, medium-telephoto portrait compression"`.

## 4. Camera Movement Restraint and Motivation

Unmotivated camera motion compounds background morphing and scale drift in generative video. `compile_film.py` enforces six closed movement values and requires a non-empty `move_motivation` whenever `camera_move != "locked_still"`:

| `camera_move` | When to Select | When to Avoid |
|---|---|---|
| `locked_still` | Default for dialogue singles, `OTS`, intricate geometry, and stillness-before-climax beats | Never requires justification |
| `slow_push_in` | Internal realization, rising tension, or narrowing attention onto a decision | Multi-person blocking or tall background monuments |
| `pull_back` | Ending reveal of isolation or aftermath | Short `< 6` s dialogue beats |
| `lateral_track` | Following a character walking parallel to a wall plate | Static seated scenes |
| `pan_reveal` | Connecting cause on screen-left to effect on screen-right within one plate | Fast whip-pans across unplated regions |
| `tilt_reveal` | Vertical reveal of an object already fully visible in frame | Combined with downward/upward lighting prose (triggers scale growth) |

## 5. Selecting the Right `gflow` Mode per Beat

Match each shot's dramatic priority to Flow's calibrated generation mechanics:

| Dramatic Priority of the Shot | `mode` in `shots.json` | Execution Mechanics & Constraints |
|---|---|---|
| Recurring character speaks or performs in a known space | `r2v` | Binds `--reference-entity` (or Rung 2 plate) + location `--ref` + optional prop `--ref`; defaults to `omni-1.2` (cap 7) |
| Staged focal prop or exact physical start pose is the shot mechanism | `composited_i2v` | Step 1: free `gflow image i2i --model nano2` composes character + location plate + prop sheet into `plates/<id>_start.png` (stage prop an arm's length from surfaces it must leave). Step 2: `gflow video i2v --initial-frame` animates the exact approved pixels with zero entity flags |
| Animate an existing hero keyframe | `i2v` | Requires `initial_frame`; carries zero `--reference-entity` flags (`omni-1.2` `3..15` s, `<= 10` s if `end_frame` set) |
| Unbroken shot continuing past 8 seconds | `extend` | Requires `extend_from` shot ID; motion and voice carry server-side; trim `0-7` s at seams on Lane A; single-segment only on Lane B |
| Deliberate angle cut seeded from prior clip's final frame | `chain` | Forces `veo-lite` (`4`, `6`, `8` s, max 3 refs); audio does not carry across cut |
| Unanchored atmospheric cutaway | `t2v` | Text-only (`omni-1.2` or `veo-lite`); never use for recurring cast |

## 6. Two-Handers, Prop Physics, and Dialogue Budgeting

1. **One face-bearing reference per shot:** In a two-character shot, set `primary_subject` to the **speaker** (binding their Rung 1 entity so their voice and face hold) and list the listener in `secondary_cast` (carried via gender-explicit prose + verbatim `wardrobe_token`, staged in `OTS` or profile). Alternate `primary_subject` on reverse cuts.
2. **2.5 spoken words per second ceiling:** At `8` s, budget at most `18..20` spoken words (`<= 2.5` wps). When a line in `script.md` is longer, split it across two consecutive shots (`MS -> CU` or speaker -> reaction -> speaker) keeping every word verbatim from `script.md`. Never paraphrase or trim `script.md`.
3. **Physical prop staging and exits:** In `start_state`, place movable props an arm's length away from walls or panes they must leave, and include `"already fully visible from the first frame"` for background landmarks. End prop beats by placing the object inside a container or out of reach; `compile_film.py` rejects `disappears` and `vanishes`.
4. **Optional $0 Visual Storyboard Gate:** Before spending video credits at Stage 5, optionally render a single `16:9` 6-panel pencil/shaded storyboard grid (`gflow image t2i --model nano2 --out-file <film>/plates/storyboard_grid.png`) summarizing the shot sequence to spot scale monotony or eyeline flips for zero video credits.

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
      "quoted_credits": 10,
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
