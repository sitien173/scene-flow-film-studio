# World, Cast, and Prop Design

Reference module for Stage 3 of [`../SKILL.md`](../SKILL.md). Governs how cast turnaround plates, multi-angle environment plates, and focal prop sheets are generated on nov.ai, indexed locally, and recorded in `<film>/bible.json` before shot compilation.

## 1. Paid Plate Generation and Media Indexing

Every plate generated in Stage 3 is a paid nov.ai image call executed sequentially in the main session using the pinned image model (`models.json` `defaults.image`):

1. Run `python3 skills/film-studio/scripts/compile_film.py <film> --bible-only` and require exit `0` before the first paid plate call, and rerun it after recording all `plates/*.png` paths and voice settings in `<film>/bible.json`.
2. Follow the 8-step Paid Request Flow in [`../SKILL.md`](../SKILL.md) for each plate, passing `--id plate-<name> --kind plate` to [`../scripts/gate_state.py`](../scripts/gate_state.py) `log-submit`.
3. In `autonomous` mode, quote planned plate costs (or the full film estimate), display the total VND quote, `--max-vnd`, and `get_balance`, obtain human confirmation, and run `gate_state.py confirm-estimate <film> --total-vnd <total_vnd>` before the first paid plate call.
4. Never run two paid calls concurrently and never invoke nov.ai MCP tools inside a sub-agent.
5. Download every succeeded plate immediately into `<film>/plates/<name>.png` because nov.ai output URLs expire.
6. Index uploaded local reference files in `<film>/media.json` via [`../scripts/media_index.py`](../scripts/media_index.py):
   ```bash
   python3 skills/film-studio/scripts/media_index.py get <film> --path plates/workshop_wide.png
   # On exit 3 (cache miss), upload with upload_media, then record:
   python3 skills/film-studio/scripts/media_index.py add <film> --path plates/workshop_wide.png --url <https_url>
   # If nov.ai rejects an expired URL, invalidate before uploading once again:
   python3 skills/film-studio/scripts/media_index.py invalidate <film> --path plates/workshop_wide.png
   ```
7. Never upload sensitive personal data, beneficiary data, or PHI as reference media.

## 2. Building Cast Turnaround Plates and Costume States

1. **Enforce adult descriptors, format hygiene, and English prose:** Both `gender_noun` (`"a woman"`, `"a man"`, `"a non-binary adult"`) and `face_prompt` must each contain a whole-word adult descriptor (`man`, `woman`, `male`, `female`, `gentleman`, `lady`, or `adult`; use `adult`, for example `a non-binary adult`, when a binary gender is not stated) and zero numeric ages, decades (`"in her thirties"`), or minor-adjacent words. `compile_film.py` checks format and age terms across cast `face_prompt`, `gender_noun`, `body_prompt`, `wardrobe_token`, and `voice_descriptor`, and across prop `description` and `scale_anchor`. Keep every `bible.json` prose field in English, because `compile_film.py` checks only English terms.
2. **Generate a clean reference plate per character state:** Generate one clear, neutral-lighting portrait/three-quarter plate per recurring character (`plate-cast-<slug>` -> `plates/cast_<slug>.png`) using the pinned image model, and record the relative path in `bible.cast.<name>.plate`.
3. **Repeat `wardrobe_token` verbatim:** Video models hold faces better than complex clothing patterns. Define a plain, print-free `wardrobe_token` (`"the olive linen apron over a plain charcoal shirt"`) so `compile_film.py` injects identical wardrobe phrasing into every shot.
4. **Model costume changes under `base_character`:** A character who changes outfit across scenes receives separate `cast` entries (`Mara`, `Mara_coat`) sharing `"base_character": "Mara"`, with **byte-identical** `face_prompt`, identical `voice_descriptor` and `voice_id`, and distinct `body_prompt`, `wardrobe_token`, and `plate`. `compile_film.py` rejects entries that share one `base_character` with different `face_prompt`, `voice_id`, or `voice_descriptor`. Generate the secondary costume plate by referencing the uploaded base character plate URL under the image model's `image_param` so facial identity stays locked.
5. **Lock voice metadata:**
   - For `voiceover_post`: set `voice_id` to an exact entry from the pinned voice model's `voice_options` in `<film>/models.json`. When the pinned voice model lists no voice options, any non-empty `voice_id` is accepted.
   - For `native_dialogue`: set `voice_descriptor` to a concrete, repeatable vocal specification (timbre, register, cadence, diction) that `compile_film.py` injects verbatim into every spoken shot of that speaker.

## 3. Anchor-Chained Environment Plates

Independent text-to-image calls from the same room description invent incompatible rooms. Build every multi-angle location serially:

1. **Anchor wide plate (`plate-<loc>-wide`, geometry only, zero people):** Generate the primary establishing view first with the full-frame edge-to-edge framing cue (`"full-frame <aspect> image filling the entire frame edge to edge, no bars, no border"`), empty room, no people, and save to `<film>/plates/<loc>_wide.png`.
2. **Anchor-chained reverse and detail angles (`plate-<loc>-<angle>`):** Upload `<film>/plates/<loc>_wide.png` via `upload_media`, index it with `media_index.py add`, and pass that URL under the pinned image model's `image_param` to generate each reverse or detail angle (`plates/<loc>_rev.png`, `plates/<loc>_detail.png`). Never generate a reverse angle as an unanchored text-only image call.
3. **Cover every visible sub-region:** Generate chained detail plates for display cases, benches, drawers, or doorways the camera looks into so video generation does not invent unseen geometry mid-shot.
4. **Pair with a verbatim `geometry` paragraph:** Record a fixed, room-relative, people-free left-to-right inventory of furniture, doors, windows, and light-source side in `bible.locations.<loc>.geometry`. Name no character. Character positions go in setup `framing` or shot `start_state`. `compile_film.py` copies `geometry` verbatim into every shot in that location.

## 4. Scale-Anchored Prop Sheets

Create a dedicated entry in `bible.json["props"]` and generate a prop plate (`plate-prop-<name>` -> `plates/prop_<name>.png`) for any object that drives plot mechanics, is counted, or receives a close-up:

- **Fill the frame alongside a physical scale anchor:** Populate `scale_anchor` (for example `"beside an adult hand on the oak bench edge"`) so handheld items hold true scale in video clips.
- **Blank surfaces by default (`has_text: false`):** Text described in prose often renders garbled. Keep props blank (`has_text: false`) unless readable text is essential; if `has_text: true`, provide a straight-on `glyph_master` image path (`compile_film.py` rejects `has_text: true` without `glyph_master`).
- **State-keyed sheets:** Separate distinct object states (sealed vs broken, open vs closed) into two entries (`chronometer_open`, `chronometer_closed`) when shots start in different states.

## 5. Canonical `<film>/bible.json` Layout

```json
{
  "style_tokens": "warm tungsten key, deep slate shadows, natural skin texture",
  "avoid_tokens": ["border", "letterbox bars", "vignette", "frame edges", "text overlay", "watermark"],
  "locations": {
    "workshop": {
      "description": "quiet watchmaker studio at night",
      "geometry": "oak workbench spanning center-left to center-right, brass lamp on screen-left corner, tall rain-streaked window on screen-right wall",
      "anchor_plate": "plates/workshop_wide.png",
      "plates": {
        "wide": "plates/workshop_wide.png",
        "reverse": "plates/workshop_rev.png"
      },
      "lighting_states": {
        "lamp_warm": "steady warm tungsten glow from the desk lamp on screen-left, dark window behind"
      }
    }
  },
  "cast": {
    "Mara": {
      "base_character": "Mara",
      "gender_noun": "a woman",
      "face_prompt": "a woman with silver-streaked dark hair in a low knot, dark eyes, plain background",
      "body_prompt": "olive linen apron over a plain charcoal shirt, no print, no logo",
      "wardrobe_token": "the olive linen apron over a plain charcoal shirt",
      "plate": "plates/cast_mara.png",
      "voice_descriptor": "warm alto, unhurried cadence, quiet crisp diction",
      "voice_id": "<exact voice_id from pinned voice model>"
    }
  },
  "props": {
    "chronometer": {
      "description": "brushed brass marine chronometer with a blank ivory dial",
      "sheet": "plates/prop_chronometer.png",
      "scale_anchor": "beside an adult hand on the oak bench edge",
      "has_text": false,
      "glyph_master": ""
    }
  },
  "setups": {}
}
```
