# Directorial Vision

Reference module for Stage 2 of [`../SKILL.md`](../SKILL.md). Used by the `director` agent (`agents/director.md`) to translate `<film>/brief.md` and `<film>/script.md` into human-facing `<film>/treatment.md` and the style and lighting canon inside `<film>/bible.json`.

## 1. Dramatic Thesis and Tension Arc

Every film treatment opens by locking four structural decisions before choosing colors or lenses:

1. **Core Dramatic Question:** State in one concrete sentence what human tension or mechanism changes between the first frame and the final frame.
2. **Scene Polarity Shift:** Mark whether each scene opens positive or negative for the protagonist and where the emotional turn lands.
3. **Stillness Before Climax:** Designate one quiet, held beat immediately preceding the narrative payoff. Continuous high motion across every shot flattens impact; holding a locked frame before the turn makes the payoff register.
4. **Rhythm and Duration Curve:** Assign target beat durations from dramatic tempo rather than uniform 8-second defaults:
   - `3..5` s (`omni-1.2`) or `4` s (`veo-lite`): sharp reactions, tactile prop inserts, rhythmic montage cuts.
   - `6..8` s: standard single-action beats and concise two-line exchanges.
   - `9..15` s (`omni-1.2`, `<= 10` s with `--end-frame`): unbroken performances or sustained atmospheric reveals where cutting breaks tension.

## 2. Visual Grammar and Optical Palette (Zero Format Traps)

Video generation models interpret film-stock nouns literally as physical borders, sprocket holes, or letterbox bars. Express visual look strictly through light, color contrast, surface texture, and optical depth:

| Creative Intent | Safe Token Formulation in `bible.style_tokens` / `setup.optics` | Banned Tokens (Rejected by `compile_film.py`) |
|---|---|---|
| Anamorphic cinema framing | Prepend mandatory prefix `full-frame <aspect> image filling the entire frame edge to edge, no bars, no border` + `horizontal flare highlights, oval bokeh, shallow depth of field` | `cinematic`, `anamorphic 35mm`, `letterbox`, `IMAX`, `70mm` |
| Organic celluloid warmth | `warm amber tungsten highlights, deep charcoal shadows, subtle natural skin micro-texture, soft halation on practical lamps` | `35mm`, `16mm`, `8mm`, `Kodak`, `Ektachrome`, `film grain`, `film stock`, `sprocket` |
| Intimate portrait isolation | `shallow depth of field, medium-telephoto portrait compression, soft background falloff` | `85mm 35mm-equivalent`, `cinematic close portrait` |
| Crisp architectural depth | `deep focus, wide-angle spatial perspective, clean edge contrast` | `IMAX wide`, `35mm wide` |

Keep the palette anchored to at most three recurring color tokens across the film (key light color, shadow fill color, and one accent color tied to the focal character or prop).

## 3. Static Lighting-State Progression

A major failure mode in generative video is describing light as moving or evolving inside a single shot (for example, *"sunlight strikes the top of the tower and travels down its face"*). Video models satisfy intra-shot light-journey phrasing by growing, assembling, or rescaling background architecture across frames.

**Directorial Law:** Express lighting arcs **between** shots as discrete static states, never **within** a shot as a journey:

- **Correct (`bible.locations.<loc>.lighting_states`):**
  - `pre_dawn`: `"cool slate-blue twilight through the tall east window, desk lamp unlit, soft low-contrast fill"`
  - `lamp_lit`: `"steady warm amber tungsten pool from the brass desk lamp on screen-left, cool dark window behind"`
  - `full_morning`: `"crisp angled morning daylight holding steady across the oak workbench, desk lamp switched off"`
- **Forbidden (rejected at compile time):** Any lighting description containing `travels`, `travelling`, `sweeps`, `sweeping`, `creeps`, `moves across`, `moves down`, or `rises`.

## 4. Acoustic and Dialogue Philosophy

Veo synthesizes audio on every clip with no silent generation mode. Choose one consistent `audio_mode` for the film in `production.json`:

1. **`native_dialogue`:** Actors speak on camera using voiced Rung 1 Flow Character entities (Lane A). Stage every spoken beat in **still air** (`compile_film.py` injects `"still air, quiet room acoustics"` automatically) so wind or machinery noise does not corrupt `clip_qa.py` voicing and lip-sync checks.
2. **`voiceover_post`:** Visual storytelling runs without on-camera lip-sync (`dialogue: []` in `shots.json`), paired at Stage 6 with narration from `gflow audio narrate` or external recordings while ducking or stripping generated room tone. Required on Lane B whenever recurring characters need a single consistent voice across cuts.
3. **`silent_strip`:** Pure visual montage or visual cue reel; Stage 6 strips synthesized room tone via `ffmpeg -an`.

## 5. Required Stage 2 Outputs

### `<film>/treatment.md` Structure
1. **Logline & Dramatic Thesis**
2. **Emotional & Pacing Arc** (scene-by-scene polarity, stillness beat, climax beat)
3. **Color, Contrast & Optical Language** (key/shadow/accent palette, depth-of-field strategy)
4. **Lighting Progression Table** (mapping scene progression to named static `lighting_states`)
5. **Sound & Voice Strategy** (`audio_mode`, Lane B voice implications if applicable, room-tone treatment)

### Initial `<film>/bible.json` Fields Written in Stage 2
Initialize `style_tokens`, `avoid_tokens`, and `locations.<id>.description`, `geometry` (left-to-right spatial layout + screen-left anchor), and `lighting_states` so Stage 3 can generate consistent plates immediately after Gate 2 approval.
