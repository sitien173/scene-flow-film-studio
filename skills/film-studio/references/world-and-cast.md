# World, Cast, and Prop Design

Reference module for Stage 3 of [`../SKILL.md`](../SKILL.md). Governs how characters, multi-angle environments, and focal props are built with `gflow` CLI and recorded in `<film>/bible.json` before shot compilation.

See [`../../video-production/consistency.md`](../../video-production/consistency.md) for underlying calibration measurements.

## 1. Deterministic Identity Resolution Ladder

Every recurring person in `bible.json["cast"]` must declare an explicit `rung` (`1`..`4`) and, whenever `rung > 1`, a non-empty `rung_blocker`:

| Rung | Mechanism | Carries | When Allowed |
|---|---|---|---|
| `1` | Flow Character Entity (`--reference-entity <id> --reference-entity-name <Name>`) | Face, body turnaround, and bound Gemini voice | Default on Lane A (`labs.google`) |
| `2` | Generated Character Turnaround Plate (`--ref plates/cast_turnaround_<n>.png`) | Face and outfit pixels only (no voice persistence) | Lane B (`flow.google.com`, where `character create` exits `7`) or paths rejecting entities |
| `3` | Clean Frame Cut from Approved Take (`--ref plates/take_crop_<n>.png`) | Face plus source take lighting and grade | Emergency fallback when neither entity nor turnaround plate exists; inspect for letterbox bars first |
| `4` | Prose Description Only | Generic archetype only; invents a new person each clip | Single-shot films only; **rejected by `compile_film.py` on multi-shot films** |

## 2. Building Cast Entities and Costume States

1. **Audition voices before creation (Lane A):**
   ```bash
   gflow character voices --json
   ```
   Listen to `https://gstatic.com/aitestkitchen/voices/samples/<VoiceName>.wav` rather than relying on text labels alone.
2. **Enforce adult gender nouns and zero age words:** Both `gender_noun` (`"a woman"`, `"a man"`) and `face_prompt` must include an explicit gender noun and zero numeric ages, age decades (`"in her thirties"`), or minor-adjacent words (`compile_film.py` rejects age phrasing).
3. **Prevent `@Name` media picker collisions:** Flow's `@` picker searches characters and uploaded media together without ranking. Never include a Rung 1 character's name inside any plate or prop filename (`plates/workshop_wide.png` and `plates/cast_turnaround_01.png`, never `plates/mara_ref.png`). `compile_film.py` fails on any filename stem collision.
4. **Repeat `wardrobe_token` verbatim:** Character entities lock facial structure reliably (9/11) and clothing weakly (4/11). Define a plain, print-free `wardrobe_token` (`"the olive linen apron over a plain charcoal shirt"`) and let `compile_film.py` inject it into every shot.
5. **Model costume changes as separate entities sharing `base_character`:** Because an entity's body plate fixes its outfit, a character who changes wardrobe across scenes requires two `cast` entries (`Mara` and `Mara_coat`) with `"base_character": "Mara"`, **byte-identical** `face_prompt`, identical `voice`, and distinct `body_prompt` and `wardrobe_token`:
   ```bash
   gflow character create --project "$PROJECT_ID" --name "Mara" \
     --face-prompt "a woman with silver-streaked dark hair in a low knot, dark eyes, plain background" \
     --body-prompt "olive linen apron over a plain charcoal shirt, no print, no logo" \
     --voice "Kore" --model nano2 --json > cast_mara.json
   ```

## 3. Anchor-Chained Environment Plates

Independent `t2i` calls from the same room description invent incompatible rooms. Build every multi-angle location serially with `nano2` (daily quota, zero video credits):

1. **Anchor wide plate (`t2i`, geometry only, zero people):**
   ```bash
   gflow image t2i "quiet watchmaker studio, oak workbench center, brass lamp screen-left, tall rain window screen-right, empty room, no people, full-frame 16:9 image filling the entire frame edge to edge, no bars, no border" \
     --model nano2 --aspect 16:9 --project "$PROJECT_ID" --out-file <film>/plates/workshop_wide.png --json
   ```
2. **Chained reverse and detail angles (`i2i --ref <anchor>`, never a second `t2i`):**
   ```bash
   gflow image i2i "same watchmaker studio viewed from screen-right looking back toward the screen-left watchmaker chair and brass lamp, empty room, no people" \
     --ref <film>/plates/workshop_wide.png --model nano2 --aspect 16:9 --project "$PROJECT_ID" \
     --out-file <film>/plates/workshop_rev.png --json
   ```
3. **Cover every visible sub-region:** Supply dedicated chained plates for display cases, drawers, or doorways the camera looks into so `r2v` never invents unseen geometry mid-shot.
4. **Pair with a verbatim `geometry` paragraph:** Record a fixed left-to-right spatial inventory in `bible.locations.<loc>.geometry` naming furniture, doors/windows, light source direction, and who owns screen-left. `compile_film.py` copies `geometry` byte-for-byte into every shot in that location.

## 4. Scale-Anchored Prop Sheets

Create a dedicated sheet in `bible.json["props"]` for any object that drives plot mechanics, is counted, or receives a close-up:

- **Fill the frame alongside a physical scale anchor:** Include `"beside an adult hand on the oak bench edge"` in `scale_anchor` so upload compression preserves detail and Veo does not render handheld items giant.
- **Blank surfaces by default (`has_text: false`):** Any sign, label, book cover, or dial described with words will hallucinate garbled text unless `has_text: true` is paired with a straight-on `glyph_master` image path. Prefer communicating state changes through object form or color rather than text.
- **State-keyed sheets:** A prop with two distinct visual states (sealed vs broken, open vs closed) gets two entries (`chronometer_open`, `chronometer_closed`) when separate shots start in each state.
