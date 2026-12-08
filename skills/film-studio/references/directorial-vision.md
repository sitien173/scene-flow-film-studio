# Directorial Vision

Reference module for Stage 2 of [`../SKILL.md`](../SKILL.md). Used by the `director` agent (`agents/director.md`) to translate `<film>/brief.md` and `<film>/script.md` into human-facing `<film>/treatment.md` and the style, lighting, and voice canon inside `<film>/bible.json`.

## 1. Dramatic Thesis and Tension Arc

Every film treatment locks four structural decisions before choosing colors or lenses:

1. **Core Dramatic Question:** State in one concrete sentence what human tension or mechanism changes between the first frame and the final frame.
2. **Scene Polarity Shift:** Mark whether each scene opens positive or negative for the protagonist and where the emotional turn lands.
3. **Stillness Before Climax:** Designate one quiet, held beat immediately preceding the narrative payoff. Continuous high motion across every shot flattens impact; holding a locked frame before the turn makes the payoff register.
4. **Rhythm and Duration Curve:** Assign target beat durations from dramatic tempo rather than uniform defaults, staying strictly within the pinned video model's allowed `durations` in `<film>/models.json`:
   - Short (`3..5` s where supported): sharp reactions, tactile prop inserts, rhythmic montage cuts.
   - Standard (`6..8` s where supported): single-action beats and concise one- or two-line exchanges.
   - Sustained (`9+` s where supported): unbroken performances or slow atmospheric reveals where cutting breaks tension.

## 2. Visual Grammar and Optical Palette (Zero Format Traps)

Video generation models interpret film-stock nouns literally as physical borders, sprocket holes, or letterbox bars. Express visual look strictly through light, color contrast, surface texture, and optical depth:

| Creative Intent | Safe Token Formulation in `bible.style_tokens` / `setup.optics` | Banned Tokens (Rejected by `compile_film.py`) |
|---|---|---|
| Wide-screen cinema framing | Mandatory prefix `full-frame <aspect> image filling the entire frame edge to edge, no bars, no border` (prepended automatically by `compile_film.py`) + `horizontal flare highlights, oval bokeh, shallow depth of field` | `cinematic`, `anamorphic 35mm`, `letterbox`, `IMAX`, `70mm`, `65mm` |
| Organic warm texture | `warm amber tungsten highlights, deep charcoal shadows, subtle natural skin micro-texture, soft halation on practical lamps` | `35mm`, `16mm`, `8mm`, `Super 8`, `Kodak`, `Ektachrome`, `film grain`, `film stock`, `sprocket` |
| Intimate portrait isolation | `shallow depth of field, medium-telephoto portrait compression, soft background falloff` | `85mm 35mm-equivalent`, `cinematic close portrait` |
| Crisp architectural depth | `deep focus, wide-angle spatial perspective, clean edge contrast` | `IMAX wide`, `35mm wide` |

Anchor the palette to at most three recurring color tokens across the film: key light color, shadow fill color, and one accent color tied to the focal character or prop.

## 3. Static Lighting-State Progression

A common failure mode in generative video is describing light as moving or evolving inside a single shot (for example, *"sunlight strikes the top of the tower and travels down its face"*). Video models satisfy intra-shot light-journey phrasing by growing, assembling, or rescaling background architecture across frames.

**Directorial Law:** Express lighting arcs **between** shots as discrete static states, never **within** a shot as a journey:

- **Correct (`bible.locations.<loc>.lighting_states`):**
  - `pre_dawn`: `"cool slate-blue twilight through the tall east window, desk lamp unlit, soft low-contrast fill"`
  - `lamp_lit`: `"steady warm amber tungsten pool from the brass desk lamp on screen-left, cool dark window behind"`
  - `full_morning`: `"crisp angled morning daylight holding steady across the oak workbench, desk lamp switched off"`
- **Forbidden (rejected at compile time):** Any lighting description containing `travels`, `travelling`, `traveling`, `sweeps`, `sweeping`, `creeps`, `creeping`, `moves across`, `moving across`, `moves down`, `rises`, or `rising`.

## 4. Acoustic and Voice Strategy

Choose one consistent `audio_mode` for the film in `production.json`:

1. **`voiceover_post` (default):** Visual storytelling runs without on-camera lip-sync (`audio: false` on video models with an `audio` param). Dialogue is synthesized through the pinned nov.ai voice model (`models.json` `defaults.voice`) via the same VND ledger, using each character's `voice_id` from the voice model's `voice_options`, then mixed locally in Stage 6. This guarantees one consistent voice per character across every cut.
2. **`native_dialogue`:** Actors speak on camera using video model native audio. Each speaking character in `bible.json` must define a verbatim `voice_descriptor` (timbre, register, cadence, diction), which `compile_film.py` injects identically into every spoken shot of that character alongside `"still air, quiet room acoustics"`. Include an explicit warning in `<film>/treatment.md` that voices can still drift between separate clips in `native_dialogue`, and verify lip sync by eye during QA.
3. **`silent_strip`:** Pure visual montage or silent narrative; Stage 6 strips any synthesized audio track via `ffmpeg -an`.

## 5. Required Stage 2 Outputs

### `<film>/treatment.md` Structure
1. **Logline & Dramatic Thesis**
2. **Emotional & Pacing Arc** (scene-by-scene polarity, stillness beat, climax beat)
3. **Color, Contrast & Optical Language** (key/shadow/accent palette, depth-of-field strategy)
4. **Lighting Progression Table** (mapping scene progression to named static `lighting_states`)
5. **Sound & Voice Strategy** (`audio_mode`, pinned voice IDs or verbatim `voice_descriptor` tokens, and explicit cross-clip voice-drift warning if `native_dialogue` is selected)

### Initial `<film>/bible.json` Fields Written in Stage 2
Initialize `style_tokens`, `avoid_tokens`, `locations.<id>` (`description`, verbatim left-to-right `geometry`, planned `anchor_plate`, `plates` paths, and static `lighting_states`), `cast` skeletons (`base_character`, adult `gender_noun`, gender-explicit `face_prompt` with zero age phrasing, print-free `body_prompt`, verbatim `wardrobe_token`, planned `plate` path, `voice_descriptor`, and `voice_id`), and `props` skeletons (`description`, `sheet` path, `scale_anchor`, `has_text: false`, `glyph_master: ""`).
