#!/usr/bin/env python3
"""Compile bible.json, shots.json, models.json, and script.md into validated 8-slot prompts and requests."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import stat
import sys
import unicodedata
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

SHOT_ID_RE = re.compile(r"^[a-z]{2}\d{2}$")
FORMAT_TRAP_RE = re.compile(
    r"\b(35mm|16mm|8mm|65mm|70mm|imax|kodak|ektachrome|super\s*8|sprocket|film\s+grain|film\s+stock|cinematic|letterbox(?:ed)?)\b",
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
LIGHT_NOUNS = frozenset(
    noun + plural
    for noun in ("light", "sunlight", "daylight", "moonlight", "lamplight", "shadow", "beam", "glow", "shaft")
    for plural in ("", "s")
)
LIGHT_CLAUSE_SPLIT_RE = re.compile(
    r"[.,;:!?]|(?<![\w'\u2019-])(?:and|but|or|while|as|when|then|before|after|until|so)(?![\w'\u2019-])",
    re.IGNORECASE,
)
LIGHT_TOKEN_RE = re.compile(r"[\w'\u2019-]+")
LIGHT_PREPOSITIONS = frozenset(
    "of from through on in into at behind beside over under near by along across toward towards to with within out".split()
)
LIGHT_MODIFIERS = frozenset(
    "the a an this that these those its his her their my our your some every "
    "pale warm cool cold soft harsh bright dim faint low golden amber blue grey gray white silver "
    "morning evening afternoon dawn dusk flickering steady".split()
)
LIGHT_AUXILIARIES = frozenset("is are was were keeps keep starts start begins begin continues continue seems seem".split())
ADULT_DESCRIPTOR_RE = re.compile(r"\b(man|woman|male|female|gentleman|lady|adult)\b", re.IGNORECASE)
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
VALID_ANGLES = ("eye_level", "low_angle", "high_angle", "top_down")
VALID_EYELINES = ("screen_left", "screen_right")
EYELINE_SCALES = {"MCU", "CU", "ECU", "OTS"}
VALID_MODES = {"t2v", "r2v", "i2v", "composited_i2v", "chain"}
SHOT_STRING_FIELDS = ("id", "scene_id", "setup", "mode", "lighting_state")
SHOT_STRING_OR_NULL_FIELDS = ("primary_subject", "initial_frame", "chain_from", "model")
SHOT_TEXT_FIELDS = ("camera_move", "move_motivation")
SHOT_STRING_LIST_FIELDS = ("secondary_cast", "props")
VALID_AUDIO_MODES = {"native_dialogue", "voiceover_post", "silent_strip"}
IMAGE_PARAM_PREFERENCE = ("reference_image_urls", "image_urls", "image_url")
MAX_NUMERIC_DURATION_RANGE = 1000
MAX_PROMPT_CHARS = 1400
MAX_WPS = 2.5
MAX_SPEECH_UNITS_PER_ROW = 1000


class CompileFailure(Exception):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def _is_light_modifier(token: str) -> bool:
    low = token.lower()
    return low in LIGHT_MODIFIERS or low.endswith(("'s", "\u2019s"))


def _is_object_of_preposition(tokens: list, index: int) -> bool:
    """True when the light token follows a preposition, with only modifiers between."""
    j = index - 1
    while j >= 0 and _is_light_modifier(tokens[j].group(0)):
        j -= 1
    return j >= 0 and tokens[j].group(0).lower() in LIGHT_PREPOSITIONS


def _light_travel_end(clause: str, tokens: list, start: int) -> int | None:
    """Return the end offset of a travel verb that follows tokens[start - 1], or None."""
    phrase_ends = [start]
    if start < len(tokens) and tokens[start].group(0).lower() in LIGHT_PREPOSITIONS:
        for count in (1, 2):
            names = tokens[start + 1 : start + 1 + count]
            if len(names) == count and all(t.group(0)[0].islower() for t in names):
                phrase_ends.append(start + 1 + count)
    for pos in phrase_ends:
        end = pos
        while end < len(tokens) and end - pos < 2:
            low = tokens[end].group(0).lower()
            if low not in LIGHT_AUXILIARIES and not low.endswith("ly"):
                break
            end += 1
        if end < len(tokens):
            travel = LIGHT_TRAVEL_RE.match(clause, tokens[end].start())
            if travel:
                return travel.end()
    return None


def _light_journey_match(text: str) -> str | None:
    """Return the light noun and travel verb text when a light noun is the subject of a travel verb."""
    for clause in LIGHT_CLAUSE_SPLIT_RE.split(text):
        tokens = list(LIGHT_TOKEN_RE.finditer(clause))
        for i, token in enumerate(tokens):
            if token.group(0).lower() not in LIGHT_NOUNS or _is_object_of_preposition(tokens, i):
                continue
            end = _light_travel_end(clause, tokens, i + 1)
            if end is not None:
                return clause[token.start() : end]
    return None


SYLLABLE_SCRIPT_PREFIXES = (
    "CJK UNIFIED IDEOGRAPH",
    "CJK COMPATIBILITY IDEOGRAPH",
    "HIRAGANA",
    "KATAKANA",
    "HALFWIDTH KATAKANA",
)
SPACELESS_SCRIPT_PREFIXES = ("THAI", "LAO", "KHMER", "MYANMAR")
SPACELESS_SCRIPT_MESSAGE = "Thai, Lao, Khmer, and Myanmar text has no word spaces"


def _is_syllable_char(ch: str) -> bool:
    """Return True for a CJK ideograph, Hiragana, or Katakana letter. Each one is one speech unit."""
    return unicodedata.category(ch)[0] == "L" and unicodedata.name(ch, "").startswith(SYLLABLE_SCRIPT_PREFIXES)


def _is_word_char(ch: str) -> bool:
    return unicodedata.category(ch)[0] in "LMN" and not _is_syllable_char(ch)


def count_speech_units(text: str) -> int:
    """Count speech units: one per CJK ideograph, Hiragana, or Katakana letter, one per other word token."""
    chars = unicodedata.normalize("NFC", text)
    units = 0
    in_token = False
    for index, ch in enumerate(chars):
        if _is_syllable_char(ch):
            units += 1
            in_token = False
        elif _is_word_char(ch):
            units += 0 if in_token else 1
            in_token = True
        elif ch in "'\u2019" and in_token and index + 1 < len(chars) and _is_word_char(chars[index + 1]):
            continue
        else:
            in_token = False
    return units


def needs_speech_units(text: str) -> bool:
    """Return True when text has a Thai, Lao, Khmer, or Myanmar character."""
    return any(unicodedata.name(ch, "").startswith(SPACELESS_SCRIPT_PREFIXES) for ch in text)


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


def _resolve_missing_reference(
    target: Path,
    film_root: Path,
    rel_path: str,
    label: str,
    errors: list[str],
) -> Path | None:
    """Resolve a path that os.stat reported as missing, or return None after recording an error.

    A final component that exists as a link is a broken symlink. Otherwise the nearest existing
    ancestor must be a directory. An ancestor outside the film root returns its own path, so the
    caller reports the escape. Any other OSError, ValueError, or RuntimeError propagates."""
    if os.path.lexists(target):
        errors.append(f"{label} reference '{rel_path}' is a broken symlink")
        return None
    ancestor = target.parent
    while ancestor != ancestor.parent and not os.path.lexists(ancestor):
        ancestor = ancestor.parent
    if not stat.S_ISDIR(os.stat(ancestor).st_mode):
        raise NotADirectoryError(f"'{ancestor}' is not a directory")
    resolved_ancestor = ancestor.resolve(strict=True)
    if not resolved_ancestor.is_relative_to(film_root):
        return resolved_ancestor
    return target.resolve()


def _safe_reference_path(
    film_dir: Path,
    rel_path: str,
    label: str,
    errors: list[str],
) -> Path | None:
    """Return the resolved path inside the film directory, or None after recording an error."""
    if URL_SCHEME_RE.match(rel_path):
        errors.append(f"{label} reference '{rel_path}' must be a local path, not a URL")
        return None
    try:
        ref_p = Path(rel_path)
        if ref_p.is_absolute():
            errors.append(f"{label} reference '{rel_path}' must be relative to the film directory")
            return None
        film_root = film_dir.resolve()
        target = film_root / ref_p
        try:
            os.stat(target)
        except FileNotFoundError:
            candidate = _resolve_missing_reference(target, film_root, rel_path, label, errors)
            if candidate is None:
                return None
        else:
            candidate = target.resolve(strict=True)
        if not candidate.is_relative_to(film_root):
            errors.append(f"{label} reference '{rel_path}' escapes the film directory")
            return None
    except (ValueError, OSError, RuntimeError) as exc:
        errors.append(f"{label} reference '{rel_path}' is not a valid path: {exc}")
        return None
    return candidate


def _check_start_frame_destination(film_dir: Path, sid: str, errors: list[str]) -> str:
    """Record an error when the generated start frame destination is unsafe. Return its path."""
    path = f"plates/{sid}_start.png"
    _safe_reference_path(film_dir, path, f"shot '{sid}' start frame destination", errors)
    return path


def _resolve_reference_file(
    film_dir: Path,
    rel_path: str,
    label: str,
    errors: list[str],
) -> dict:
    missing = {"path": rel_path, "sha256": None}
    candidate = _safe_reference_path(film_dir, rel_path, label, errors)
    if candidate is None:
        return missing
    try:
        if candidate.is_file():
            return {"path": rel_path, "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()}
    except OSError as exc:
        errors.append(f"{label} reference '{rel_path}' is not a valid path: {exc}")
        return missing
    errors.append(f"{label} reference '{rel_path}' does not exist")
    return missing


def _resolve_shot_reference(
    film_dir: Path,
    rel_path: str,
    label: str,
    errors: list[str],
    generated: dict[str, tuple[int, str, str]],
    shot_index: int,
) -> tuple[dict, str | None]:
    """Resolve one shot reference. Return the reference and the request ID that generates it, if any.

    Every path passes the path safety checks first. A generated start frame is then valid
    only when its producer shot is earlier than the consumer shot."""
    producer = generated.get(rel_path)
    if producer is None:
        return _resolve_reference_file(film_dir, rel_path, label, errors), None
    reference = {"path": rel_path, "sha256": None}
    if _safe_reference_path(film_dir, rel_path, label, errors) is None:
        return reference, None
    producer_index, producer_shot, producer_request = producer
    if producer_index >= shot_index:
        errors.append(
            f"{label} reference '{rel_path}' is generated by shot '{producer_shot}', which is not an earlier shot"
        )
        return reference, None
    return reference, producer_request


def _resolve_shot_references(
    film_dir: Path,
    refs: list[tuple[str, str]],
    errors: list[str],
    generated: dict[str, tuple[int, str, str]],
    shot_index: int,
) -> tuple[list[dict], list[str]]:
    """Resolve (path, label) pairs. Return the references and the unique producer request IDs."""
    resolved: list[dict] = []
    producers: list[str] = []
    for rel_path, label in refs:
        reference, producer = _resolve_shot_reference(film_dir, rel_path, label, errors, generated, shot_index)
        resolved.append(reference)
        if producer is not None and producer not in producers:
            producers.append(producer)
    return resolved, producers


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
#   - "request:<id>"                   (generated start frame: '<id>_start' for composited_i2v, the video '<id>' for chain)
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


def _reject_json_constant(name: str) -> None:
    raise ValueError(f"invalid JSON constant {name}")


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


SURROGATE_RE = re.compile("[\ud800-\udfff]")
JSON_FIELD_NAME_RE = re.compile(r"[a-z_][a-z0-9_]*")


def _json_child_path(parent: str, key: object) -> str:
    if isinstance(key, int):
        return f"{parent}[{key}]"
    if JSON_FIELD_NAME_RE.fullmatch(key):
        return f"{parent}.{key}" if parent else key
    return f"{parent}[{key!r}]"


def _find_surrogate_path(data: object, root: str = "") -> str | None:
    """Return the JSON path of the first string or object key with an unpaired surrogate, else None.

    The walk follows document order: each object key comes before its value.
    The root path names the top-level value."""
    stack: list[tuple[str, object]] = [(root, data)]
    while stack:
        path, value = stack.pop()
        if isinstance(value, str):
            if SURROGATE_RE.search(value):
                return path
        elif isinstance(value, list):
            stack.extend((_json_child_path(path, i), item) for i, item in reversed(list(enumerate(value))))
        elif isinstance(value, dict):
            for key, item in reversed(list(value.items())):
                child = _json_child_path(path, key)
                stack.append((child, item))
                stack.append((child, key))
    return None


def _load_json_object(path: Path) -> dict:
    if not path.is_file():
        raise CompileFailure([f"missing required file: {path.name}"])
    try:
        raw_text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise CompileFailure([f"{path.name} is not valid UTF-8: {exc}"]) from exc
    try:
        data = json.loads(raw_text, parse_constant=_reject_json_constant, object_pairs_hook=_reject_duplicate_keys)
    except json.JSONDecodeError as exc:
        raise CompileFailure(
            [f"{path.name} is not valid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})"]
        ) from exc
    except RecursionError as exc:
        raise CompileFailure([f"{path.name} is not valid JSON: nesting is too deep"]) from exc
    except ValueError as exc:
        raise CompileFailure([f"{path.name} is not valid JSON: {exc}"]) from exc
    surrogate_path = _find_surrogate_path(data, "" if isinstance(data, dict) else "$")
    if surrogate_path is not None:
        raise CompileFailure([f"{path.name} is not valid JSON: unpaired Unicode surrogate at {surrogate_path}"])
    if not isinstance(data, dict):
        raise CompileFailure([f"{path.name} must contain a JSON object"])
    return data


def _read_script_text(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CompileFailure([f"{path.name} is not valid UTF-8: {exc}"]) from exc


def _parse_audio_mode(prod: dict, errors: list[str]) -> str:
    if "audio_mode" not in prod:
        errors.append(f"production.json missing audio_mode (allowed: {sorted(VALID_AUDIO_MODES)})")
        return ""
    raw_audio_mode = prod["audio_mode"]
    if not isinstance(raw_audio_mode, str) or raw_audio_mode not in VALID_AUDIO_MODES:
        errors.append(
            f"production.json invalid audio_mode {raw_audio_mode!r} (allowed: {sorted(VALID_AUDIO_MODES)})"
        )
        return ""
    return raw_audio_mode


def _base_key(key: str, cast: dict) -> str:
    member = cast.get(key)
    if isinstance(member, dict):
        base = member.get("base_character")
        return key if base is None else base
    return key


def matches_axis_owner(subject: str, axis_owner: str, cast: dict) -> bool:
    """Return True when subject and axis_owner resolve to the same base character key."""
    return _base_key(subject, cast) == _base_key(axis_owner, cast)


SCRIPT_LINE_TAIL_RE = re.compile(r"\s*(?:\[[^\]]*\]\s*)?:\s*(\S.*)")


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _script_names(cast: dict) -> list[str]:
    """Return the NFC cast keys and base_character values, longest first."""
    names = set()
    for key, member in cast.items():
        names.add(_nfc(key))
        if isinstance(member, dict) and isinstance(member.get("base_character"), str):
            names.add(_nfc(member["base_character"]))
    names = {name for name in names if name and name == name.strip()}
    return sorted(names, key=len, reverse=True)


def _parse_script_line(line: str, names: list[str]) -> tuple[str, str] | None:
    """Return (name, text) when the stripped NFC line starts with a known name and has the dialogue form."""
    for name in names:
        if line.startswith(name):
            tail = SCRIPT_LINE_TAIL_RE.match(line, len(name))
            if tail:
                return name, tail.group(1).strip()
    return None


def _parse_script_dialogue(script_text: str, cast: dict) -> list[tuple[int, str, str]]:
    """Return (1-based line number, name, text) for each dialogue line of script.md."""
    names = _script_names(cast)
    parsed: list[tuple[int, str, str]] = []
    for number, raw_line in enumerate(script_text.split("\n"), start=1):
        found = _parse_script_line(_nfc(raw_line).strip(), names)
        if found:
            parsed.append((number, *found))
    return parsed


class _ScriptConsumer:
    """Consume the dialogue lines of script.md in order, one dialogue row at a time."""

    def __init__(self, lines: list[tuple[int, str, str]], cast: dict) -> None:
        self.lines = lines
        self.cast = cast
        self.index = 0
        self.offset = 0

    def _remaining(self) -> str:
        return self.lines[self.index][2][self.offset :].lstrip()

    def _speaker_matches(self, speaker: str, name: str) -> bool:
        speaker_nfc = _nfc(speaker)
        if speaker_nfc == name:
            return True
        speaker_base = _nfc(_base_key(speaker, self.cast))
        if speaker_base == name:
            return True
        raw_names = [key for key in self.cast if _nfc(key) == name]
        return any(_nfc(_base_key(key, self.cast)) == speaker_base for key in raw_names)

    def _advance(self, consumed_chars: int) -> None:
        text = self.lines[self.index][2]
        position = self.offset
        while consumed_chars > 0:
            if not text[position].isspace():
                consumed_chars -= 1
            position += 1
        while position < len(text) and text[position].isspace():
            position += 1
        if position >= len(text):
            self.index += 1
            self.offset = 0
        else:
            self.offset = position

    def consume(self, speaker: str, words: str) -> str | None:
        """Consume one row. Return an error suffix, or None when the row matches."""
        if self.index >= len(self.lines):
            return "has no script.md dialogue line left to consume"
        name = self.lines[self.index][1]
        row = "".join(_nfc(words).split())
        remaining = "".join(self._remaining().split())
        if not self._speaker_matches(speaker, name) or not remaining.startswith(row):
            return f'does not match script.md; expected {name}: "{self._remaining()}"'
        self._advance(len(row))
        return None

    def unconsumed(self) -> list[str]:
        out = []
        for position in range(self.index, len(self.lines)):
            number, name, text = self.lines[position]
            rest = self._remaining() if position == self.index else text
            out.append(f'script.md line {number} is not consumed by any shot: {name}: "{rest}"')
        return out


def _check_dialogue_consumption(
    shots_list: list, cast: dict, script_text: str, audio_mode: str, errors: list[str]
) -> None:
    """Check that dialogue rows consume the dialogue lines of script.md in order (D10)."""
    if audio_mode == "silent_strip":
        return
    consumer = _ScriptConsumer(_parse_script_dialogue(script_text, cast), cast)
    for shot in shots_list:
        sid = str(shot.get("id", ""))
        rows = shot.get("dialogue") or []
        if rows and not script_text.strip():
            errors.append(f"script.md is missing or empty, but shot '{sid}' has dialogue")
            return
        for row_num, row in enumerate(rows, start=1):
            words = str(row.get("words", "")).strip()
            if not words:
                continue
            problem = consumer.consume(str(row.get("speaker", "")).strip(), words)
            if problem:
                errors.append(f"shot '{sid}' dialogue row {row_num} {problem}")
                return
    errors.extend(consumer.unconsumed())


def _check_optional_str(
    obj: dict, field: str, entity: str, errors: list[str]
) -> tuple[str | None, bool]:
    if field not in obj or obj[field] is None:
        return "", False
    val = obj[field]
    if not isinstance(val, str):
        errors.append(f"{entity} field {field} must be a string")
        return None, True
    return val, False


def _check_required_str(
    obj: dict, field: str, entity: str, empty_message: str, errors: list[str]
) -> tuple[str | None, bool]:
    if field not in obj:
        errors.append(empty_message)
        return None, False
    val = obj[field]
    if not isinstance(val, str):
        errors.append(f"{entity} field {field} must be a string")
        return None, True
    stripped = val.strip()
    if not stripped:
        errors.append(empty_message)
        return None, False
    return stripped, False


def _check_prose_traps(entity: str, field: str, text: str | None, errors: list[str]) -> None:
    if not text:
        return
    fmt_match = FORMAT_TRAP_RE.search(text)
    if fmt_match:
        errors.append(f"{entity} field {field} contains banned format token {fmt_match.group(0)!r}")
    age_match = AGE_TRAP_RE.search(text)
    if age_match:
        errors.append(f"{entity} field {field} contains banned age phrasing {age_match.group(0)!r}")


def _check_setup_choice(
    setup: dict, field: str, entity: str, allowed: tuple[str, ...] | list[str], required: bool, errors: list[str]
) -> bool:
    """Check a setup enum field. Return True on a JSON type error."""
    if required:
        val, type_err = _check_required_str(
            setup, field, entity, f"{entity} field {field} is required (allowed: {sorted(allowed)})", errors
        )
        if val is None:
            return type_err
    else:
        if setup.get(field) is None:
            return False
        if not isinstance(setup[field], str):
            errors.append(f"{entity} field {field} must be a string")
            return True
    if setup[field] not in allowed:
        errors.append(f"{entity} field {field} must be one of {sorted(allowed)}, got {setup[field]!r}")
    return False


def _validate_setup(setup_id: str, setup: dict, errors: list[str]) -> bool:
    """Validate one setup object. Return True when a field has the wrong JSON type."""
    entity = f"setup '{setup_id}'"
    type_errors: list[bool] = []
    for field in ("location", "axis_owner"):
        _, err = _check_required_str(
            setup, field, entity, f"{entity} field {field} must be a non-empty string", errors
        )
        type_errors.append(err)
    _, plate_err = _check_optional_str(setup, "plate_key", entity, errors)
    optics, optics_err = _check_optional_str(setup, "optics", entity, errors)
    type_errors.extend((plate_err, optics_err))
    if optics and FORMAT_TRAP_RE.search(optics):
        errors.append(f"{entity} optics contains banned format/cinematic token: {optics!r}")
    type_errors.append(_check_setup_choice(setup, "scale", entity, sorted(VALID_SCALES), True, errors))
    type_errors.append(_check_setup_choice(setup, "angle", entity, VALID_ANGLES, True, errors))
    type_errors.append(_check_setup_choice(setup, "eyeline", entity, VALID_EYELINES, False, errors))
    framing, framing_err = _check_required_str(
        setup, "framing", entity, f"{entity} field framing must be a non-empty string", errors
    )
    type_errors.append(framing_err)
    _check_prose_traps(entity, "framing", framing, errors)
    vanish_match = VANISH_TRAP_RE.search(framing or "")
    if vanish_match:
        errors.append(f"{entity} field framing contains banned disappearance verb {vanish_match.group(0)!r}")
    return any(type_errors)


def _shot_text(shot: dict, sid: str, field: str, errors: list[str]) -> str:
    """Read a shot text field. A missing key or null is empty. Other non-strings are an error."""
    val = shot.get(field)
    if val is None:
        return ""
    if not isinstance(val, str):
        errors.append(f"shot '{sid}' field {field} must be a string")
        return ""
    return val.strip()


def _generated_start_frames(shots: list[dict]) -> dict[str, tuple[int, str, str]]:
    """Map each generated start-frame path to (shot index, shot id, producer request ID).

    A composited_i2v shot generates its frame in request '<id>_start'. A chain shot gets its frame
    extracted before its video request '<id>' runs."""
    producers = {"composited_i2v": "{}_start", "chain": "{}"}
    return {
        f"plates/{shot['id']}_start.png": (idx, shot["id"], producers[shot["mode"]].format(shot["id"]))
        for idx, shot in enumerate(shots)
        if shot.get("mode") in producers and isinstance(shot.get("id"), str)
    }


def _validate_scenes(scenes: object, errors: list[str]) -> None:
    for idx, scene in enumerate(scenes if isinstance(scenes, list) else []):
        if not isinstance(scene, dict):
            continue
        axis_owner = scene.get("axis_owner")
        if not (isinstance(axis_owner, str) and axis_owner.strip()):
            errors.append(f"scene '{scene.get('scene_id', idx)}' field axis_owner must be a non-empty string")


def _object_list_items(doc: dict, field: str, errors: list[str]) -> tuple[list, bool]:
    """Return the items of a shots.json list field and True when the field has the wrong JSON type."""
    raw = doc.get(field)
    if raw is None:
        return [], False
    if not isinstance(raw, list):
        errors.append(f"shots.json field {field} must be a list of objects")
        return [], True
    type_error = False
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(f"shots.json {field} item {idx} must be an object")
            type_error = True
    return raw, type_error


def _validate_scene_ids(scenes: list, errors: list[str]) -> bool:
    """Check scene_id of each scene. Return True when a scene_id has the wrong JSON type."""
    type_error = False
    seen: set[str] = set()
    for idx, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            continue
        sc_id = scene.get("scene_id")
        if sc_id is not None and not isinstance(sc_id, str):
            type_error = True
        if not (isinstance(sc_id, str) and sc_id.strip()):
            errors.append(f"scene at index {idx} field scene_id must be a non-empty string")
        elif sc_id in seen:
            errors.append(f"duplicate scene_id '{sc_id}' at scene index {idx}")
        else:
            seen.add(sc_id)
    return type_error


def _validate_scene_locations(scenes: list, errors: list[str]) -> bool:
    """Check location of each scene. Return True when a location has the wrong JSON type."""
    type_error = False
    for idx, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            continue
        location = scene.get("location")
        if isinstance(location, str) and location.strip():
            continue
        sc_id = scene.get("scene_id")
        entity = f"scene '{sc_id}'" if isinstance(sc_id, str) and sc_id.strip() else f"scene at index {idx}"
        errors.append(f"{entity} field location must be a non-empty string")
        if "location" in scene and not isinstance(location, str):
            type_error = True
    return type_error


def _validate_dialogue_types(entity: str, rows: object, errors: list[str]) -> bool:
    if not isinstance(rows, list):
        errors.append(f"{entity} field dialogue must be a list of objects")
        return True
    type_error = False
    for num, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append(f"{entity} dialogue row {num} must be an object")
            type_error = True
            continue
        for field in ("speaker", "words"):
            if not isinstance(row.get(field), str):
                errors.append(f"{entity} dialogue row {num} field {field} must be a string")
                type_error = True
        if "delivery" in row and not isinstance(row["delivery"], str):
            errors.append(f"{entity} dialogue row {num} field delivery must be a string")
            type_error = True
        units = row.get("speech_units")
        if units is not None and (type(units) is not int or not 1 <= units <= MAX_SPEECH_UNITS_PER_ROW):
            errors.append(f"{entity} dialogue row {num} field speech_units must be an integer from 1 to 1000")
            type_error = True
    return type_error


def _validate_shot_types(shot: dict, idx: int, errors: list[str]) -> bool:
    """Check the JSON type of each shot field. Return True when a field has the wrong type."""
    raw_id = shot.get("id")
    entity = f"shot '{raw_id}'" if isinstance(raw_id, str) and raw_id else f"shot at index {idx}"
    type_error = False
    for field in SHOT_STRING_FIELDS:
        if field in shot and not isinstance(shot[field], str):
            errors.append(f"{entity} field {field} must be a string")
            type_error = True
    for field in SHOT_TEXT_FIELDS:
        if shot.get(field) is not None and not isinstance(shot[field], str):
            errors.append(f"{entity} field {field} must be a string")
            type_error = True
    for field in SHOT_STRING_OR_NULL_FIELDS:
        if shot.get(field) is not None and not isinstance(shot[field], str):
            errors.append(f"{entity} field {field} must be a string or null")
            type_error = True
    for field in SHOT_STRING_LIST_FIELDS:
        if shot.get(field) is not None and not (
            isinstance(shot[field], list) and all(isinstance(item, str) for item in shot[field])
        ):
            errors.append(f"{entity} field {field} must be a list of strings")
            type_error = True
    if shot.get("dialogue") is not None and _validate_dialogue_types(entity, shot["dialogue"], errors):
        type_error = True
    return type_error


def _validate_shots_doc(shots_doc: dict, errors: list[str]) -> bool:
    """Validate the structure of shots.json. Return True when a field has the wrong JSON type."""
    scenes, scenes_err = _object_list_items(shots_doc, "scenes", errors)
    shots, shots_err = _object_list_items(shots_doc, "shots", errors)
    type_errors = [scenes_err, shots_err]
    if not scenes_err:
        type_errors.append(_validate_scene_ids(scenes, errors))
        type_errors.append(_validate_scene_locations(scenes, errors))
    if not shots_err:
        type_errors.extend(
            _validate_shot_types(shot, idx, errors) for idx, shot in enumerate(shots) if isinstance(shot, dict)
        )
    return any(type_errors)


def validate_bible(
    bible: object,
    errors: list[str],
    *,
    audio_mode: str = "",
    voice_options: list[str] | None = None,
    voice_model_id: str | None = None,
) -> bool:
    if not isinstance(bible, dict):
        errors.append("bible.json must contain a JSON object")
        return True

    has_type_error = False

    style_tokens, style_err = _check_required_str(
        bible, "style_tokens", "bible", "bible.style_tokens is empty", errors
    )
    has_type_error = has_type_error or style_err
    if style_tokens is not None and FORMAT_TRAP_RE.search(style_tokens):
        errors.append(f"bible.style_tokens contains banned format/cinematic token: {style_tokens!r}")

    if "avoid_tokens" in bible:
        raw_avoid = bible["avoid_tokens"]
        if not isinstance(raw_avoid, list):
            errors.append("bible field avoid_tokens must be a list of non-empty strings")
            has_type_error = True
        else:
            for idx, item in enumerate(raw_avoid):
                if not isinstance(item, str):
                    errors.append(f"bible field avoid_tokens item {idx} must be a string")
                    has_type_error = True
                elif not item.strip():
                    errors.append(f"bible field avoid_tokens item {idx} must be a non-empty string")

    if "locations" not in bible:
        errors.append("bible.locations must define at least one location")
        raw_locations: dict = {}
    elif not isinstance(bible["locations"], dict):
        errors.append("bible field locations must be an object")
        has_type_error = True
        raw_locations = {}
    elif not bible["locations"]:
        errors.append("bible.locations must define at least one location")
        raw_locations = {}
    else:
        raw_locations = bible["locations"]

    for loc_id, loc in raw_locations.items():
        loc_entity = f"location '{loc_id}'"
        if not isinstance(loc, dict):
            errors.append(f"bible.locations['{loc_id}'] must be an object")
            has_type_error = True
            continue
        geom, geom_err = _check_required_str(
            loc, "geometry", loc_entity, f"location '{loc_id}' missing verbatim geometry paragraph", errors
        )
        desc, desc_err = _check_optional_str(loc, "description", loc_entity, errors)
        _, anchor_err = _check_optional_str(loc, "anchor_plate", loc_entity, errors)
        has_type_error = has_type_error or geom_err or desc_err or anchor_err

        if (geom is not None and FORMAT_TRAP_RE.search(geom)) or (
            desc is not None and FORMAT_TRAP_RE.search(desc)
        ):
            errors.append(f"location '{loc_id}' contains banned format/cinematic token")

        if "lighting_states" in loc:
            raw_ls = loc["lighting_states"]
            if not isinstance(raw_ls, dict):
                errors.append(f"{loc_entity} field lighting_states must be an object")
                has_type_error = True
            else:
                for st_id, st_text in raw_ls.items():
                    if not isinstance(st_text, str):
                        errors.append(f"{loc_entity} field lighting_states['{st_id}'] must be a string")
                        has_type_error = True
                        continue
                    if LIGHT_TRAVEL_RE.search(st_text):
                        errors.append(
                            f"location '{loc_id}' lighting_state '{st_id}' uses intra-shot travel verb: {st_text!r}"
                        )
                    if FORMAT_TRAP_RE.search(st_text):
                        errors.append(f"location '{loc_id}' lighting_state '{st_id}' uses banned format token")

        if "plates" in loc:
            raw_plates = loc["plates"]
            if not isinstance(raw_plates, dict):
                errors.append(f"{loc_entity} field plates must be an object")
                has_type_error = True
            else:
                for pk, pv in raw_plates.items():
                    if not isinstance(pv, str):
                        errors.append(f"{loc_entity} field plates['{pk}'] must be a string")
                        has_type_error = True

    if "setups" in bible:
        raw_setups = bible["setups"]
        if not isinstance(raw_setups, dict):
            errors.append("bible field setups must be an object")
            has_type_error = True
        else:
            for setup_id, setup in raw_setups.items():
                if not isinstance(setup, dict):
                    errors.append(f"bible.setups['{setup_id}'] must be an object")
                    has_type_error = True
                elif _validate_setup(setup_id, setup, errors):
                    has_type_error = True

    if "props" in bible:
        raw_props = bible["props"]
        if not isinstance(raw_props, dict):
            errors.append("bible field props must be an object")
            has_type_error = True
            raw_props = {}
    else:
        raw_props = {}

    for prop_id, prop in raw_props.items():
        prop_entity = f"prop '{prop_id}'"
        if not isinstance(prop, dict):
            errors.append(f"bible.props['{prop_id}'] must be an object")
            has_type_error = True
            continue
        scale_anchor, sa_err = _check_required_str(
            prop, "scale_anchor", prop_entity, f"prop '{prop_id}' missing scale_anchor", errors
        )
        prop_desc, desc_err = _check_optional_str(prop, "description", prop_entity, errors)
        _, sheet_err = _check_optional_str(prop, "sheet", prop_entity, errors)
        glyph_master, gm_err = _check_optional_str(prop, "glyph_master", prop_entity, errors)
        has_type_error = has_type_error or sa_err or desc_err or sheet_err or gm_err

        _check_prose_traps(prop_entity, "description", prop_desc, errors)
        _check_prose_traps(prop_entity, "scale_anchor", scale_anchor, errors)

        has_text_val: bool | None = False
        if "has_text" in prop:
            raw_ht = prop["has_text"]
            if not isinstance(raw_ht, bool):
                errors.append(f"{prop_entity} field has_text must be a boolean")
                has_type_error = True
                has_text_val = None
            else:
                has_text_val = raw_ht

        if has_text_val is True and glyph_master is not None and not glyph_master.strip():
            errors.append(f"prop '{prop_id}' has_text=true without glyph_master")

    if "cast" in bible:
        raw_cast = bible["cast"]
        if not isinstance(raw_cast, dict):
            errors.append("bible field cast must be an object")
            has_type_error = True
            raw_cast = {}
    else:
        raw_cast = {}

    base_faces: dict[str, tuple[str, str]] = {}
    base_voice_ids: dict[str, tuple[str, str]] = {}
    base_voice_descs: dict[str, tuple[str, str]] = {}
    for cast_key, member in raw_cast.items():
        cast_entity = f"cast '{cast_key}'"
        if not isinstance(member, dict):
            errors.append(f"bible.cast['{cast_key}'] must be an object")
            has_type_error = True
            continue
        face, face_err = _check_required_str(
            member, "face_prompt", cast_entity, f"cast '{cast_key}' missing face_prompt", errors
        )
        gender, gender_err = _check_required_str(
            member, "gender_noun", cast_entity, f"cast '{cast_key}' missing gender_noun", errors
        )
        wardrobe, wardrobe_err = _check_required_str(
            member, "wardrobe_token", cast_entity, f"cast '{cast_key}' missing verbatim wardrobe_token", errors
        )
        body, body_err = _check_optional_str(member, "body_prompt", cast_entity, errors)
        voice_desc, vdesc_err = _check_optional_str(member, "voice_descriptor", cast_entity, errors)
        voice_id_val, vid_err = _check_optional_str(member, "voice_id", cast_entity, errors)
        _, plate_err = _check_optional_str(member, "plate", cast_entity, errors)
        base_raw, base_err = _check_optional_str(member, "base_character", cast_entity, errors)
        has_type_error = has_type_error or any(
            (face_err, gender_err, wardrobe_err, body_err, vdesc_err, vid_err, plate_err, base_err)
        )

        for field_name, field_val in (
            ("face_prompt", face),
            ("gender_noun", gender),
            ("body_prompt", body),
            ("wardrobe_token", wardrobe),
            ("voice_descriptor", voice_desc),
        ):
            _check_prose_traps(cast_entity, field_name, field_val, errors)

        if face is not None and not ADULT_DESCRIPTOR_RE.search(face):
            errors.append(
                f"{cast_entity} field face_prompt requires an adult descriptor "
                "(man, woman, male, female, gentleman, lady, or adult)"
            )
        if gender is not None and not ADULT_DESCRIPTOR_RE.search(gender):
            errors.append(
                f"{cast_entity} field gender_noun requires an adult descriptor "
                "(man, woman, male, female, gentleman, lady, or adult)"
            )

        if audio_mode == "voiceover_post" and voice_options and voice_id_val is not None:
            vid_norm = voice_id_val.strip()
            if vid_norm and vid_norm not in voice_options:
                model_label = f"voice model '{voice_model_id}'" if voice_model_id else "voice model"
                errors.append(
                    f"{cast_entity} field voice_id '{vid_norm}' not in {model_label} voice_options"
                )

        if base_raw is not None:
            explicit_base = member.get("base_character")
            base_name = cast_key if explicit_base is None else explicit_base
            if face is not None:
                if base_name in base_faces:
                    first_key, first_face = base_faces[base_name]
                    if first_face != face:
                        errors.append(
                            f"cast '{cast_key}' and '{first_key}' share base_character '{base_name}' "
                            "with non-identical field face_prompt"
                        )
                else:
                    base_faces[base_name] = (cast_key, face)
            if voice_id_val is not None:
                vid_norm = voice_id_val.strip()
                if base_name in base_voice_ids:
                    first_key, first_vid = base_voice_ids[base_name]
                    if first_vid != vid_norm:
                        errors.append(
                            f"cast '{cast_key}' and '{first_key}' share base_character '{base_name}' "
                            f"with different field voice_id ({vid_norm!r} != {first_vid!r})"
                        )
                else:
                    base_voice_ids[base_name] = (cast_key, vid_norm)
            if voice_desc is not None:
                vdesc_norm = voice_desc.strip()
                if base_name in base_voice_descs:
                    first_key, first_vdesc = base_voice_descs[base_name]
                    if first_vdesc != vdesc_norm:
                        errors.append(
                            f"cast '{cast_key}' and '{first_key}' share base_character '{base_name}' "
                            f"with different field voice_descriptor ({vdesc_norm!r} != {first_vdesc!r})"
                        )
                else:
                    base_voice_descs[base_name] = (cast_key, vdesc_norm)

    return has_type_error


def _chain_source_sha256(film_dir: Path, req: dict) -> tuple[bool, str | None]:
    start_frame = req.get("start_frame")
    if not isinstance(start_frame, dict):
        return False, None
    source = start_frame.get("source")
    if not isinstance(source, str) or not source.startswith("clip_last_frame:"):
        return False, None
    rel_clip = source[len("clip_last_frame:") :]
    film_root = film_dir.resolve()
    clip_path = (film_root / rel_clip).resolve()
    if not clip_path.is_relative_to(film_root) or not clip_path.is_file():
        return True, None
    return True, hashlib.sha256(clip_path.read_bytes()).hexdigest()


def is_request_done(film_dir: Path, req: dict, prod: dict) -> bool:
    req_id = req.get("id")
    req_hash = req.get("hash")
    req_kind = req.get("kind")
    if not isinstance(req_id, str) or not isinstance(req_hash, str):
        return False

    is_chain, current_source_sha256 = _chain_source_sha256(film_dir, req)
    if is_chain and current_source_sha256 is None:
        return False

    submits = prod.get("submits") or []
    if not isinstance(submits, list):
        return False
    qa_verdicts = prod.get("qa_verdicts") or {}

    id_submits = [rec for rec in submits if isinstance(rec, dict) and rec.get("id") == req_id]
    has_any_qa_status = any("qa_status" in rec for rec in id_submits)
    latest_succeeded: dict | None = None
    for rec in reversed(id_submits):
        if rec.get("state") == "succeeded":
            latest_succeeded = rec
            break

    for rec in id_submits:
        rec_hash = rec.get("request_hash")
        if not isinstance(rec_hash, str) or rec_hash.lower() != req_hash.lower():
            continue
        if rec.get("state") != "succeeded":
            continue
        if req_kind == "video":
            if "qa_status" in rec:
                qa_status = rec.get("qa_status")
            elif not has_any_qa_status and rec is latest_succeeded:
                verdict = qa_verdicts.get(req_id) if isinstance(qa_verdicts, dict) else None
                qa_status = verdict.get("status") if isinstance(verdict, dict) else None
            else:
                qa_status = None
            if qa_status != "pass":
                continue
        if is_chain:
            rec_source = rec.get("source_sha256")
            if not isinstance(rec_source, str) or rec_source.lower() != current_source_sha256:
                continue
        return True
    return False


def compute_request_digest(requests: list[dict]) -> str:
    pairs = sorted([req["id"], req["hash"]] for req in requests)
    canonical = json.dumps(pairs, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _run_compile(
    film_dir: Path, *, check_only: bool, bible_only: bool = False, gate_mod: object | None
) -> tuple[dict, list[dict]]:
    prod_path = film_dir / "production.json"
    bible_path = film_dir / "bible.json"
    shots_path = film_dir / "shots.json"
    models_path = film_dir / "models.json"
    script_path = film_dir / "script.md"

    if gate_mod is not None:
        prod_path = film_dir.resolve() / "production.json"
    prod = _load_json_object(prod_path)
    schema_version = prod.get("schema_version")
    if type(schema_version) is not int or schema_version != 2:
        raise CompileFailure(
            [
                f"production.json unsupported schema_version={schema_version!r}; "
                "expected schema_version 2 (start a new film directory with new_film.py)"
            ]
        )

    bible = _load_json_object(bible_path)
    models_doc = _load_json_object(models_path)
    if not bible_only:
        shots_doc = _load_json_object(shots_path)
        script_text = _read_script_text(script_path)
    else:
        shots_doc = {}
        script_text = ""

    errors: list[str] = []
    aspect = str(prod.get("aspect", "16:9"))
    audio_mode = _parse_audio_mode(prod, errors)

    defaults, models_by_id, constraints_by_id = load_and_validate_models(models_doc, audio_mode, errors)
    image_default_id = defaults.get("image")
    voice_default_id = defaults.get("voice")
    voice_options = (
        constraints_by_id[voice_default_id]["voice_options"]
        if voice_default_id and voice_default_id in constraints_by_id
        else []
    )

    bible_type_error = validate_bible(
        bible,
        errors=errors,
        audio_mode=audio_mode,
        voice_options=voice_options,
        voice_model_id=voice_default_id,
    )

    if bible_only:
        if errors:
            raise CompileFailure(errors)
        return (
            {
                "bible_only": True,
                "location_count": len(bible.get("locations") or {}),
                "cast_count": len(bible.get("cast") or {}),
                "prop_count": len(bible.get("props") or {}),
            },
            [],
        )

    if bible_type_error:
        raise CompileFailure(errors)

    if _validate_shots_doc(shots_doc, errors):
        raise CompileFailure(errors)

    shots_list = shots_doc.get("shots") or []
    if not shots_list:
        errors.append("shots.json must contain at least one shot")
    _validate_scenes(shots_doc.get("scenes"), errors)

    scenes_by_id = {
        sc["scene_id"]: sc for sc in (shots_doc.get("scenes") or []) if isinstance(sc.get("scene_id"), str)
    }
    generated_frames = _generated_start_frames(shots_list)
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
    prior_shot_ids: set[str] = set()
    compiled_prompts: list[tuple[str, str]] = []
    requests: list[dict] = []
    request_hashes: dict[str, str] = {}
    defaulted_params: list[dict] = []
    missing_voice_reported: set[str] = set()

    _check_dialogue_consumption(shots_list, cast_map, script_text, audio_mode, errors)

    for shot_index, shot in enumerate(shots_list):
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
        scale = str(setup.get("scale", ""))
        optics = (setup.get("optics") or "").strip()

        loc = locations.get(loc_id)
        if not loc:
            errors.append(f"scene '{sc_id}' references unknown location '{loc_id}'")
            prior_shot_ids.add(sid)
            continue

        plate_key = setup.get("plate_key") or ""
        plate_path = (loc.get("plates") or {}).get(plate_key, "")
        if mode in ("r2v", "composited_i2v") and not plate_path:
            errors.append(f"shot '{sid}' requires a valid location plate for setup '{setup_id}'")

        lstate_key = str(shot.get("lighting_state", ""))
        lstate_text = (loc.get("lighting_states") or {}).get(lstate_key, "")
        if not lstate_text:
            errors.append(f"shot '{sid}' references unknown lighting_state '{lstate_key}'")

        move = "locked_still" if shot.get("camera_move") is None else str(shot["camera_move"])
        if move not in VALID_MOVES:
            errors.append(f"shot '{sid}' invalid camera_move '{move}'")
            move = "locked_still"
        if move != "locked_still" and not str(shot.get("move_motivation") or "").strip():
            errors.append(f"shot '{sid}' camera_move '{move}' requires non-empty move_motivation")

        primary_key = str(shot.get("primary_subject") or "").strip()
        secondary_keys = list(shot.get("secondary_cast") or [])
        if mode == "t2v" and (primary_key or secondary_keys):
            errors.append(f"shot '{sid}' mode 't2v' must not name cast (primary_subject, secondary_cast)")
        cast_prose_parts: list[str] = []
        face_image_ref = ""

        if primary_key:
            member = cast_map.get(primary_key)
            if not member:
                errors.append(f"shot '{sid}' unknown primary_subject '{primary_key}'")
            else:
                cast_prose_parts.append(
                    f"{primary_key}, {member.get('gender_noun') or ''} wearing {member.get('wardrobe_token') or ''}"
                )
                if str(member.get("plate") or "").strip():
                    face_image_ref = str(member["plate"])
                elif mode in ("r2v", "composited_i2v"):
                    errors.append(f"shot '{sid}' primary_subject '{primary_key}' has no plate for mode '{mode}'")

        for sec_key in secondary_keys:
            sec = cast_map.get(sec_key)
            if not sec:
                errors.append(f"shot '{sid}' unknown secondary_cast '{sec_key}'")
            else:
                cast_prose_parts.append(
                    f"secondary figure: {sec.get('gender_noun') or ''} wearing {sec.get('wardrobe_token') or ''}"
                )

        if shot.get("extra_face_ref"):
            errors.append(f"shot '{sid}' attaches more than one face-bearing reference")

        prop_refs: list[tuple[str, str]] = []
        glyph_refs: list[tuple[str, str]] = []
        for pid in shot.get("props") or []:
            pr = props_map.get(pid)
            if not pr:
                errors.append(f"shot '{sid}' unknown prop '{pid}'")
                continue
            if pr.get("sheet"):
                prop_refs.append((str(pr["sheet"]), f"shot '{sid}' prop '{pid}' field sheet"))
            if pr.get("has_text") is True and str(pr.get("glyph_master") or "").strip():
                glyph_refs.append((str(pr["glyph_master"]), f"shot '{sid}' prop '{pid}' field glyph_master"))

        image_refs: list[tuple[str, str]] = []
        if face_image_ref:
            image_refs.append((face_image_ref, f"shot '{sid}' cast '{primary_key}' field plate"))
        if plate_path:
            image_refs.append((plate_path, f"shot '{sid}' location '{loc_id}' field plates['{plate_key}']"))
        image_refs.extend(prop_refs)
        image_refs.extend(glyph_refs)

        raw_dur = shot.get("duration", 8)
        dur = _parse_strict_int(raw_dur)
        if dur is None or dur <= 0:
            errors.append(f"shot '{sid}' invalid duration {raw_dur!r}")
            dur = 0

        start_state = _shot_text(shot, sid, "start_state", errors)
        action = _shot_text(shot, sid, "action", errors)
        if not action:
            errors.append(f"shot '{sid}' missing action")
        if mode == "composited_i2v" and not start_state:
            errors.append(f"shot '{sid}' field start_state is required for composited_i2v")
        for field_name, txt in (("start_state", start_state), ("action", action)):
            if FORMAT_TRAP_RE.search(txt):
                errors.append(f"shot '{sid}' {field_name} contains banned format/cinematic token")
            if AGE_TRAP_RE.search(txt):
                errors.append(f"shot '{sid}' {field_name} contains banned age phrasing")
            if VANISH_TRAP_RE.search(txt):
                errors.append(f"shot '{sid}' {field_name} uses disappearance trap verb; hide prop physically instead")
            journey_match = _light_journey_match(txt)
            if journey_match:
                errors.append(
                    f"shot '{sid}' field {field_name} uses light travel {journey_match!r}; "
                    "keep light steady within a shot"
                )

        dialogue_rows = shot.get("dialogue") or []
        speakers = {str(d.get("speaker", "")).strip() for d in dialogue_rows}
        if len(speakers) > 2:
            errors.append(f"shot '{sid}' has {len(speakers)} speakers; sync breaks above 2")
        if audio_mode == "silent_strip" and dialogue_rows:
            errors.append(f"shot '{sid}' has dialogue but audio_mode is silent_strip")
        on_screen_keys = ([primary_key] if primary_key else []) + secondary_keys
        spoken_units = 0
        formatted_lines: list[str] = []
        voice_notes: list[str] = []
        seen_voice_speakers: set[str] = set()
        for row_num, d in enumerate(dialogue_rows, start=1):
            spk = str(d.get("speaker", "")).strip()
            dlv = str(d.get("delivery", "natural")).strip()
            wds = str(d.get("words", "")).strip()
            if spk not in cast_map:
                errors.append(f"shot '{sid}' dialogue speaker '{spk}' not in bible.cast")
            else:
                member = cast_map[spk]
                if audio_mode == "native_dialogue":
                    if not any(matches_axis_owner(spk, key, cast_map) for key in on_screen_keys):
                        errors.append(
                            f"shot '{sid}' dialogue row {row_num} speaker '{spk}' is not on screen "
                            "(primary_subject or secondary_cast)"
                        )
                    desc = str(member.get("voice_descriptor") or "").strip()
                    if not desc:
                        if spk not in missing_voice_reported:
                            missing_voice_reported.add(spk)
                            errors.append(
                                f"cast '{spk}' missing non-empty voice_descriptor required for native_dialogue"
                            )
                    elif spk not in seen_voice_speakers:
                        seen_voice_speakers.add(spk)
                        voice_notes.append(f"{spk} voice: {desc}")
                elif audio_mode == "voiceover_post":
                    vid = str(member.get("voice_id") or "").strip()
                    if not vid and spk not in missing_voice_reported:
                        missing_voice_reported.add(spk)
                        errors.append(f"cast '{spk}' missing voice_id required for voiceover_post")
            if not wds:
                errors.append(f"shot '{sid}' dialogue row {row_num} field words is empty")
                continue
            if d.get("speech_units") is not None:
                spoken_units += d["speech_units"]
            elif needs_speech_units(wds):
                errors.append(
                    f"shot '{sid}' dialogue row {row_num} needs speech_units, because {SPACELESS_SCRIPT_MESSAGE}"
                )
            else:
                spoken_units += count_speech_units(wds)
            formatted_lines.append(f'{spk} says, {dlv}: "{wds}"')

        if dur > 0 and Fraction(spoken_units) > Fraction(MAX_WPS) * dur:
            errors.append(
                f"shot '{sid}' dialogue density {Decimal(spoken_units) / dur:.2f} units/s exceeds {MAX_WPS} units/s "
                f"({spoken_units} speech units in {dur}s); split across shots without rewriting script.md"
            )

        # Assemble 8-slot prompt
        slot_style = (
            f"full-frame {aspect} image filling the entire frame edge to edge, no bars, no border. "
            f"{(bible.get('style_tokens') or '').strip()}."
        ) + (f" {optics}." if optics else "")
        acoustics = ", still air, quiet room acoustics" if (formatted_lines and audio_mode == "native_dialogue") else ""
        setting_core = f"Setting: {(loc.get('description') or '').strip()}; {lstate_text}"
        slot_setting = f"{setting_core}{acoustics}."
        slot_geometry = f"Geometry: {(loc.get('geometry') or '').strip()}."
        slot_cast = (
            f"Cast: {'; '.join(cast_prose_parts)}." if cast_prose_parts else "Cast: no people in frame."
        )
        axis_owner = scene.get("axis_owner")
        owns_axis = isinstance(axis_owner, str) and any(
            matches_axis_owner(key, axis_owner, cast_map) for key in ([primary_key] if primary_key else []) + secondary_keys
        )
        setup_parts = [scale, setup.get("angle", ""), (setup.get("framing") or "").strip()]
        if owns_axis:
            setup_parts.append(f"{axis_owner} holds screen-left")
        eyeline = setup.get("eyeline")
        if eyeline:
            setup_parts.append(f"looking toward {eyeline.replace('_', '-')}")
            if scale in EYELINE_SCALES and primary_key in cast_map:
                primary_owns_axis = isinstance(axis_owner, str) and matches_axis_owner(primary_key, axis_owner, cast_map)
                required_eyeline = "screen_right" if primary_owns_axis else "screen_left"
                if eyeline != required_eyeline:
                    errors.append(
                        f"shot '{sid}' setup '{setup_id}' field eyeline must be {required_eyeline} "
                        f"for primary_subject '{primary_key}' at scale {scale}"
                    )
        slot_setup = f"Setup {setup_id}: {', '.join(setup_parts)}, camera {VALID_MOVES[move]}."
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

        start_prompt = ""
        if mode == "composited_i2v":
            start_prompt = " ".join(
                [
                    slot_style,
                    f"{setting_core}.",
                    slot_geometry,
                    slot_cast,
                    f"Setup {setup_id}: {', '.join(setup_parts)}.",
                    f"Start state: {start_state}.",
                    slot_avoid,
                ]
            )
            if len(start_prompt) > MAX_PROMPT_CHARS:
                errors.append(
                    f"shot '{sid}' start-frame prompt is {len(start_prompt)} chars (limit {MAX_PROMPT_CHARS}); "
                    "shorten start_state rather than truncating geometry or plates"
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
            resolved_refs, ref_producers = _resolve_shot_references(
                film_dir, image_refs, errors, generated_frames, shot_index
            )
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
            vid_depends_on = ref_producers
        elif mode == "composited_i2v":
            resolved_refs, ref_producers = _resolve_shot_references(
                film_dir, image_refs, errors, generated_frames, shot_index
            )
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
                img_params: dict = {"prompt": start_prompt, "aspect_ratio": aspect}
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
                        depends_on=list(ref_producers),
                        request_hashes=request_hashes,
                    )
                )
            vid_image_param = vid_c["image_param"]
            vid_start_frame = {
                "path": _check_start_frame_destination(film_dir, sid, errors),
                "source": f"request:{start_req_id}",
            }
            vid_depends_on = [start_req_id, *ref_producers]
        elif mode == "i2v":
            if not initial_frame:
                errors.append(f"shot '{sid}' mode 'i2v' requires initial_frame")
                init_ref = {"path": "", "sha256": None}
                init_producer = None
            else:
                init_ref, init_producer = _resolve_shot_reference(
                    film_dir, initial_frame, f"shot '{sid}' field initial_frame", errors, generated_frames, shot_index
                )
            if not vid_c["first_frame"]:
                errors.append(f"shot '{sid}' mode 'i2v' requires first_frame support on model '{model_id}'")
            if vid_c["image_param"] is None or vid_c["max_reference_images"] < 1:
                errors.append(f"shot '{sid}' mode 'i2v' requires an image_param on model '{model_id}'")
            vid_image_param = vid_c["image_param"]
            if init_producer is not None:
                vid_start_frame = {"path": init_ref["path"], "source": f"request:{init_producer}"}
                vid_depends_on = [init_producer]
            else:
                # Third start_frame source ("file") records local file bytes via sha256 for hashing and rebill.
                vid_start_frame = {"path": init_ref["path"], "source": "file", "sha256": init_ref["sha256"]}
        elif mode == "chain":
            if not chain_from:
                errors.append(f"shot '{sid}' mode 'chain' requires chain_from shot id")
            elif chain_from not in prior_shot_ids:
                errors.append(f"shot '{sid}' chain_from '{chain_from}' must name an earlier shot in shots.json")
            else:
                _safe_reference_path(film_dir, f"clips/{chain_from}.mp4", f"shot '{sid}' chain source", errors)
            if not vid_c["first_frame"]:
                errors.append(f"shot '{sid}' mode 'chain' requires first_frame support on model '{model_id}'")
            if vid_c["image_param"] is None or vid_c["max_reference_images"] < 1:
                errors.append(f"shot '{sid}' mode 'chain' requires an image_param on model '{model_id}'")
            vid_image_param = vid_c["image_param"]
            vid_start_frame = {
                "path": _check_start_frame_destination(film_dir, sid, errors),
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
    pending_ids = [req["id"] for req in requests if not is_request_done(film_dir, req, prod)]

    if not check_only:
        prompts_dir = film_dir / "build" / "prompts"
        prompts_dir.mkdir(parents=True, exist_ok=True)
        for sid, prompt in compiled_prompts:
            (prompts_dir / f"{sid}.txt").write_text(prompt + "\n", encoding="utf-8")

        constraints_path = film_dir / "build" / "model_constraints.json"
        constraints_path.write_text(json.dumps(constraints_by_id, indent=2) + "\n", encoding="utf-8")

        requests_path = film_dir / "build" / "requests.json"
        requests_payload = {
            "requests": requests,
            "rebill_ids": rebill_ids,
            "pending_ids": pending_ids,
            "pending_count": len(pending_ids),
        }
        requests_path.write_text(json.dumps(requests_payload, indent=2) + "\n", encoding="utf-8")

        prod["compiled_hashes"] = {req["id"]: req["hash"] for req in requests}
        gate_mod.save_prod(prod_path, prod)

    result = {
        "film_dir": str(film_dir),
        "shot_count": len(compiled_prompts),
        "request_count": len(requests),
        "rebill_count": len(rebill_ids),
        "rebill_ids": rebill_ids,
        "pending_count": len(pending_ids),
        "pending_ids": pending_ids,
        "defaulted_params": defaulted_params,
    }
    return result, requests


def _compile_project_with_requests(
    film_dir: Path, check_only: bool = False, bible_only: bool = False
) -> tuple[dict, list[dict]]:
    if check_only and bible_only:
        raise CompileFailure(["--check-only and --bible-only cannot be used together"])
    if bible_only:
        return _run_compile(film_dir, check_only=True, bible_only=True, gate_mod=None)
    if check_only:
        return _run_compile(film_dir, check_only=True, bible_only=False, gate_mod=None)
    if not film_dir.is_dir():
        raise CompileFailure(["missing required file: production.json"])
    import gate_state

    with gate_state.production_lock(film_dir):
        return _run_compile(film_dir, check_only=False, bible_only=False, gate_mod=gate_state)


def compile_project(film_dir: Path, check_only: bool = False, bible_only: bool = False) -> dict:
    result, _ = _compile_project_with_requests(film_dir, check_only=check_only, bible_only=bible_only)
    return result


def compile_request_set(film_dir: Path) -> tuple[str, list[dict]]:
    _, requests = _compile_project_with_requests(film_dir, check_only=True)
    return compute_request_digest(requests), requests


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Validate and compile film-studio prompts and requests.")
    p.add_argument("film_dir", type=Path)
    mode_group = p.add_mutually_exclusive_group()
    mode_group.add_argument("--check-only", action="store_true")
    mode_group.add_argument("--bible-only", action="store_true")
    p.add_argument("--json", action="store_true", dest="as_json")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = compile_project(
            args.film_dir.resolve(),
            check_only=args.check_only,
            bible_only=args.bible_only,
        )
    except CompileFailure as exc:
        for err in exc.errors:
            print(f"COMPILE ERROR: {err}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(result, indent=2))
    elif args.bible_only:
        print(
            f"bible ok: {result['location_count']} locations, "
            f"{result['cast_count']} cast, {result['prop_count']} props"
        )
    else:
        print(
            f"compiled {result['shot_count']} shots "
            f"({result['request_count']} requests, rebill={result['rebill_count']}: {result['rebill_ids']}, "
            f"pending={result['pending_count']}: {result['pending_ids']})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
