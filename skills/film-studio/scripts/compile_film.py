#!/usr/bin/env python3
"""Compile bible.json, shots.json, models.json, and script.md into validated 8-slot prompts and requests."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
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
URL_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")

VALID_MOVES = {
    "locked_still": "fixed and completely still on a locked tripod",
    "slow_push_in": "slow motivated dolly push-in",
    "pull_back": "measured dolly pull-back",
    "lateral_track": "smooth lateral tracking move",
    "pan_reveal": "controlled horizontal pan",
    "tilt_reveal": "controlled vertical tilt",
}
VALID_SCALES = {"WS", "MS", "MCU", "CU", "ECU", "OTS", "INSERT"}
VALID_MODES = {"t2v", "r2v", "i2v", "composited_i2v", "chain"}
VALID_AUDIO_MODES = {"native_dialogue", "voiceover_post", "silent_strip"}
IMAGE_PARAM_PREFERENCE = ("reference_image_urls", "image_urls", "image_url")
MAX_NUMERIC_DURATION_RANGE = 1000
MAX_PROMPT_CHARS = 1400
MAX_WPS = 2.5


class CompileFailure(Exception):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+", text))


def _parse_strict_int(val: object) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        stripped = val.strip()
        if stripped.isdigit():
            return int(stripped)
    return None


def _enum_option_values(param: dict) -> list:
    options = param.get("options")
    if not isinstance(options, list):
        return []
    return [opt["value"] for opt in options if isinstance(opt, dict) and "value" in opt]


def _param_specs_by_name(raw: dict) -> dict[str, dict]:
    result: dict[str, dict] = {}
    for item in raw.get("params") or []:
        if isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"]:
            result[item["name"]] = item
    return result


def normalize_model_constraints(raw: dict) -> dict:
    """Derive normalized model constraints from a raw nov.ai model object."""
    params_list = [
        p for p in (raw.get("params") or []) if isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"]
    ]
    params_by_name = {p["name"]: p for p in params_list}

    param_names = [p["name"] for p in params_list]
    required_params = [p["name"] for p in params_list if p.get("required") is True]

    durations: list[int] = []
    duration_param: str | None = None
    for cand_name in ("duration", "seconds"):
        spec = params_by_name.get(cand_name)
        if spec is None:
            continue
        p_type = spec.get("type")
        parsed: list[int] = []
        if p_type == "enum" or "options" in spec:
            for v in _enum_option_values(spec):
                n = _parse_strict_int(v)
                if n is not None and n not in parsed:
                    parsed.append(n)
        elif p_type in ("integer", "number"):
            lo = spec.get("min")
            hi = spec.get("max")
            if (
                isinstance(lo, (int, float))
                and not isinstance(lo, bool)
                and isinstance(hi, (int, float))
                and not isinstance(hi, bool)
                and math.isfinite(lo)
                and math.isfinite(hi)
                and lo <= hi
                and (hi - lo + 1) <= MAX_NUMERIC_DURATION_RANGE
            ):
                parsed = list(range(math.ceil(lo), math.floor(hi) + 1))
        if parsed:
            durations = parsed
            duration_param = cand_name
            break

    aspect_ratios: list[str] = []
    ar_spec = params_by_name.get("aspect_ratio")
    if ar_spec is not None:
        for v in _enum_option_values(ar_spec):
            s = str(v).strip()
            if s and s.lower() != "auto":
                aspect_ratios.append(s)

    image_candidates = [
        p for p in params_list if p.get("type") == "file_url" and p.get("file_type") == "image"
    ]
    image_spec: dict | None = None
    for pref in IMAGE_PARAM_PREFERENCE:
        for cand in image_candidates:
            if cand["name"] == pref:
                image_spec = cand
                break
        if image_spec is not None:
            break
    if image_spec is None and image_candidates:
        image_spec = image_candidates[0]

    if image_spec is None:
        image_param: str | None = None
        max_reference_images = 0
    else:
        image_param = image_spec["name"]
        if image_spec.get("multiple") is True:
            mf = image_spec.get("max_files")
            max_reference_images = mf if (isinstance(mf, int) and not isinstance(mf, bool) and mf > 0) else 0
        else:
            max_reference_images = 1

    image_mode_options: list[str] = []
    im_spec = params_by_name.get("image_mode")
    if im_spec is not None and (im_spec.get("type") == "enum" or "options" in im_spec):
        image_mode_options = [str(v) for v in _enum_option_values(im_spec)]

    first_frame = "first_frame" in image_mode_options or (
        image_spec is not None
        and not bool(image_spec.get("multiple"))
        and bool(image_spec.get("required"))
    )

    voice_options: list[str] = []
    voice_spec = params_by_name.get("voice")
    if voice_spec is not None and (voice_spec.get("type") == "enum" or "options" in voice_spec):
        voice_options = [str(v) for v in _enum_option_values(voice_spec)]

    combinations = raw.get("combinations") if "combinations" in raw else None

    return {
        "durations": durations,
        "duration_param": duration_param,
        "aspect_ratios": aspect_ratios,
        "image_param": image_param,
        "max_reference_images": max_reference_images,
        "first_frame": first_frame,
        "param_names": param_names,
        "required_params": required_params,
        "combinations": combinations,
        "image_mode_options": image_mode_options,
        "voice_options": voice_options,
    }


def format_duration_value(raw: dict, duration_param: str, dur: int) -> str | int:
    spec = _param_specs_by_name(raw).get(duration_param)
    if spec is not None and (spec.get("type") == "enum" or "options" in spec):
        for val in _enum_option_values(spec):
            if _parse_strict_int(val) == dur:
                return val
    return int(dur)


def validate_combinations(
    combinations: object,
    duration_param: str,
    dur: int,
    resolution: object,
    model_id: str,
    sid: str,
    errors: list[str],
) -> None:
    if combinations is None:
        return
    if resolution is None:
        errors.append(f"shot '{sid}' requires resolution to verify model '{model_id}' combinations")
        return

    res_str = str(resolution)
    if isinstance(combinations, list):
        for item in combinations:
            if not isinstance(item, dict):
                errors.append(f"model '{model_id}' has uninterpretable combinations structure")
                return
            has_dur = duration_param in item or "duration" in item
            if not (has_dur and "resolution" in item):
                errors.append(f"model '{model_id}' has uninterpretable combinations structure")
                return
        for item in combinations:
            raw_d = item[duration_param] if duration_param in item else item["duration"]
            if _parse_strict_int(raw_d) == dur and str(item["resolution"]) == res_str:
                return
        errors.append(
            f"shot '{sid}' (duration={dur}, resolution={res_str!r}) is not listed in model '{model_id}' combinations"
        )
        return

    if isinstance(combinations, dict) and combinations:
        keys = list(combinations.keys())
        vals = list(combinations.values())
        if all(_parse_strict_int(k) is not None for k in keys) and all(isinstance(v, list) for v in vals):
            for k, v_list in combinations.items():
                if _parse_strict_int(k) == dur and any(str(x) == res_str for x in v_list):
                    return
            errors.append(
                f"shot '{sid}' (duration={dur}, resolution={res_str!r}) is not listed in model '{model_id}' combinations"
            )
            return
        if (
            all(_parse_strict_int(k) is None for k in keys)
            and all(isinstance(v, list) and all(_parse_strict_int(x) is not None for x in v) for v in vals)
        ):
            allowed_durs = combinations.get(res_str)
            if isinstance(allowed_durs, list) and any(_parse_strict_int(x) == dur for x in allowed_durs):
                return
            errors.append(
                f"shot '{sid}' (duration={dur}, resolution={res_str!r}) is not listed in model '{model_id}' combinations"
            )
            return

    errors.append(f"model '{model_id}' has uninterpretable combinations structure")


def _fill_and_validate_params(
    *,
    params: dict,
    raw: dict,
    constraints: dict,
    model_id: str,
    req_id: str,
    req_label: str,
    provides_image: bool,
    defaulted_params: list[dict],
    errors: list[str],
) -> None:
    specs = _param_specs_by_name(raw)
    param_names = set(constraints["param_names"])
    image_param = constraints["image_param"]

    for req_name in constraints["required_params"]:
        if req_name in params:
            continue
        if req_name == image_param and provides_image:
            continue
        spec = specs.get(req_name)
        if spec is not None and spec.get("only_if"):
            errors.append(
                f"{req_label} missing required param '{req_name}' with only_if condition for model '{model_id}'"
            )
        elif spec is not None and spec.get("default") is not None:
            params[req_name] = spec["default"]
            defaulted_params.append({"id": req_id, "param": req_name, "value": spec["default"]})
        else:
            errors.append(f"{req_label} missing required param '{req_name}' for model '{model_id}'")

    for key in params:
        if key not in param_names:
            errors.append(f"{req_label} sets param '{key}' not in model '{model_id}' param_names")


def _resolve_reference_file(film_dir: Path, rel_path: str, label: str, errors: list[str]) -> dict:
    if URL_SCHEME_RE.match(rel_path):
        errors.append(f"{label} reference '{rel_path}' must be a local path, not a URL")
        return {"path": rel_path, "sha256": None}
    ref_p = Path(rel_path)
    if ref_p.is_absolute():
        errors.append(f"{label} reference '{rel_path}' must be relative to the film directory")
        return {"path": rel_path, "sha256": None}
    film_root = film_dir.resolve()
    candidate = (film_root / ref_p).resolve()
    if not candidate.is_relative_to(film_root):
        errors.append(f"{label} reference '{rel_path}' escapes the film directory")
        return {"path": rel_path, "sha256": None}
    digest = hashlib.sha256(candidate.read_bytes()).hexdigest() if candidate.is_file() else None
    return {"path": rel_path, "sha256": digest}


def compute_request_hash(
    *,
    kind: str,
    model: str,
    server_id: str,
    params: dict,
    image_param: str | None,
    reference_files: list[dict],
    start_frame: dict | None,
    depends_on_hashes: list[str],
) -> str:
    canonical = json.dumps(
        {
            "kind": kind,
            "model": model,
            "server_id": server_id,
            "params": params,
            "image_param": image_param,
            "reference_files": [
                {"path": rf["path"], "sha256": rf["sha256"]} for rf in reference_files
            ],
            "start_frame": start_frame,
            "depends_on_hashes": depends_on_hashes,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# requests.json entry builder.
# start_frame uses one of three source values:
#   - "request:<id>_start"             (composited_i2v generated start frame)
#   - "clip_last_frame:clips/<id>.mp4" (chain extracted last frame)
#   - "file" (with "sha256")           (i2v start frame supplied as a local file)
def _make_request(
    *,
    req_id: str,
    kind: str,
    model: str,
    server_id: str,
    params: dict,
    image_param: str | None,
    reference_files: list[dict],
    start_frame: dict | None,
    depends_on: list[str],
    request_hashes: dict[str, str],
) -> dict:
    dep_hashes = [request_hashes.get(dep_id, "") for dep_id in depends_on]
    req_hash = compute_request_hash(
        kind=kind,
        model=model,
        server_id=server_id,
        params=params,
        image_param=image_param,
        reference_files=reference_files,
        start_frame=start_frame,
        depends_on_hashes=dep_hashes,
    )
    request_hashes[req_id] = req_hash
    return {
        "id": req_id,
        "kind": kind,
        "model": model,
        "server_id": server_id,
        "strict": True,
        "params": params,
        "image_param": image_param,
        "reference_files": reference_files,
        "start_frame": start_frame,
        "depends_on": depends_on,
        "hash": req_hash,
    }


def load_and_validate_models(
    models_doc: dict, audio_mode: str, errors: list[str]
) -> tuple[dict[str, str | None], dict[str, dict], dict[str, dict]]:
    if not isinstance(models_doc, dict):
        errors.append("models.json must be a JSON object")
        return {}, {}, {}

    raw_defaults = models_doc.get("defaults")
    raw_models = models_doc.get("models")
    if not isinstance(raw_defaults, dict):
        errors.append("models.json missing 'defaults' object")
        raw_defaults = {}
    if not isinstance(raw_models, dict) or not raw_models:
        errors.append("models.json missing non-empty 'models' mapping")
        raw_models = {}

    defaults: dict[str, str | None] = {
        "video": str(raw_defaults.get("video") or "").strip() or None,
        "image": str(raw_defaults.get("image") or "").strip() or None,
        "voice": str(raw_defaults.get("voice") or "").strip() or None,
    }

    if not defaults["video"]:
        errors.append("models.json missing defaults.video")
    elif defaults["video"] not in raw_models:
        errors.append(f"models.json defaults.video '{defaults['video']}' is not in models")

    if not defaults["image"]:
        errors.append("models.json missing defaults.image")
    elif defaults["image"] not in raw_models:
        errors.append(f"models.json defaults.image '{defaults['image']}' is not in models")

    if audio_mode == "voiceover_post":
        if not defaults["voice"]:
            errors.append("models.json missing defaults.voice required for audio_mode 'voiceover_post'")
        elif defaults["voice"] not in raw_models:
            errors.append(f"models.json defaults.voice '{defaults['voice']}' is not in models")
    elif defaults["voice"] and defaults["voice"] not in raw_models:
        errors.append(f"models.json defaults.voice '{defaults['voice']}' is not in models")

    models_by_id: dict[str, dict] = {}
    constraints_by_id: dict[str, dict] = {}

    for model_key, entry in raw_models.items():
        if not isinstance(entry, dict):
            errors.append(f"models.json entry '{model_key}' must be an object")
            continue
        raw = entry.get("raw")
        if not isinstance(raw, dict):
            errors.append(f"models.json entry '{model_key}' missing 'raw' model object")
            continue
        entry_model = entry.get("model")
        raw_id = raw.get("id")
        if (
            not isinstance(entry_model, str)
            or not entry_model.strip()
            or not isinstance(raw_id, str)
            or not raw_id.strip()
            or entry_model != raw_id
        ):
            errors.append(
                f"models.json entry '{model_key}' model {entry_model!r} does not match raw.id {raw_id!r}"
            )
            model_name = str(entry_model or raw_id or model_key).strip()
        else:
            model_name = entry_model

        entry_server_id = entry.get("server_id")
        raw_server_id = raw.get("server_id")
        server_id = entry_server_id.strip() if isinstance(entry_server_id, str) else ""
        if not server_id or server_id.lower() == "auto":
            errors.append(f"models.json entry '{model_key}' missing pinned server_id")
        if (
            not isinstance(raw_server_id, str)
            or not raw_server_id.strip()
            or entry_server_id != raw_server_id
        ):
            errors.append(
                f"models.json entry '{model_key}' server_id {entry_server_id!r} does not match raw.server_id {raw_server_id!r}"
            )
        constraints = normalize_model_constraints(raw)

        models_by_id[model_key] = {
            "model": model_name,
            "server_id": server_id,
            "version_hash": str(entry.get("version_hash") or ""),
            "raw": raw,
        }
        constraints_by_id[model_key] = constraints

        model_kind = str(raw.get("output") or raw.get("type") or "").strip().lower()
        is_video = model_kind == "video" or model_key == defaults["video"]
        is_image = model_kind == "image" or model_key == defaults["image"]

        if is_video:
            if not constraints["durations"] or not constraints["duration_param"]:
                errors.append(f"model '{model_key}' is missing a derivable duration constraint")
            if not constraints["aspect_ratios"]:
                errors.append(f"model '{model_key}' is missing a derivable aspect_ratio constraint")
        elif is_image:
            if not constraints["aspect_ratios"]:
                errors.append(f"model '{model_key}' is missing a derivable aspect_ratio constraint")

    return defaults, models_by_id, constraints_by_id


def validate_bible(bible: dict, errors: list[str]) -> None:
    style_tokens = str(bible.get("style_tokens", "")).strip()
    if not style_tokens:
        errors.append("bible.style_tokens is empty")
    if FORMAT_TRAP_RE.search(style_tokens):
        errors.append(f"bible.style_tokens contains banned format/cinematic token: {style_tokens!r}")

    locations = bible.get("locations") or {}
    if not locations:
        errors.append("bible.locations must define at least one location")
    for loc_id, loc in locations.items():
        geom = str(loc.get("geometry", "")).strip()
        if not geom:
            errors.append(f"location '{loc_id}' missing verbatim geometry paragraph")
        if FORMAT_TRAP_RE.search(geom) or FORMAT_TRAP_RE.search(str(loc.get("description", ""))):
            errors.append(f"location '{loc_id}' contains banned format/cinematic token")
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

    cast = bible.get("cast") or {}
    base_faces: dict[str, str] = {}
    for cast_key, member in cast.items():
        face = str(member.get("face_prompt", "")).strip()
        gender = str(member.get("gender_noun", "")).strip()
        wardrobe = str(member.get("wardrobe_token", "")).strip()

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


def compile_project(film_dir: Path, check_only: bool = False) -> dict:
    prod_path = film_dir / "production.json"
    bible_path = film_dir / "bible.json"
    shots_path = film_dir / "shots.json"
    models_path = film_dir / "models.json"
    script_path = film_dir / "script.md"

    if not prod_path.is_file():
        raise CompileFailure([f"missing required file: {prod_path.name}"])

    prod = json.loads(prod_path.read_text(encoding="utf-8"))
    schema_version = prod.get("schema_version") if isinstance(prod, dict) else None
    if type(schema_version) is not int or schema_version != 2:
        raise CompileFailure(
            [
                f"production.json unsupported schema_version={schema_version!r}; "
                "expected schema_version 2 (start a new film directory with new_film.py)"
            ]
        )

    for p in (bible_path, shots_path, models_path):
        if not p.is_file():
            raise CompileFailure([f"missing required file: {p.name}"])

    bible = json.loads(bible_path.read_text(encoding="utf-8"))
    shots_doc = json.loads(shots_path.read_text(encoding="utf-8"))
    models_doc = json.loads(models_path.read_text(encoding="utf-8"))
    script_text = script_path.read_text(encoding="utf-8") if script_path.is_file() else ""

    errors: list[str] = []
    aspect = str(prod.get("aspect", "16:9"))
    raw_audio_mode = prod.get("audio_mode", "native_dialogue")
    if not isinstance(raw_audio_mode, str) or raw_audio_mode not in VALID_AUDIO_MODES:
        errors.append(
            f"production.json invalid audio_mode {raw_audio_mode!r} (allowed: {sorted(VALID_AUDIO_MODES)})"
        )
        audio_mode = ""
    else:
        audio_mode = raw_audio_mode

    defaults, models_by_id, constraints_by_id = load_and_validate_models(models_doc, audio_mode, errors)

    shots_list = shots_doc.get("shots") or []
    if not shots_list:
        errors.append("shots.json must contain at least one shot")

    validate_bible(bible, errors=errors)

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

    image_default_id = defaults.get("image")
    voice_default_id = defaults.get("voice")

    seen_ids: set[str] = set()
    prior_shot_ids: set[str] = set()
    compiled_prompts: list[tuple[str, str]] = []
    requests: list[dict] = []
    request_hashes: dict[str, str] = {}
    defaulted_params: list[dict] = []

    for shot in shots_list:
        sid = str(shot.get("id", ""))
        if not SHOT_ID_RE.fullmatch(sid):
            errors.append(f"shot id '{sid}' must match [a-z]{{2}}\\d{{2}}")
        if sid in seen_ids:
            errors.append(f"duplicate shot id '{sid}'")
        seen_ids.add(sid)

        mode = str(shot.get("mode", ""))
        if mode not in VALID_MODES:
            errors.append(f"shot '{sid}' invalid mode '{mode}' (allowed: {sorted(VALID_MODES)})")
            prior_shot_ids.add(sid)
            continue

        sc_id = str(shot.get("scene_id", ""))
        scene = scenes_by_id.get(sc_id)
        if not scene:
            errors.append(f"shot '{sid}' references unknown scene_id '{sc_id}'")
            prior_shot_ids.add(sid)
            continue

        setup_id = str(shot.get("setup", ""))
        setup = setups.get(setup_id)
        if not setup:
            errors.append(f"shot '{sid}' references unknown setup '{setup_id}'")
            prior_shot_ids.add(sid)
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
            prior_shot_ids.add(sid)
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

        primary_key = str(shot.get("primary_subject", "")).strip()
        secondary_keys = list(shot.get("secondary_cast") or [])
        cast_prose_parts: list[str] = []
        face_image_ref = ""

        if primary_key:
            member = cast_map.get(primary_key)
            if not member:
                errors.append(f"shot '{sid}' unknown primary_subject '{primary_key}'")
            else:
                cast_prose_parts.append(
                    f"{primary_key}, {member['gender_noun']} wearing {member['wardrobe_token']}"
                )
                if member.get("plate"):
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

        raw_dur = shot.get("duration", 8)
        dur = _parse_strict_int(raw_dur)
        if dur is None or dur <= 0:
            errors.append(f"shot '{sid}' invalid duration {raw_dur!r}")
            dur = 0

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

        dialogue_rows = shot.get("dialogue") or []
        speakers = {str(d.get("speaker", "")).strip() for d in dialogue_rows}
        if len(speakers) > 2:
            errors.append(f"shot '{sid}' has {len(speakers)} speakers; sync breaks above 2")
        spoken_words = 0
        formatted_lines: list[str] = []
        voice_notes: list[str] = []
        seen_voice_speakers: set[str] = set()
        for d in dialogue_rows:
            spk = str(d.get("speaker", "")).strip()
            dlv = str(d.get("delivery", "natural")).strip()
            wds = str(d.get("words", "")).strip()
            if spk not in cast_map:
                errors.append(f"shot '{sid}' dialogue speaker '{spk}' not in bible.cast")
            else:
                member = cast_map[spk]
                if audio_mode == "native_dialogue":
                    desc = str(member.get("voice_descriptor") or "").strip()
                    if not desc:
                        errors.append(
                            f"cast '{spk}' missing non-empty voice_descriptor required for native_dialogue"
                        )
                    elif spk not in seen_voice_speakers:
                        seen_voice_speakers.add(spk)
                        voice_notes.append(f"{spk} voice: {desc}")
                elif audio_mode == "voiceover_post":
                    vid = str(member.get("voice_id") or "").strip()
                    voice_opts = (
                        constraints_by_id[voice_default_id]["voice_options"]
                        if voice_default_id and voice_default_id in constraints_by_id
                        else []
                    )
                    if not vid:
                        errors.append(f"cast '{spk}' missing voice_id required for voiceover_post")
                    elif vid not in voice_opts:
                        errors.append(
                            f"cast '{spk}' voice_id '{vid}' not in voice model '{voice_default_id}' voice_options"
                        )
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
        if formatted_lines:
            if audio_mode == "native_dialogue" and voice_notes:
                slot_dialogue = f"Dialogue: {'; '.join(voice_notes)}. {' '.join(formatted_lines)}"
            else:
                slot_dialogue = f"Dialogue: {' '.join(formatted_lines)}"
        else:
            slot_dialogue = "Dialogue: No spoken dialogue."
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

        # Model validation against models.json constraints
        model_id = str(shot.get("model") or "").strip() or (defaults.get("video") or "")
        if not model_id or model_id not in models_by_id:
            errors.append(f"shot '{sid}' references unknown model '{model_id}'")
            prior_shot_ids.add(sid)
            continue

        vid_entry = models_by_id[model_id]
        vid_c = constraints_by_id[model_id]

        if not vid_c["durations"] or vid_c["duration_param"] is None:
            errors.append(
                f"shot '{sid}' model '{model_id}' is missing a derivable duration constraint"
            )
        elif dur not in vid_c["durations"]:
            errors.append(
                f"shot '{sid}' duration {dur}s not in allowed durations for model '{model_id}'"
            )
        if not vid_c["aspect_ratios"]:
            errors.append(
                f"shot '{sid}' model '{model_id}' is missing a derivable aspect_ratio constraint"
            )
        elif aspect not in vid_c["aspect_ratios"]:
            errors.append(
                f"shot '{sid}' aspect '{aspect}' not in allowed aspect_ratios {vid_c['aspect_ratios']} for model '{model_id}'"
            )

        chain_from = str(shot.get("chain_from") or "").strip()
        initial_frame = str(shot.get("initial_frame") or "").strip()

        vid_image_param: str | None = None
        vid_reference_files: list[dict] = []
        vid_start_frame: dict | None = None
        vid_depends_on: list[str] = []

        if mode == "r2v":
            resolved_refs = [_resolve_reference_file(film_dir, ref, f"shot '{sid}'", errors) for ref in image_refs]
            if len(resolved_refs) > vid_c["max_reference_images"]:
                errors.append(
                    f"shot '{sid}' attaches {len(resolved_refs)} references, exceeding model '{model_id}' "
                    f"max_reference_images ({vid_c['max_reference_images']})"
                )
            if resolved_refs and vid_c["image_param"] is None:
                errors.append(
                    f"shot '{sid}' mode 'r2v' attaches references but model '{model_id}' has no image_param"
                )
            vid_image_param = vid_c["image_param"] if resolved_refs else None
            vid_reference_files = resolved_refs
        elif mode == "composited_i2v":
            resolved_refs = [_resolve_reference_file(film_dir, ref, f"shot '{sid}'", errors) for ref in image_refs]
            if not vid_c["first_frame"]:
                errors.append(
                    f"shot '{sid}' mode 'composited_i2v' requires first_frame support on model '{model_id}'"
                )
            if vid_c["image_param"] is None or vid_c["max_reference_images"] < 1:
                errors.append(
                    f"shot '{sid}' mode 'composited_i2v' requires an image_param on model '{model_id}'"
                )
            start_req_id = f"{sid}_start"
            if image_default_id and image_default_id in constraints_by_id:
                img_entry = models_by_id[image_default_id]
                img_c = constraints_by_id[image_default_id]
                if img_c["aspect_ratios"] and aspect not in img_c["aspect_ratios"]:
                    errors.append(
                        f"shot '{sid}' start frame aspect '{aspect}' not in allowed aspect_ratios "
                        f"for image model '{image_default_id}'"
                    )
                if len(resolved_refs) > img_c["max_reference_images"]:
                    errors.append(
                        f"shot '{sid}' composited_i2v attaches {len(resolved_refs)} references, exceeding "
                        f"image model '{image_default_id}' max_reference_images ({img_c['max_reference_images']})"
                    )
                if resolved_refs and img_c["image_param"] is None:
                    errors.append(
                        f"shot '{sid}' composited_i2v attaches references but image model '{image_default_id}' has no image_param"
                    )
                img_params: dict = {"prompt": prompt, "aspect_ratio": aspect}
                _fill_and_validate_params(
                    params=img_params,
                    raw=img_entry["raw"],
                    constraints=img_c,
                    model_id=image_default_id,
                    req_id=start_req_id,
                    req_label=f"shot '{sid}' start frame",
                    provides_image=bool(resolved_refs),
                    defaulted_params=defaulted_params,
                    errors=errors,
                )
                requests.append(
                    _make_request(
                        req_id=start_req_id,
                        kind="image",
                        model=img_entry["model"],
                        server_id=img_entry["server_id"],
                        params=img_params,
                        image_param=img_c["image_param"] if resolved_refs else None,
                        reference_files=resolved_refs,
                        start_frame=None,
                        depends_on=[],
                        request_hashes=request_hashes,
                    )
                )
            vid_image_param = vid_c["image_param"]
            vid_start_frame = {"path": f"plates/{sid}_start.png", "source": f"request:{start_req_id}"}
            vid_depends_on = [start_req_id]
        elif mode == "i2v":
            if not initial_frame:
                errors.append(f"shot '{sid}' mode 'i2v' requires initial_frame")
                init_ref = {"path": "", "sha256": None}
            else:
                init_ref = _resolve_reference_file(film_dir, initial_frame, f"shot '{sid}' initial_frame", errors)
            if not vid_c["first_frame"]:
                errors.append(f"shot '{sid}' mode 'i2v' requires first_frame support on model '{model_id}'")
            if vid_c["image_param"] is None or vid_c["max_reference_images"] < 1:
                errors.append(f"shot '{sid}' mode 'i2v' requires an image_param on model '{model_id}'")
            vid_image_param = vid_c["image_param"]
            # Third start_frame source ("file") records local file bytes via sha256 for hashing and rebill.
            vid_start_frame = {"path": init_ref["path"], "source": "file", "sha256": init_ref["sha256"]}
        elif mode == "chain":
            if not chain_from:
                errors.append(f"shot '{sid}' mode 'chain' requires chain_from shot id")
            elif chain_from not in prior_shot_ids:
                errors.append(f"shot '{sid}' chain_from '{chain_from}' must name an earlier shot in shots.json")
            if not vid_c["first_frame"]:
                errors.append(f"shot '{sid}' mode 'chain' requires first_frame support on model '{model_id}'")
            if vid_c["image_param"] is None or vid_c["max_reference_images"] < 1:
                errors.append(f"shot '{sid}' mode 'chain' requires an image_param on model '{model_id}'")
            vid_image_param = vid_c["image_param"]
            vid_start_frame = {
                "path": f"plates/{sid}_start.png",
                "source": f"clip_last_frame:clips/{chain_from}.mp4",
            }
            if chain_from:
                vid_depends_on = [chain_from]

        # Build & validate video params
        vid_params: dict = {"prompt": prompt, "aspect_ratio": aspect}
        if vid_c["duration_param"] is not None:
            vid_params[vid_c["duration_param"]] = format_duration_value(vid_entry["raw"], vid_c["duration_param"], dur)

        if "image_mode" in vid_c["param_names"]:
            if mode == "r2v":
                if vid_c["image_mode_options"] and "reference" not in vid_c["image_mode_options"]:
                    errors.append(f"shot '{sid}' mode 'r2v' requires image_mode 'reference' on model '{model_id}'")
                vid_params["image_mode"] = "reference"
            elif mode in ("i2v", "composited_i2v", "chain"):
                if vid_c["image_mode_options"] and "first_frame" not in vid_c["image_mode_options"]:
                    errors.append(f"shot '{sid}' mode '{mode}' requires image_mode 'first_frame' on model '{model_id}'")
                vid_params["image_mode"] = "first_frame"

        if "audio" in vid_c["param_names"]:
            vid_params["audio"] = audio_mode == "native_dialogue"

        explicit_res = shot.get("resolution") if shot.get("resolution") is not None else prod.get("resolution")
        if explicit_res is not None:
            res_spec = _param_specs_by_name(vid_entry["raw"]).get("resolution")
            if res_spec is not None and (res_spec.get("type") == "enum" or "options" in res_spec):
                res_opts = _enum_option_values(res_spec)
                if res_opts and explicit_res not in res_opts:
                    errors.append(
                        f"shot '{sid}' resolution {explicit_res!r} not in allowed options for model '{model_id}'"
                    )
            vid_params["resolution"] = explicit_res

        provides_video_image = bool(vid_reference_files) or vid_start_frame is not None
        _fill_and_validate_params(
            params=vid_params,
            raw=vid_entry["raw"],
            constraints=vid_c,
            model_id=model_id,
            req_id=sid,
            req_label=f"shot '{sid}'",
            provides_image=provides_video_image,
            defaulted_params=defaulted_params,
            errors=errors,
        )

        if vid_c["duration_param"] is not None:
            validate_combinations(
                vid_c["combinations"],
                vid_c["duration_param"],
                dur,
                vid_params.get("resolution"),
                model_id,
                sid,
                errors,
            )

        requests.append(
            _make_request(
                req_id=sid,
                kind="video",
                model=vid_entry["model"],
                server_id=vid_entry["server_id"],
                params=vid_params,
                image_param=vid_image_param,
                reference_files=vid_reference_files,
                start_frame=vid_start_frame,
                depends_on=vid_depends_on,
                request_hashes=request_hashes,
            )
        )

        if audio_mode == "voiceover_post" and dialogue_rows and voice_default_id in models_by_id:
            v_entry = models_by_id[voice_default_id]
            v_c = constraints_by_id[voice_default_id]
            v_param_names = set(v_c["param_names"])
            for idx, d in enumerate(dialogue_rows, start=1):
                vo_id = f"{sid}-vo{idx:02d}"
                spk = str(d.get("speaker", "")).strip()
                wds = str(d.get("words", "")).strip()
                vid = str((cast_map.get(spk) or {}).get("voice_id") or "").strip()
                vo_params: dict = {}
                if "text" in v_param_names:
                    vo_params["text"] = wds
                if "voice" in v_param_names:
                    vo_params["voice"] = vid
                _fill_and_validate_params(
                    params=vo_params,
                    raw=v_entry["raw"],
                    constraints=v_c,
                    model_id=voice_default_id,
                    req_id=vo_id,
                    req_label=f"voice request '{vo_id}'",
                    provides_image=False,
                    defaulted_params=defaulted_params,
                    errors=errors,
                )
                requests.append(
                    _make_request(
                        req_id=vo_id,
                        kind="voice",
                        model=v_entry["model"],
                        server_id=v_entry["server_id"],
                        params=vo_params,
                        image_param=None,
                        reference_files=[],
                        start_frame=None,
                        depends_on=[],
                        request_hashes=request_hashes,
                    )
                )

        compiled_prompts.append((sid, prompt))
        prior_shot_ids.add(sid)

    if errors:
        raise CompileFailure(errors)

    prev_hashes = prod.get("compiled_hashes") or {}
    rebill_ids = [req["id"] for req in requests if prev_hashes.get(req["id"]) != req["hash"]]

    if not check_only:
        prompts_dir = film_dir / "build" / "prompts"
        prompts_dir.mkdir(parents=True, exist_ok=True)
        for sid, prompt in compiled_prompts:
            (prompts_dir / f"{sid}.txt").write_text(prompt + "\n", encoding="utf-8")

        constraints_path = film_dir / "build" / "model_constraints.json"
        constraints_path.write_text(json.dumps(constraints_by_id, indent=2) + "\n", encoding="utf-8")

        requests_path = film_dir / "build" / "requests.json"
        requests_payload = {"requests": requests, "rebill_ids": rebill_ids}
        requests_path.write_text(json.dumps(requests_payload, indent=2) + "\n", encoding="utf-8")

        prod["compiled_hashes"] = {req["id"]: req["hash"] for req in requests}
        prod_path.write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")

    return {
        "film_dir": str(film_dir),
        "shot_count": len(compiled_prompts),
        "request_count": len(requests),
        "rebill_count": len(rebill_ids),
        "rebill_ids": rebill_ids,
        "defaulted_params": defaulted_params,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Validate and compile film-studio prompts and requests.")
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
            f"compiled {result['shot_count']} shots "
            f"({result['request_count']} requests, rebill={result['rebill_count']}: {result['rebill_ids']})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
