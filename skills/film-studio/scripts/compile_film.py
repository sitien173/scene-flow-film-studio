#!/usr/bin/env python3
"""Compile bible.json, shots.json, and script.md into validated 8-slot prompts and runners."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import sys
from pathlib import Path

SHOT_ID_RE = re.compile(r"^[a-z]{2}\d{2}$")
FORMAT_TRAP_RE = re.compile(
    r"\b(35mm|16mm|8mm|65mm|70mm|imax|kodak|ektachrome|super\s*8|sprocket|film\s+grain|film\s+stock|cinematic)\b",
    re.IGNORECASE,
)
LIGHT_TRAVEL_RE = re.compile(
    r"\b(travels?|travelling|traveling|sweeps?|sweeping|creeps?|creeping|moves?\s+across|moving\s+across|moves?\s+down|rises?|rising)\b",
    re.IGNORECASE,
)
AGE_TRAP_RE = re.compile(
    r"(\b\d+\s*-?\s*year\s*-?\s*old\b|\baged\s+\d+\b|\b(?:teen|teenager|adolescent|child|children|kid|toddler|infant|minor|schoolboy|schoolgirl)\b|\byoung\s+(?:boy|girl)\b|\bin\s+(?:his|her|their)\s+(?:twenties|thirties|forties|fifties|sixties|seventies|\d0s)\b)",
    re.IGNORECASE,
)
VANISH_TRAP_RE = re.compile(r"\b(disappears?|vanishes?|dissolves?\s+away|teleports?)\b", re.IGNORECASE)
GENDER_WORD_RE = re.compile(r"\b(man|woman|male|female|gentleman|lady)\b", re.IGNORECASE)

RETIRED_MODELS = {"omni-flash", "veo-fast", "veo-quality", "image4", "imagen4"}
ACTIVE_VIDEO_MODELS = {"omni-1.2", "veo-lite"}
MODEL_REF_CAPS = {"omni-1.2": 7, "veo-lite": 3}
VEOLITE_DURATIONS = {4, 6, 8}
VALID_MOVES = {
    "locked_still": "fixed and completely still on a locked tripod",
    "slow_push_in": "slow motivated dolly push-in",
    "pull_back": "measured dolly pull-back",
    "lateral_track": "smooth lateral tracking move",
    "pan_reveal": "controlled horizontal pan",
    "tilt_reveal": "controlled vertical tilt",
}
VALID_SCALES = {"WS", "MS", "MCU", "CU", "ECU", "OTS", "INSERT"}
VALID_MODES = {"r2v", "composited_i2v", "i2v", "extend", "chain", "t2v"}
MAX_PROMPT_CHARS = 1400
MAX_WPS = 2.5


class CompileFailure(Exception):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def toml_str(val: str) -> str:
    return json.dumps(val, ensure_ascii=False)


def count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+", text))


def validate_bible(bible: dict, lane: str, multi_shot: bool, errors: list[str]) -> None:
    style_tokens = str(bible.get("style_tokens", "")).strip()
    if not style_tokens:
        errors.append("bible.style_tokens is empty")
    if FORMAT_TRAP_RE.search(style_tokens):
        errors.append(f"bible.style_tokens contains banned format/cinematic token: {style_tokens!r}")

    locations = bible.get("locations") or {}
    if not locations:
        errors.append("bible.locations must define at least one location")
    media_stems: list[str] = []
    for loc_id, loc in locations.items():
        geom = str(loc.get("geometry", "")).strip()
        if not geom:
            errors.append(f"location '{loc_id}' missing verbatim geometry paragraph")
        if FORMAT_TRAP_RE.search(geom) or FORMAT_TRAP_RE.search(str(loc.get("description", ""))):
            errors.append(f"location '{loc_id}' contains banned format/cinematic token")
        anchor = str(loc.get("anchor_plate", "")).strip()
        if anchor:
            media_stems.append(Path(anchor).stem.lower())
        for p_path in (loc.get("plates") or {}).values():
            media_stems.append(Path(str(p_path)).stem.lower())
        for st_id, st_text in (loc.get("lighting_states") or {}).items():
            if LIGHT_TRAVEL_RE.search(str(st_text)):
                errors.append(
                    f"location '{loc_id}' lighting_state '{st_id}' uses intra-shot travel verb: {st_text!r}"
                )
            if FORMAT_TRAP_RE.search(str(st_text)):
                errors.append(f"location '{loc_id}' lighting_state '{st_id}' uses banned format token")

    props = bible.get("props") or {}
    for prop_id, prop in props.items():
        if not str(prop.get("scale_anchor", "")).strip():
            errors.append(f"prop '{prop_id}' missing scale_anchor")
        if prop.get("has_text") and not str(prop.get("glyph_master", "")).strip():
            errors.append(f"prop '{prop_id}' has_text=true without glyph_master")
        sheet = str(prop.get("sheet", "")).strip()
        if sheet:
            media_stems.append(Path(sheet).stem.lower())

    cast = bible.get("cast") or {}
    base_faces: dict[str, str] = {}
    for cast_key, member in cast.items():
        face = str(member.get("face_prompt", "")).strip()
        gender = str(member.get("gender_noun", "")).strip()
        wardrobe = str(member.get("wardrobe_token", "")).strip()
        rung = int(member.get("rung", 4))

        if not face or not GENDER_WORD_RE.search(face) or not GENDER_WORD_RE.search(gender):
            errors.append(f"cast '{cast_key}' requires explicit adult gender word in gender_noun and face_prompt")
        if AGE_TRAP_RE.search(face) or AGE_TRAP_RE.search(gender) or AGE_TRAP_RE.search(str(member.get("body_prompt", ""))):
            errors.append(f"cast '{cast_key}' contains banned age phrasing")
        if not wardrobe:
            errors.append(f"cast '{cast_key}' missing verbatim wardrobe_token")

        base_name = str(member.get("base_character", cast_key))
        if base_name in base_faces and base_faces[base_name] != face:
            errors.append(
                f"cast '{cast_key}' shares base_character '{base_name}' with non-identical face_prompt"
            )
        base_faces[base_name] = face

        if multi_shot and rung == 4:
            errors.append(f"cast '{cast_key}' uses Rung 4 prose-only on a multi-shot film")
        if rung > 1 and not str(member.get("rung_blocker", "")).strip():
            errors.append(f"cast '{cast_key}' on Rung {rung} must record non-empty rung_blocker")
        if rung == 1:
            if lane == "B" and not str(member.get("entity_id", "")).strip():
                errors.append(f"cast '{cast_key}' cannot mint Rung 1 entity on Lane B (character create exits 7)")
            for stem in media_stems:
                if cast_key.lower() in stem:
                    errors.append(
                        f"media filename stem '{stem}' collides with Rung 1 character '@{cast_key}' picker"
                    )


def select_model(shot: dict, ref_count: int, errors: list[str]) -> str:
    sid = shot.get("id", "?")
    explicit = str(shot.get("model", "")).strip()
    mode = shot.get("mode", "")
    dur = int(shot.get("duration", 8))

    if explicit in RETIRED_MODELS:
        errors.append(f"shot '{sid}' names retired model '{explicit}'; use omni-1.2 or veo-lite")
        return "omni-1.2"
    if explicit and explicit not in ACTIVE_VIDEO_MODELS:
        errors.append(f"shot '{sid}' names unsupported video model '{explicit}'")
        return "omni-1.2"

    if mode == "chain":
        if explicit == "omni-1.2":
            errors.append(f"shot '{sid}' mode 'chain' rejects Omni models; use veo-lite")
        model = "veo-lite"
    elif explicit:
        model = explicit
    elif ref_count > 3 or dur not in VEOLITE_DURATIONS or mode in ("r2v", "composited_i2v", "i2v"):
        model = "omni-1.2"
    else:
        model = "veo-lite"

    cap = MODEL_REF_CAPS[model]
    if mode not in ("i2v", "composited_i2v") and ref_count > cap:
        errors.append(f"shot '{sid}' attaches {ref_count} references, exceeding {model} cap of {cap}")

    if model == "veo-lite" and dur not in VEOLITE_DURATIONS:
        errors.append(f"shot '{sid}' duration {dur}s invalid for veo-lite (allowed: 4, 6, 8)")
    if model == "omni-1.2":
        if not (3 <= dur <= 15):
            errors.append(f"shot '{sid}' duration {dur}s invalid for omni-1.2 (allowed: 3..15)")
        if shot.get("end_frame") and dur > 10:
            errors.append(f"shot '{sid}' duration {dur}s exceeds 10s end-frame cap on omni-1.2")
    return model


def compile_project(film_dir: Path, check_only: bool = False) -> dict:
    prod_path = film_dir / "production.json"
    bible_path = film_dir / "bible.json"
    shots_path = film_dir / "shots.json"
    script_path = film_dir / "script.md"

    for p in (prod_path, bible_path, shots_path):
        if not p.is_file():
            raise CompileFailure([f"missing required file: {p.name}"])

    prod = json.loads(prod_path.read_text(encoding="utf-8"))
    bible = json.loads(bible_path.read_text(encoding="utf-8"))
    shots_doc = json.loads(shots_path.read_text(encoding="utf-8"))
    script_text = script_path.read_text(encoding="utf-8") if script_path.is_file() else ""

    errors: list[str] = []
    aspect = prod.get("aspect", "16:9")
    lane = prod.get("lane", "A")
    audio_mode = prod.get("audio_mode", "native_dialogue")

    shots_list = shots_doc.get("shots") or []
    if not shots_list:
        errors.append("shots.json must contain at least one shot")

    validate_bible(bible, lane=lane, multi_shot=len(shots_list) > 1, errors=errors)

    scenes_by_id = {sc["scene_id"]: sc for sc in (shots_doc.get("scenes") or []) if "scene_id" in sc}
    locations = bible.get("locations") or {}
    setups = bible.get("setups") or {}
    cast_map = bible.get("cast") or {}
    props_map = bible.get("props") or {}
    avoid_list = bible.get("avoid_tokens") or [
        "border",
        "letterbox bars",
        "vignette",
        "frame edges",
        "text overlay",
        "watermark",
    ]

    seen_ids: set[str] = set()
    compiled_shots: list[dict] = []
    extend_Chain_counts: dict[str, int] = {}

    for shot in shots_list:
        sid = str(shot.get("id", ""))
        if not SHOT_ID_RE.fullmatch(sid):
            errors.append(f"shot id '{sid}' must match [a-z]{{2}}\\d{{2}} for clip_qa.py")
        if sid in seen_ids:
            errors.append(f"duplicate shot id '{sid}'")
        seen_ids.add(sid)

        mode = str(shot.get("mode", ""))
        if mode not in VALID_MODES:
            errors.append(f"shot '{sid}' invalid mode '{mode}'")
            continue

        sc_id = str(shot.get("scene_id", ""))
        scene = scenes_by_id.get(sc_id)
        if not scene:
            errors.append(f"shot '{sid}' references unknown scene_id '{sc_id}'")
            continue

        setup_id = str(shot.get("setup", ""))
        setup = setups.get(setup_id)
        if not setup:
            errors.append(f"shot '{sid}' references unknown setup '{setup_id}'")
            continue

        loc_id = scene.get("location", "")
        if setup.get("location") != loc_id:
            errors.append(f"shot '{sid}' setup '{setup_id}' location mismatch with scene '{sc_id}'")
        if setup.get("axis_owner") != scene.get("axis_owner"):
            errors.append(
                f"shot '{sid}' setup '{setup_id}' breaks 180-degree axis_owner "
                f"(setup={setup.get('axis_owner')!r}, scene={scene.get('axis_owner')!r})"
            )
        scale = str(setup.get("scale", "MS"))
        if scale not in VALID_SCALES:
            errors.append(f"setup '{setup_id}' invalid shot scale '{scale}'")
        optics = str(setup.get("optics", "")).strip()
        if FORMAT_TRAP_RE.search(optics):
            errors.append(f"setup '{setup_id}' optics contains banned format/cinematic token: {optics!r}")

        loc = locations.get(loc_id)
        if not loc:
            errors.append(f"scene '{sc_id}' references unknown location '{loc_id}'")
            continue

        plate_key = str(setup.get("plate_key", ""))
        plate_path = (loc.get("plates") or {}).get(plate_key, "")
        if mode in ("r2v", "composited_i2v") and not plate_path:
            errors.append(f"shot '{sid}' requires a valid location plate for setup '{setup_id}'")

        lstate_key = str(shot.get("lighting_state", ""))
        lstate_text = (loc.get("lighting_states") or {}).get(lstate_key, "")
        if not lstate_text:
            errors.append(f"shot '{sid}' references unknown lighting_state '{lstate_key}'")

        move = str(shot.get("camera_move", "locked_still"))
        if move not in VALID_MOVES:
            errors.append(f"shot '{sid}' invalid camera_move '{move}'")
            move = "locked_still"
        if move != "locked_still" and not str(shot.get("move_motivation", "")).strip():
            errors.append(f"shot '{sid}' camera_move '{move}' requires non-empty move_motivation")

        # Cast & face-bearing reference budget
        primary_key = str(shot.get("primary_subject", "")).strip()
        secondary_keys = list(shot.get("secondary_cast") or [])
        cast_prose_parts: list[str] = []
        entity_ref: tuple[str, str] | None = None
        face_image_ref: str = ""

        if primary_key:
            member = cast_map.get(primary_key)
            if not member:
                errors.append(f"shot '{sid}' unknown primary_subject '{primary_key}'")
            else:
                cast_prose_parts.append(
                    f"{primary_key}, {member['gender_noun']} wearing {member['wardrobe_token']}"
                )
                rung = int(member.get("rung", 4))
                if rung == 1 and member.get("entity_id"):
                    entity_ref = (str(member["entity_id"]), primary_key)
                elif rung in (2, 3) and member.get("plate"):
                    face_image_ref = str(member["plate"])

        for sec_key in secondary_keys:
            sec = cast_map.get(sec_key)
            if not sec:
                errors.append(f"shot '{sid}' unknown secondary_cast '{sec_key}'")
            else:
                cast_prose_parts.append(
                    f"secondary figure: {sec['gender_noun']} wearing {sec['wardrobe_token']}"
                )

        if shot.get("extra_face_ref"):
            errors.append(f"shot '{sid}' attaches more than one face-bearing reference")

        # Ordered references: character -> environment -> props
        prop_refs: list[str] = []
        for pid in shot.get("props") or []:
            pr = props_map.get(pid)
            if not pr:
                errors.append(f"shot '{sid}' unknown prop '{pid}'")
            elif pr.get("sheet"):
                prop_refs.append(str(pr["sheet"]))

        image_refs: list[str] = []
        if face_image_ref:
            image_refs.append(face_image_ref)
        if plate_path:
            image_refs.append(plate_path)
        image_refs.extend(prop_refs)

        total_refs = (1 if entity_ref else 0) + len(image_refs)
        if mode == "composited_i2v" and total_refs > 10:
            errors.append(f"shot '{sid}' composited_i2v exceeds nano2 cap of 10 references ({total_refs})")

        dur = int(shot.get("duration", 8))
        model = select_model(shot, ref_count=total_refs, errors=errors)

        if mode == "extend":
            src = str(shot.get("extend_from", "")).strip()
            if not src:
                errors.append(f"shot '{sid}' mode 'extend' requires extend_from shot id")
            else:
                extend_Chain_counts[src] = extend_Chain_counts.get(src, 0) + 1
                if lane == "B" and src in [s.get("id") for s in shots_list if s.get("mode") == "extend"]:
                    errors.append(f"shot '{sid}' multi-segment extend is unsupported on Lane B (exits 36)")

        start_state = str(shot.get("start_state", "")).strip()
        action = str(shot.get("action", "")).strip()
        if not action:
            errors.append(f"shot '{sid}' missing action")
        for field_name, txt in (("start_state", start_state), ("action", action)):
            if FORMAT_TRAP_RE.search(txt):
                errors.append(f"shot '{sid}' {field_name} contains banned format/cinematic token")
            if AGE_TRAP_RE.search(txt):
                errors.append(f"shot '{sid}' {field_name} contains banned age phrasing")
            if VANISH_TRAP_RE.search(txt):
                errors.append(f"shot '{sid}' {field_name} uses disappearance trap verb; hide prop physically instead")

        # Dialogue & speech budget
        dialogue_rows = shot.get("dialogue") or []
        speakers = {str(d.get("speaker", "")) for d in dialogue_rows}
        if len(speakers) > 2:
            errors.append(f"shot '{sid}' has {len(speakers)} speakers; sync breaks above 2")
        spoken_words = 0
        formatted_lines: list[str] = []
        for d in dialogue_rows:
            spk = str(d.get("speaker", "")).strip()
            dlv = str(d.get("delivery", "natural")).strip()
            wds = str(d.get("words", "")).strip()
            if script_text and wds not in script_text:
                errors.append(f"shot '{sid}' dialogue line not verbatim in script.md: {wds!r}")
            spoken_words += count_words(wds)
            formatted_lines.append(f'{spk} says, {dlv}: "{wds}"')

        if dur > 0 and (spoken_words / dur) > MAX_WPS:
            errors.append(
                f"shot '{sid}' dialogue density {spoken_words / dur:.2f} wps exceeds {MAX_WPS} wps "
                f"({spoken_words} words in {dur}s); split across shots without rewriting script.md"
            )

        # Assemble 8-slot prompt
        slot_style = (
            f"full-frame {aspect} image filling the entire frame edge to edge, no bars, no border. "
            f"{bible['style_tokens'].strip()}. {optics}."
        )
        acoustics = ", still air, quiet room acoustics" if (formatted_lines and audio_mode == "native_dialogue") else ""
        slot_setting = f"Setting: {loc.get('description', '').strip()}; {lstate_text}{acoustics}."
        slot_geometry = f"Geometry: {loc['geometry'].strip()}."
        slot_cast = (
            f"Cast: {'; '.join(cast_prose_parts)}." if cast_prose_parts else "Cast: no people in frame."
        )
        slot_setup = (
            f"Setup {setup_id}: {scale}, {setup.get('angle', 'eye_level')}, {setup.get('framing', '').strip()}, "
            f"{scene.get('axis_owner')} on screen-left, camera {VALID_MOVES[move]}."
        )
        slot_action = f"Action: {start_state + '. ' if start_state else ''}{action}."
        slot_dialogue = "Dialogue: " + (" ".join(formatted_lines) if formatted_lines else "No spoken dialogue.")
        slot_avoid = f"Avoid: {', '.join(avoid_list)}."

        prompt = " ".join(
            [
                slot_style,
                slot_setting,
                slot_geometry,
                slot_cast,
                slot_setup,
                slot_action,
                slot_dialogue,
                slot_avoid,
            ]
        )
        if len(prompt) > MAX_PROMPT_CHARS:
            errors.append(
                f"shot '{sid}' compiled prompt is {len(prompt)} chars (limit {MAX_PROMPT_CHARS}); "
                "split the shot rather than truncating geometry or plates"
            )

        payload_sig = json.dumps(
            {
                "prompt": prompt,
                "mode": mode,
                "model": model,
                "duration": dur,
                "aspect": aspect,
                "entity": entity_ref,
                "refs": image_refs,
            },
            sort_keys=True,
        )
        shot_hash = hashlib.sha256(payload_sig.encode("utf-8")).hexdigest()
        compiled_shots.append(
            {
                "id": sid,
                "mode": mode,
                "model": model,
                "duration": dur,
                "prompt": prompt,
                "entity_ref": entity_ref,
                "image_refs": image_refs,
                "initial_frame": str(shot.get("initial_frame", "")),
                "extend_from": str(shot.get("extend_from", "")),
                "quoted_credits": int(shot.get("quoted_credits", 10)),
                "hash": shot_hash,
            }
        )

    if errors:
        raise CompileFailure(errors)

    prev_hashes = prod.get("compiled_hashes") or {}
    rebill_shots = [cs["id"] for cs in compiled_shots if prev_hashes.get(cs["id"]) != cs["hash"]]

    if not check_only:
        prompts_dir = film_dir / "build" / "prompts"
        prompts_dir.mkdir(parents=True, exist_ok=True)
        for cs in compiled_shots:
            (prompts_dir / f"{cs['id']}.txt").write_text(cs["prompt"] + "\n", encoding="utf-8")

        run_sh = render_run_sh(film_dir, prod, compiled_shots)
        run_path = film_dir / "build" / "run.sh"
        run_path.write_text(run_sh, encoding="utf-8")
        run_path.chmod(0o755)

        movie_path = film_dir / "build" / "movie.toml"
        if lane == "A":
            movie_path.write_text(render_movie_toml(prod, bible, compiled_shots), encoding="utf-8")
        elif movie_path.exists():
            movie_path.unlink()

        chain_shots = [cs for cs in compiled_shots if cs["mode"] == "chain"]
        chain_path = film_dir / "build" / "chain.jsonl"
        if chain_shots:
            chain_lines = [
                json.dumps(
                    {
                        "id": cs["id"],
                        "prompt": cs["prompt"],
                        "model": cs["model"],
                        "duration": cs["duration"],
                        "aspect": aspect,
                    },
                    ensure_ascii=False,
                )
                for cs in chain_shots
            ]
            chain_path.write_text("\n".join(chain_lines) + "\n", encoding="utf-8")
        elif chain_path.exists():
            chain_path.unlink()

        prod["compiled_hashes"] = {cs["id"]: cs["hash"] for cs in compiled_shots}
        prod_path.write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")

    return {
        "film_dir": str(film_dir),
        "lane": lane,
        "shot_count": len(compiled_shots),
        "rebill_count": len(rebill_shots),
        "rebill_shots": rebill_shots,
    }


def render_run_sh(film_dir: Path, prod: dict, compiled_shots: list[dict]) -> str:
    gate_py = Path(__file__).resolve().parent / "gate_state.py"
    proj = prod.get("project_id", "")
    aspect = prod.get("aspect", "16:9")
    ceiling = prod.get("credit_ceiling")

    lines = [
        "#!/usr/bin/env bash",
        "# Generated by compile_film.py. Do not edit by hand.",
        "set -euo pipefail",
        f"cd {shlex.quote(str(film_dir))}",
        "",
    ]
    proj_flags = f" --project {shlex.quote(proj)}" if proj else ""
    cap_flags = f" --max-credits {int(ceiling)}" if ceiling is not None else ""

    for cs in compiled_shots:
        sid = cs["id"]
        prompt_q = shlex.quote(cs["prompt"])
        out_clip = f"clips/{sid}.mp4"
        mode = cs["mode"]
        model = cs["model"]
        dur = cs["duration"]

        lines.append(f"# Shot {sid} ({mode}, {model}, {dur}s)")
        if mode == "composited_i2v":
            start_png = f"plates/{sid}_start.png"
            i2i_parts = [f"gflow image i2i {prompt_q} --model nano2 --aspect {shlex.quote(aspect)}{proj_flags}"]
            if cs["entity_ref"]:
                ent_id, ent_name = cs["entity_ref"]
                i2i_parts.append(
                    f"--reference-entity {shlex.quote(ent_id)} --reference-entity-name {shlex.quote(ent_name)}"
                )
            for ref in cs["image_refs"]:
                i2i_parts.append(f"--ref {shlex.quote(ref)}")
            i2i_parts.append(f"--out-file {shlex.quote(start_png)} --json")
            lines.append(" ".join(i2i_parts))
            vid_cmd = (
                f"gflow video i2v --initial-frame {shlex.quote(start_png)} {prompt_q} "
                f"--model {shlex.quote(model)} --duration {dur} --aspect {shlex.quote(aspect)}"
                f"{proj_flags}{cap_flags} --out-file {shlex.quote(out_clip)} --json"
            )
        elif mode == "i2v":
            vid_cmd = (
                f"gflow video i2v --initial-frame {shlex.quote(cs['initial_frame'])} {prompt_q} "
                f"--model {shlex.quote(model)} --duration {dur} --aspect {shlex.quote(aspect)}"
                f"{proj_flags}{cap_flags} --out-file {shlex.quote(out_clip)} --json"
            )
        elif mode == "extend":
            src_clip = f"clips/{cs['extend_from']}.mp4"
            vid_cmd = (
                f"gflow video extend {shlex.quote(src_clip)} {prompt_q} "
                f"--duration {dur}{proj_flags}{cap_flags} --json"
            )
        else:
            v_parts = [
                f"gflow video generate {prompt_q} --model {shlex.quote(model)} "
                f"--duration {dur} --aspect {shlex.quote(aspect)}{proj_flags}{cap_flags}"
            ]
            if cs["entity_ref"]:
                ent_id, ent_name = cs["entity_ref"]
                v_parts.append(
                    f"--reference-entity {shlex.quote(ent_id)} --reference-entity-name {shlex.quote(ent_name)}"
                )
            for ref in cs["image_refs"]:
                v_parts.append(f"--ref {shlex.quote(ref)}")
            v_parts.append(f"--out-file {shlex.quote(out_clip)} --json")
            vid_cmd = " ".join(v_parts)

        lines.append(
            f"python3 {shlex.quote(str(gate_py))} log-submit . --shot {shlex.quote(sid)} "
            f"--command {shlex.quote(vid_cmd)} --quoted-credits {cs['quoted_credits']}"
        )
        lines.append(f"if {vid_cmd}; then")
        lines.append(
            f"  python3 {shlex.quote(str(gate_py))} record-result . --shot {shlex.quote(sid)} "
            f"--state succeeded --charged-credits {cs['quoted_credits']}"
        )
        lines.append("else")
        lines.append("  rc=$?")
        lines.append("  if [ \"$rc\" -eq 9 ] || [ \"$rc\" -eq 7 ]; then")
        lines.append(
            f"    python3 {shlex.quote(str(gate_py))} record-result . --shot {shlex.quote(sid)} "
            "--state timeout_reconcile --note 'Exit 7/9: reconcile project media before resubmitting'"
        )
        lines.append("  else")
        lines.append(
            f"    python3 {shlex.quote(str(gate_py))} record-result . --shot {shlex.quote(sid)} --state failed"
        )
        lines.append("  fi")
        lines.append("  exit \"$rc\"")
        lines.append("fi")
        lines.append("")

    return "\n".join(lines)


def render_movie_toml(prod: dict, bible: dict, compiled_shots: list[dict]) -> str:
    lines = [
        "# Generated by compile_film.py for Lane A. Do not edit by hand.",
        f"title = {toml_str(prod.get('title', 'Film'))}",
        f"aspect = {toml_str(prod.get('aspect', '16:9'))}",
    ]
    if prod.get("project_id"):
        lines.append(f"project = {toml_str(prod['project_id'])}")
    lines.append("")

    for cast_key, member in (bible.get("cast") or {}).items():
        if int(member.get("rung", 4)) == 1:
            lines.extend(
                [
                    "[[characters]]",
                    f"name = {toml_str(cast_key)}",
                    'identity = "entity"',
                    f"face_prompt = {toml_str(member['face_prompt'])}",
                    f"body_prompt = {toml_str(member.get('body_prompt', ''))}",
                    f"voice = {toml_str(member.get('voice', ''))}",
                    "",
                ]
            )

    for cs in compiled_shots:
        lines.extend(
            [
                "[[scenes]]",
                f"id = {toml_str(cs['id'])}",
                f"model = {toml_str(cs['model'])}",
                f"duration = {cs['duration']}",
                f"prompt = {toml_str(cs['prompt'])}",
            ]
        )
        if cs["mode"] == "composited_i2v":
            lines.append(f"initial_frame = {toml_str('plates/' + cs['id'] + '_start.png')}")
        elif cs["entity_ref"]:
            lines.append(f"character = {toml_str(cs['entity_ref'][1])}")
        if cs["image_refs"] and cs["mode"] != "composited_i2v":
            refs_toml = ", ".join(toml_str(r) for r in cs["image_refs"])
            lines.append(f"refs = [{refs_toml}]")
        lines.append("")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Validate and compile film-studio prompts and runners.")
    p.add_argument("film_dir", type=Path)
    p.add_argument("--check-only", action="store_true")
    p.add_argument("--json", action="store_true", dest="as_json")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = compile_project(args.film_dir.resolve(), check_only=args.check_only)
    except CompileFailure as exc:
        for err in exc.errors:
            print(f"COMPILE ERROR: {err}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"compiled {result['shot_count']} shots (lane={result['lane']}, "
            f"rebill={result['rebill_count']}: {result['rebill_shots']})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
