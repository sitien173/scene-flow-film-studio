#!/usr/bin/env python3
"""Offline unit and integration tests for film-studio Python scripts."""
from __future__ import annotations

import contextlib
import copy
import errno
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

if os.name != "nt":
    import fcntl

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "film-studio" / "scripts"
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "novai"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import build_review  # noqa: E402
import compile_film  # noqa: E402
import gate_state  # noqa: E402
import media_index  # noqa: E402
import new_film  # noqa: E402


def load_novai_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def build_models_doc(
    *,
    video_fixture: str = "get_model_video.json",
    image_fixture: str = "get_model_image.json",
    audio_fixture: str | None = "get_model_audio.json",
) -> dict:
    video_raw = load_novai_fixture(video_fixture)
    image_raw = load_novai_fixture(image_fixture)
    models: dict[str, dict] = {
        video_raw["id"]: {
            "model": video_raw["id"],
            "server_id": video_raw["server_id"],
            "version_hash": video_raw["version_hash"],
            "raw": video_raw,
        },
        image_raw["id"]: {
            "model": image_raw["id"],
            "server_id": image_raw["server_id"],
            "version_hash": image_raw["version_hash"],
            "raw": image_raw,
        },
    }
    voice_default: str | None = None
    if audio_fixture is not None:
        audio_raw = load_novai_fixture(audio_fixture)
        voice_default = audio_raw["id"]
        models[audio_raw["id"]] = {
            "model": audio_raw["id"],
            "server_id": audio_raw["server_id"],
            "version_hash": audio_raw["version_hash"],
            "raw": audio_raw,
        }
    return {
        "defaults": {
            "video": video_raw["id"],
            "image": image_raw["id"],
            "voice": voice_default,
        },
        "models": models,
    }


def write_models_json(
    film_dir: Path,
    models_doc: dict | None = None,
    *,
    video_fixture: str = "get_model_video.json",
    image_fixture: str = "get_model_image.json",
    audio_fixture: str | None = "get_model_audio.json",
) -> dict:
    doc = (
        models_doc
        if models_doc is not None
        else build_models_doc(
            video_fixture=video_fixture,
            image_fixture=image_fixture,
            audio_fixture=audio_fixture,
        )
    )
    (film_dir / "models.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return doc


def run_py(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def sample_bible() -> dict:
    return {
        "style_tokens": "warm tungsten key, deep slate shadows, natural skin texture",
        "avoid_tokens": [
            "border",
            "letterbox bars",
            "vignette",
            "frame edges",
            "text overlay",
            "watermark",
        ],
        "locations": {
            "workshop": {
                "description": "quiet watchmaker studio at night",
                "geometry": (
                    "oak workbench spanning center-left to center-right, brass lamp on screen-left "
                    "corner, tall rain-streaked window on screen-right wall"
                ),
                "anchor_plate": "plates/workshop_wide.png",
                "plates": {
                    "wide": "plates/workshop_wide.png",
                    "reverse": "plates/workshop_rev.png",
                },
                "lighting_states": {
                    "lamp_warm": "steady warm tungsten glow from the desk lamp on screen-left, dark window behind",
                    "dawn_cool": "steady pale blue dawn fill from the screen-right window, desk lamp off",
                },
            }
        },
        "cast": {
            "Mara": {
                "base_character": "Mara",
                "gender_noun": "a woman",
                "face_prompt": "a woman with silver-streaked dark hair in a low knot, dark eyes, plain background",
                "body_prompt": "olive linen apron over a plain charcoal shirt",
                "wardrobe_token": "the olive linen apron over a plain charcoal shirt",
                "plate": "plates/cast_turnaround_01.png",
                "voice_descriptor": "warm alto, unhurried cadence, quiet crisp diction",
                "voice_id": "ICL_en_female_erica",
            },
            "Mara_coat": {
                "base_character": "Mara",
                "gender_noun": "a woman",
                "face_prompt": "a woman with silver-streaked dark hair in a low knot, dark eyes, plain background",
                "body_prompt": "heavy navy wool coat, collar turned up, no print",
                "wardrobe_token": "the heavy navy wool coat",
                "plate": "plates/cast_turnaround_02.png",
                "voice_descriptor": "warm alto, unhurried cadence, quiet crisp diction",
                "voice_id": "ICL_en_female_erica",
            },
            "Visitor": {
                "base_character": "Visitor",
                "gender_noun": "a man",
                "face_prompt": "a man with short grey beard, weathered cheekbones, plain background",
                "body_prompt": "plain dark oilskin jacket",
                "wardrobe_token": "the plain dark oilskin jacket",
                "plate": "plates/cast_turnaround_03.png",
                "voice_descriptor": "low weathered baritone, measured pace",
                "voice_id": "ICL_en_male_henry1",
            },
        },
        "props": {
            "chronometer": {
                "description": "brushed brass marine chronometer with a blank ivory dial",
                "sheet": "plates/prop_chronometer.png",
                "scale_anchor": "beside an adult hand on the oak bench edge",
                "has_text": False,
                "glyph_master": "",
            }
        },
        "setups": {
            "A_WIDE": {
                "location": "workshop",
                "plate_key": "wide",
                "scale": "WS",
                "angle": "eye_level",
                "optics": "deep focus, natural standard perspective",
                "axis_owner": "Mara",
                "framing": "wide two-shot across the oak workbench, Mara seated at the bench end nearest the lamp",
            },
            "C_CU_MARA": {
                "location": "workshop",
                "plate_key": "reverse",
                "scale": "CU",
                "angle": "eye_level",
                "optics": "shallow depth of field, medium-telephoto portrait compression",
                "axis_owner": "Mara",
                "framing": "close-up on Mara looking toward screen-right",
            },
        },
    }


def sample_shots() -> dict:
    return {
        "scenes": [
            {
                "scene_id": "sc01",
                "location": "workshop",
                "axis_owner": "Mara",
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
                        "words": "You came before the tide turned.",
                    }
                ],
            },
            {
                "id": "ka02",
                "scene_id": "sc01",
                "setup": "C_CU_MARA",
                "lighting_state": "dawn_cool",
                "mode": "composited_i2v",
                "duration": 6,
                "camera_move": "slow_push_in",
                "move_motivation": "heighten quiet realization as Mara closes the brass lid",
                "primary_subject": "Mara",
                "secondary_cast": [],
                "props": ["chronometer"],
                "start_state": "Mara's fingers hovering two inches above the open brass chronometer lid",
                "action": "Mara gently closes the brass chronometer lid and slides it into the bench drawer",
                "dialogue": [],
            },
        ],
    }


SAMPLE_SCRIPT = """# Harbor Time

## Scene sc01 - Workshop
Mara: You came before the tide turned.
"""

NO_DIALOGUE_SCRIPT = "# Harbor Time\n\n## Scene sc01 - Workshop\n"


def bible_reference_paths(bible: dict) -> list[str]:
    """Return every plate, sheet, and glyph path that a bible names as a string."""
    def entries(doc: object, key: str) -> list[dict]:
        section = doc.get(key) if isinstance(doc, dict) else None
        return [v for v in section.values() if isinstance(v, dict)] if isinstance(section, dict) else []

    paths: list[object] = []
    for loc in entries(bible, "locations"):
        paths.append(loc.get("anchor_plate"))
        plates = loc.get("plates")
        paths.extend(plates.values() if isinstance(plates, dict) else [])
    paths.extend(member.get("plate") for member in entries(bible, "cast"))
    for prop in entries(bible, "props"):
        paths.extend((prop.get("sheet"), prop.get("glyph_master")))
    return [p for p in paths if isinstance(p, str) and p.strip()]


def write_reference_placeholders(film_dir: Path, bible: dict) -> None:
    """Write small placeholder bytes for each local reference path that the bible names."""
    film_root = film_dir.resolve()
    for rel in bible_reference_paths(bible):
        if "\x00" in rel or "://" in rel or Path(rel).is_absolute():
            continue
        target = (film_root / rel).resolve()
        if not target.is_relative_to(film_root):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"placeholder:" + rel.encode("utf-8"))


def write_project_fixtures(
    film_dir: Path,
    bible: dict | None = None,
    shots: dict | None = None,
    script: str = SAMPLE_SCRIPT,
    models_doc: dict | None = None,
) -> None:
    bible_doc = bible or sample_bible()
    write_reference_placeholders(film_dir, bible_doc)
    (film_dir / "script.md").write_text(script, encoding="utf-8")
    (film_dir / "treatment.md").write_text("# Treatment\nQuiet nocturnal chamber drama.\n", encoding="utf-8")
    (film_dir / "bible.json").write_text(json.dumps(bible_doc, indent=2), encoding="utf-8")
    (film_dir / "shots.json").write_text(json.dumps(shots or sample_shots(), indent=2), encoding="utf-8")
    write_models_json(film_dir, models_doc=models_doc)


class FilmStudioScriptsTest(unittest.TestCase):
    def test_new_film_schema2_and_autonomous_vnd_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            bad = run_py("new_film.py", str(film), "--title", "Harbor", "--mode", "autonomous")
            self.assertEqual(bad.returncode, 2, bad.stderr)
            self.assertIn("--max-vnd", bad.stderr)

            bad_zero = run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "0")
            self.assertEqual(bad_zero.returncode, 2, bad_zero.stderr)

            bad_neg = run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "-500")
            self.assertEqual(bad_neg.returncode, 2, bad_neg.stderr)

            # Removed flags must be rejected
            for removed_flag in (["--lane", "A"], ["--project-id", "proj-123"], ["--max-credits", "40"]):
                rej = run_py("new_film.py", str(film), "--title", "Harbor", *removed_flag)
                self.assertEqual(rej.returncode, 2, f"expected {removed_flag} to be rejected")

            # Default gated scaffold writes schema 2 keys with default voiceover_post and random film_uid
            film_a = Path(tmp) / "harbor-a"
            film_b = Path(tmp) / "harbor-b"
            ok_a = run_py("new_film.py", str(film_a), "--title", "Harbor", "--json")
            ok_b = run_py("new_film.py", str(film_b), "--title", "Harbor", "--json")
            self.assertEqual(ok_a.returncode, 0, ok_a.stderr)
            self.assertEqual(ok_b.returncode, 0, ok_b.stderr)
            prod_a = json.loads((film_a / "production.json").read_text(encoding="utf-8"))
            prod_b = json.loads((film_b / "production.json").read_text(encoding="utf-8"))

            self.assertEqual(prod_a.get("schema_version"), 2)
            self.assertIsInstance(prod_a.get("film_uid"), str)
            self.assertRegex(prod_a["film_uid"], r"^[0-9a-f]{32}$")
            self.assertNotEqual(prod_a["film_uid"], prod_b["film_uid"])
            self.assertEqual(prod_a["title"], "Harbor")
            self.assertEqual(prod_a["slug"], "harbor-a")
            self.assertEqual(prod_a["aspect"], "16:9")
            self.assertEqual(prod_a["audio_mode"], "voiceover_post")
            self.assertEqual(prod_a["captions"], "none")
            self.assertEqual(prod_a["mode"], "gated")
            self.assertIsNone(prod_a["budget_ceiling_vnd"])
            self.assertEqual(prod_a["spent_vnd"], 0)
            self.assertIsNone(prod_a["confirmed_estimate_vnd"])
            self.assertEqual(prod_a["gates"], {})
            self.assertEqual(prod_a["compiled_hashes"], {})
            self.assertEqual(prod_a["submits"], [])
            self.assertEqual(prod_a["rerolls"], {})
            self.assertEqual(prod_a["qa_verdicts"], {})
            for obsolete in ("lane", "project_id", "credit_ceiling", "credits_spent", "media_ids"):
                self.assertNotIn(obsolete, prod_a)

            # Autonomous scaffold with positive --max-vnd
            ok = run_py(
                "new_film.py",
                str(film),
                "--title",
                "Harbor",
                "--aspect",
                "16:9",
                "--mode",
                "autonomous",
                "--max-vnd",
                "40000",
                "--json",
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod["schema_version"], 2)
            self.assertEqual(prod["budget_ceiling_vnd"], 40000)
            self.assertEqual(prod["spent_vnd"], 0)
            self.assertIsNone(prod["confirmed_estimate_vnd"])
            self.assertTrue((film / "plates").is_dir())
            self.assertTrue((film / "build" / "prompts").is_dir())

    def test_gate_state_hash_invalidation_and_models_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "100000").returncode,
                0,
            )
            write_project_fixtures(film)

            # Script gate approval and mutation invalidation
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "script").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "script").returncode, 0)
            (film / "script.md").write_text(SAMPLE_SCRIPT + "\nVisitor: It never waits.\n", encoding="utf-8")
            stale = run_py("gate_state.py", "check", str(film), "--gate", "script")
            self.assertNotEqual(stale.returncode, 0)

            # Re-approve prerequisite gates (script -> vision) before shots gate tests
            (film / "script.md").write_text(SAMPLE_SCRIPT, encoding="utf-8")
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "vision").returncode, 0)

            # shots gate requires models.json and tracks its sha256
            models_backup = (film / "models.json").read_text(encoding="utf-8")
            (film / "models.json").unlink()
            missing_models = run_py("gate_state.py", "approve", str(film), "--gate", "shots")
            self.assertNotEqual(missing_models.returncode, 0)
            self.assertIn("models.json", missing_models.stderr)

            (film / "models.json").write_text(models_backup, encoding="utf-8")
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            app_shots = run_py("gate_state.py", "approve", str(film), "--gate", "shots", "--json")
            self.assertEqual(app_shots.returncode, 0, app_shots.stderr)
            self.assertIn("models.json", json.loads(app_shots.stdout)["files"])
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "shots").returncode, 0)

            # Mutating models.json reopens shots gate
            mutated_models = json.loads(models_backup)
            mutated_models["models"]["seedance-2.5-3"]["version_hash"] = "mutated-hash"
            (film / "models.json").write_text(json.dumps(mutated_models, indent=2) + "\n", encoding="utf-8")
            stale_shots = run_py("gate_state.py", "check", str(film), "--gate", "shots")
            self.assertNotEqual(stale_shots.returncode, 0)
            self.assertIn("models.json", stale_shots.stderr)

            # Re-approve shots with current models.json and record a matching QA-passed submit before canary
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 0)
            _, compiled_reqs = compile_film.compile_request_set(film)
            req_hash = {r["id"]: r["hash"] for r in compiled_reqs}["ka01"]
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    req_hash,
                    "--quoted-vnd",
                    "5000",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-create",
                    str(film),
                    "--id",
                    "ka01",
                    "--cost-vnd",
                    "5000",
                    "--generation-id",
                    "gen-canary",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-result",
                    str(film),
                    "--id",
                    "ka01",
                    "--state",
                    "succeeded",
                    "--qa-status",
                    "pass",
                ).returncode,
                0,
            )
            app_canary = run_py("gate_state.py", "approve", str(film), "--gate", "canary", "--json")
            self.assertEqual(app_canary.returncode, 0, app_canary.stderr)
            self.assertIn("models.json", json.loads(app_canary.stdout)["files"])
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "canary").returncode, 0)
            (film / "models.json").write_text(models_backup, encoding="utf-8")
            stale_canary = run_py("gate_state.py", "check", str(film), "--gate", "canary")
            self.assertNotEqual(stale_canary.returncode, 0)
            self.assertIn("models.json", stale_canary.stderr)

    def test_gate_state_vnd_ledger_pending_ceiling_keys_and_refunds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "100000").returncode,
                0,
            )
            prod0 = json.loads((film / "production.json").read_text(encoding="utf-8"))
            uid = prod0["film_uid"]
            h1 = "0123456789abcdef" * 4
            h2 = "fedcba9876543210" * 4
            h3 = "1122334455667788" * 4

            # Two pending submits totaling 80000 VND
            s1 = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                h1,
                "--quoted-vnd",
                "40000",
            )
            self.assertEqual(s1.returncode, 0, s1.stderr)
            expected_key0 = f"{uid}-ka01-{h1[:12]}-a0"
            self.assertEqual(s1.stdout.strip(), expected_key0)

            s2 = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka02",
                "--kind",
                "plate",
                "--request-hash",
                h2,
                "--quoted-vnd",
                "40000",
                "--json",
            )
            self.assertEqual(s2.returncode, 0, s2.stderr)
            rec2 = json.loads(s2.stdout)
            self.assertEqual(rec2["idempotency_key"], f"{uid}-ka02-{h2[:12]}-a0")
            self.assertEqual(rec2["attempt"], 0)
            self.assertEqual(rec2["state"], "pending")
            self.assertEqual(rec2["quoted_vnd"], 40000)
            self.assertEqual(rec2["charged_vnd"], 0)
            self.assertIs(rec2["refunded"], False)

            # Third pending submit exceeding ceiling (80000 + 30000 > 100000) is refused and writes nothing
            before_bytes = (film / "production.json").read_bytes()
            over = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka03",
                "--kind",
                "voice",
                "--request-hash",
                h3,
                "--quoted-vnd",
                "30000",
            )
            self.assertNotEqual(over.returncode, 0)
            self.assertEqual(over.stdout.strip(), "")
            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

            # Concurrent submit for pending id is refused and writes nothing
            dup_pending = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                h1,
                "--quoted-vnd",
                "1000",
            )
            self.assertNotEqual(dup_pending.returncode, 0)
            self.assertEqual(dup_pending.stdout.strip(), "")
            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

            # record-create transitions pending -> created and adds cost to spent_vnd
            rc = run_py(
                "gate_state.py",
                "record-create",
                str(film),
                "--id",
                "ka01",
                "--cost-vnd",
                "35000",
                "--generation-id",
                "gen-001",
                "--json",
            )
            self.assertEqual(rc.returncode, 0, rc.stderr)
            prod_after_create = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod_after_create["spent_vnd"], 35000)
            self.assertEqual(prod_after_create["submits"][0]["state"], "created")
            self.assertEqual(prod_after_create["submits"][0]["charged_vnd"], 35000)
            self.assertEqual(prod_after_create["submits"][0]["generation_id"], "gen-001")

            # Concurrent submit while created is refused
            dup_created = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                h1,
                "--quoted-vnd",
                "1000",
            )
            self.assertNotEqual(dup_created.returncode, 0)
            self.assertEqual(dup_created.stdout.strip(), "")

            # timeout_reconcile keeps charge and blocks new submits until final state
            tr = run_py(
                "gate_state.py",
                "record-result",
                str(film),
                "--id",
                "ka01",
                "--state",
                "timeout_reconcile",
                "--note",
                "waited 20m",
            )
            self.assertEqual(tr.returncode, 0, tr.stderr)
            prod_tr = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod_tr["spent_vnd"], 35000)
            self.assertEqual(prod_tr["submits"][0]["state"], "timeout_reconcile")
            dup_tr = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                h1,
                "--quoted-vnd",
                "1000",
            )
            self.assertNotEqual(dup_tr.returncode, 0)
            self.assertEqual(dup_tr.stdout.strip(), "")

            # Refund reversal from timeout_reconcile -> failed with --refunded
            rf = run_py(
                "gate_state.py",
                "record-result",
                str(film),
                "--id",
                "ka01",
                "--state",
                "failed",
                "--refunded",
                "--json",
            )
            self.assertEqual(rf.returncode, 0, rf.stderr)
            prod_rf = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod_rf["spent_vnd"], 0)
            self.assertEqual(prod_rf["submits"][0]["state"], "failed")
            self.assertEqual(prod_rf["submits"][0]["charged_vnd"], 0)
            self.assertIs(prod_rf["submits"][0]["refunded"], True)

            # Second submit for ka01 produces key ending in -a1
            s1_retry = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                h1,
                "--quoted-vnd",
                "35000",
            )
            self.assertEqual(s1_retry.returncode, 0, s1_retry.stderr)
            self.assertEqual(s1_retry.stdout.strip(), f"{uid}-ka01-{h1[:12]}-a1")

            # Pending submit whose create never returned can be resolved via record-result with charged 0
            rr_pending = run_py(
                "gate_state.py",
                "record-result",
                str(film),
                "--id",
                "ka02",
                "--state",
                "failed",
                "--note",
                "create timed out before response",
            )
            self.assertEqual(rr_pending.returncode, 0, rr_pending.stderr)
            prod_p = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod_p["submits"][1]["state"], "failed")
            self.assertEqual(prod_p["submits"][1]["charged_vnd"], 0)
            self.assertEqual(prod_p["spent_vnd"], 0)

            # Removed flags are rejected
            old_flag = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--shot",
                "ka03",
                "--command",
                "x",
                "--quoted-credits",
                "5",
            )
            self.assertEqual(old_flag.returncode, 2)

    def test_gate_state_reroll_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "500000").returncode,
                0,
            )
            req_hash = "ab" * 32

            # Failed and cancelled submits never count toward MAX_REROLLS = 2
            for idx, final_state in enumerate(("failed", "cancelled", "failed")):
                sub = run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    req_hash,
                    "--quoted-vnd",
                    "10000",
                )
                self.assertEqual(sub.returncode, 0, sub.stderr)
                self.assertTrue(sub.stdout.strip().endswith(f"-a{idx}"))
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "record-create",
                        str(film),
                        "--id",
                        "ka01",
                        "--cost-vnd",
                        "10000",
                        "--generation-id",
                        f"gen-fail-{idx}",
                    ).returncode,
                    0,
                )
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "record-result",
                        str(film),
                        "--id",
                        "ka01",
                        "--state",
                        final_state,
                        "--refunded",
                    ).returncode,
                    0,
                )

            # Two succeeded takes are allowed (attempts 3 and 4)
            for idx in (3, 4):
                sub = run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    req_hash,
                    "--quoted-vnd",
                    "10000",
                )
                self.assertEqual(sub.returncode, 0, sub.stderr)
                self.assertTrue(sub.stdout.strip().endswith(f"-a{idx}"))
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "record-create",
                        str(film),
                        "--id",
                        "ka01",
                        "--cost-vnd",
                        "10000",
                        "--generation-id",
                        f"gen-ok-{idx}",
                    ).returncode,
                    0,
                )
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "record-result",
                        str(film),
                        "--id",
                        "ka01",
                        "--state",
                        "succeeded",
                        "--qa-status",
                        "fail",
                    ).returncode,
                    0,
                )

            # Third submit after 2 succeeded takes is refused and writes nothing
            before_bytes = (film / "production.json").read_bytes()
            refused = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                req_hash,
                "--quoted-vnd",
                "10000",
            )
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(refused.stdout.strip(), "")
            self.assertIn("reroll", refused.stderr.lower())
            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

    def test_gate_state_confirm_estimate_and_autonomous_enforcement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py(
                    "new_film.py",
                    str(film),
                    "--title",
                    "Harbor",
                    "--mode",
                    "autonomous",
                    "--max-vnd",
                    "100000",
                ).returncode,
                0,
            )
            req_hash = "cd" * 32

            # Autonomous mode refuses log-submit before confirm-estimate
            before_bytes = (film / "production.json").read_bytes()
            unconfirmed = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                req_hash,
                "--quoted-vnd",
                "20000",
            )
            self.assertNotEqual(unconfirmed.returncode, 0)
            self.assertEqual(unconfirmed.stdout.strip(), "")
            self.assertIn("confirm-estimate", unconfirmed.stderr)
            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

            # confirm-estimate rejects non-positive or above-ceiling values
            self.assertNotEqual(
                run_py("gate_state.py", "confirm-estimate", str(film), "--total-vnd", "0").returncode,
                0,
            )
            self.assertNotEqual(
                run_py("gate_state.py", "confirm-estimate", str(film), "--total-vnd", "150000").returncode,
                0,
            )

            # Valid confirm-estimate <= ceiling succeeds
            ce = run_py("gate_state.py", "confirm-estimate", str(film), "--total-vnd", "60000", "--json")
            self.assertEqual(ce.returncode, 0, ce.stderr)
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod["confirmed_estimate_vnd"], 60000)

            # Spend 40000 VND on ka01
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    req_hash,
                    "--quoted-vnd",
                    "40000",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-create",
                    str(film),
                    "--id",
                    "ka01",
                    "--cost-vnd",
                    "40000",
                    "--generation-id",
                    "gen-a1",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-result",
                    str(film),
                    "--id",
                    "ka01",
                    "--state",
                    "succeeded",
                ).returncode,
                0,
            )

            # Next submit pushing total (70000) above confirmed_estimate_vnd (60000) is refused
            before_over = (film / "production.json").read_bytes()
            over_est = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka02",
                "--kind",
                "video",
                "--request-hash",
                req_hash,
                "--quoted-vnd",
                "30000",
            )
            self.assertNotEqual(over_est.returncode, 0)
            self.assertEqual(over_est.stdout.strip(), "")
            self.assertIn("human confirmation", over_est.stderr.lower())
            self.assertEqual((film / "production.json").read_bytes(), before_over)

            # Updating confirmed estimate allows the submit
            self.assertEqual(
                run_py("gate_state.py", "confirm-estimate", str(film), "--total-vnd", "80000").returncode,
                0,
            )
            ok2 = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka02",
                "--kind",
                "video",
                "--request-hash",
                req_hash,
                "--quoted-vnd",
                "30000",
            )
            self.assertEqual(ok2.returncode, 0, ok2.stderr)

    def test_schema_version_refusal_core_scripts(self) -> None:
        for bad_prod in (
            {"title": "Legacy", "slug": "legacy", "aspect": "16:9"},
            {"schema_version": 1, "title": "Legacy", "slug": "legacy", "aspect": "16:9"},
        ):
            with self.subTest(prod=bad_prod), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "legacy"
                film.mkdir(parents=True)
                (film / "production.json").write_text(json.dumps(bad_prod, indent=2), encoding="utf-8")
                write_project_fixtures(film)

                for cmd in (
                    ("gate_state.py", "approve", str(film), "--gate", "script"),
                    ("gate_state.py", "check", str(film), "--gate", "script"),
                    (
                        "gate_state.py",
                        "log-submit",
                        str(film),
                        "--id",
                        "ka01",
                        "--kind",
                        "video",
                        "--request-hash",
                        "a" * 64,
                        "--quoted-vnd",
                        "1000",
                    ),
                    (
                        "gate_state.py",
                        "record-create",
                        str(film),
                        "--id",
                        "ka01",
                        "--cost-vnd",
                        "1000",
                        "--generation-id",
                        "g1",
                    ),
                    ("gate_state.py", "record-result", str(film), "--id", "ka01", "--state", "failed"),
                    ("gate_state.py", "confirm-estimate", str(film), "--total-vnd", "5000"),
                    ("new_film.py", str(film), "--title", "Legacy"),
                ):
                    res = run_py(*cmd)
                    self.assertNotEqual(res.returncode, 0, f"expected refusal for {cmd}")
                    self.assertIn("schema_version", res.stderr, f"expected schema_version in stderr for {cmd}: {res.stderr}")

                comp = run_py("compile_film.py", str(film))
                self.assertNotEqual(comp.returncode, 0)
                self.assertIn("COMPILE ERROR", comp.stderr)
                self.assertIn("schema_version", comp.stderr)

    def test_normalize_model_constraints_fixtures(self) -> None:
        video_c = compile_film.normalize_model_constraints(load_novai_fixture("get_model_video.json"))
        self.assertEqual(video_c["durations"], list(range(4, 31)))
        self.assertEqual(video_c["duration_param"], "duration")
        self.assertEqual(video_c["aspect_ratios"], ["9:16", "16:9", "1:1", "4:3", "3:4", "21:9"])
        self.assertNotIn("auto", video_c["aspect_ratios"])
        self.assertEqual(video_c["image_param"], "image_urls")
        self.assertEqual(video_c["max_reference_images"], 30)
        self.assertTrue(video_c["first_frame"])
        self.assertEqual(video_c["image_mode_options"], ["reference", "first_frame", "first_last"])
        self.assertEqual(video_c["voice_options"], [])
        self.assertIn("prompt", video_c["param_names"])
        self.assertIn("audio", video_c["param_names"])
        self.assertEqual(set(video_c["required_params"]), {"prompt", "resolution", "duration"})
        self.assertIsNone(video_c["combinations"])

        veo_c = compile_film.normalize_model_constraints(load_novai_fixture("get_model_video_no_duration.json"))
        self.assertEqual(veo_c["durations"], [])
        self.assertIsNone(veo_c["duration_param"])
        self.assertEqual(veo_c["aspect_ratios"], ["16:9", "9:16"])
        self.assertEqual(veo_c["image_param"], "image_urls")
        self.assertEqual(veo_c["max_reference_images"], 3)
        self.assertFalse(veo_c["first_frame"])
        self.assertEqual(veo_c["image_mode_options"], [])
        self.assertEqual(veo_c["voice_options"], [])
        self.assertEqual(set(veo_c["required_params"]), {"prompt", "quality", "aspect_ratio"})
        self.assertIsNone(veo_c["combinations"])

        image_c = compile_film.normalize_model_constraints(load_novai_fixture("get_model_image.json"))
        self.assertEqual(image_c["durations"], [])
        self.assertIsNone(image_c["duration_param"])
        self.assertEqual(image_c["aspect_ratios"], ["9:16", "3:4", "1:1", "4:3", "16:9"])
        self.assertEqual(image_c["image_param"], "reference_image_urls")
        self.assertEqual(image_c["max_reference_images"], 20)
        self.assertFalse(image_c["first_frame"])
        self.assertEqual(image_c["image_mode_options"], [])
        self.assertEqual(image_c["voice_options"], [])
        self.assertEqual(set(image_c["required_params"]), {"prompt", "aspect_ratio"})

        audio_c = compile_film.normalize_model_constraints(load_novai_fixture("get_model_audio.json"))
        self.assertEqual(audio_c["durations"], [])
        self.assertIsNone(audio_c["duration_param"])
        self.assertEqual(audio_c["aspect_ratios"], [])
        self.assertIsNone(audio_c["image_param"])
        self.assertEqual(audio_c["max_reference_images"], 0)
        self.assertFalse(audio_c["first_frame"])
        self.assertEqual(audio_c["image_mode_options"], [])
        self.assertIn("ICL_en_female_erica", audio_c["voice_options"])
        self.assertIn("ICL_en_male_henry1", audio_c["voice_options"])
        self.assertEqual(set(audio_c["required_params"]), {"voice", "text"})

        # Number range seconds param, single required image_url -> first_frame True, preference order
        synthetic_raw = {
            "id": "synth-i2v",
            "output": "video",
            "combinations": [{"seconds": 5, "resolution": "720p"}],
            "params": [
                {"name": "prompt", "type": "string", "required": True},
                {"name": "seconds", "type": "integer", "required": True, "min": 5, "max": 7},
                {"name": "aspect_ratio", "type": "enum", "required": True, "options": [{"value": "16:9"}]},
                {"name": "extra_img", "type": "file_url", "file_type": "image", "required": False, "multiple": True, "max_files": 4},
                {"name": "image_url", "type": "file_url", "file_type": "image", "required": True, "multiple": False},
            ],
        }
        synth_c = compile_film.normalize_model_constraints(synthetic_raw)
        self.assertEqual(synth_c["durations"], [5, 6, 7])
        self.assertEqual(synth_c["duration_param"], "seconds")
        self.assertEqual(synth_c["image_param"], "image_url")
        self.assertEqual(synth_c["max_reference_images"], 1)
        self.assertTrue(synth_c["first_frame"])
        self.assertEqual(synth_c["combinations"], [{"seconds": 5, "resolution": "720p"}])

    def test_compile_film_fail_closed_video_no_duration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc(video_fixture="get_model_video_no_duration.json")
            write_project_fixtures(film, models_doc=models_doc)

            res = run_py("compile_film.py", str(film))
            self.assertNotEqual(res.returncode, 0, "expected google-veo-3.1 without duration param to fail")
            self.assertIn("COMPILE ERROR", res.stderr)
            self.assertIn("google-veo-3.1", res.stderr)
            self.assertIn("duration", res.stderr.lower())

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["models"]["nano-banana-2.1"]["raw"]["params"] = [
                p for p in models_doc["models"]["nano-banana-2.1"]["raw"]["params"] if p["name"] != "aspect_ratio"
            ]
            write_project_fixtures(film, models_doc=models_doc)

            res = run_py("compile_film.py", str(film))
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("COMPILE ERROR", res.stderr)
            self.assertIn("nano-banana-2.1", res.stderr)
            self.assertIn("aspect_ratio", res.stderr.lower())

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            shots = sample_shots()
            shots["shots"][0]["model"] = "nano-banana-2.1"
            write_project_fixtures(film, shots=shots)

            res = run_py("compile_film.py", str(film))
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("COMPILE ERROR", res.stderr)
            self.assertIn("duration", res.stderr.lower())

    def test_compile_film_rejects_missing_models_and_missing_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            write_project_fixtures(film)
            (film / "models.json").unlink()

            res = run_py("compile_film.py", str(film))
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("COMPILE ERROR", res.stderr)
            self.assertIn("models.json", res.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["defaults"]["video"] = ""
            write_project_fixtures(film, models_doc=models_doc)

            res = run_py("compile_film.py", str(film))
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("COMPILE ERROR", res.stderr)
            self.assertIn("defaults.video", res.stderr)

    def test_compile_film_rejects_extend_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            shots = sample_shots()
            shots["shots"][1]["mode"] = "extend"
            shots["shots"][1]["extend_from"] = "ka01"
            write_project_fixtures(film, shots=shots)

            res = run_py("compile_film.py", str(film))
            self.assertNotEqual(res.returncode, 0, "expected extend mode to be rejected")
            self.assertIn("COMPILE ERROR", res.stderr)
            self.assertIn("extend", res.stderr.lower())
            self.assertNotIn("rung", res.stderr.lower())

    def test_compile_film_valid_and_model_constraints_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            write_project_fixtures(film)
            models_before = (film / "models.json").read_text(encoding="utf-8")

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)

            p1 = (film / "build" / "prompts" / "ka01.txt").read_text(encoding="utf-8")
            self.assertTrue(p1.startswith("full-frame 16:9 image filling the entire frame edge to edge, no bars, no border."))
            self.assertIn("oak workbench spanning center-left to center-right", p1)
            self.assertIn('Mara says, quiet, measured: "You came before the tide turned."', p1)
            self.assertLessEqual(len(p1), 1400)
            self.assertFalse((film / "build" / "run.sh").exists())
            self.assertFalse((film / "build" / "movie.toml").exists())
            self.assertFalse((film / "build" / "chain.jsonl").exists())

            mc_path = film / "build" / "model_constraints.json"
            self.assertTrue(mc_path.is_file())
            mc = json.loads(mc_path.read_text(encoding="utf-8"))
            self.assertIn("seedance-2.5-3", mc)
            self.assertIn("nano-banana-2.1", mc)
            self.assertIn("tts", mc)
            # Compiler must never write constraints back into models.json
            self.assertEqual((film / "models.json").read_text(encoding="utf-8"), models_before)

    def test_compile_film_rejects_cinematography_and_model_constraint_violations(self) -> None:
        cases: list[tuple[str, str, callable]] = []

        def bad_format(b: dict, s: dict, m: dict) -> None:
            b["style_tokens"] = "cinematic 35mm film grain look"

        def bad_light_journey(b: dict, s: dict, m: dict) -> None:
            b["locations"]["workshop"]["lighting_states"]["lamp_warm"] = "sunlight strikes the top and travels down the wall"

        def bad_age(b: dict, s: dict, m: dict) -> None:
            b["cast"]["Mara"]["face_prompt"] = "a 32-year-old woman with dark hair"

        def bad_wps(b: dict, s: dict, m: dict) -> None:
            s["shots"][0]["duration"] = 4
            s["shots"][0]["dialogue"] = [
                {"speaker": "Mara", "delivery": "calm", "words": "One two three four five six seven eight nine ten eleven twelve."}
            ]

        def bad_axis(b: dict, s: dict, m: dict) -> None:
            b["setups"]["A_WIDE"]["axis_owner"] = "Visitor"

        def bad_shot_id(b: dict, s: dict, m: dict) -> None:
            s["shots"][0]["id"] = "shot_01"

        def bad_overlength(b: dict, s: dict, m: dict) -> None:
            s["shots"][0]["action"] = " Mara adjusts the brass bezel carefully." * 35

        def bad_duration_not_in_durations(b: dict, s: dict, m: dict) -> None:
            s["shots"][0]["duration"] = 2

        def bad_too_many_references(b: dict, s: dict, m: dict) -> None:
            for p in m["models"]["seedance-2.5-3"]["raw"]["params"]:
                if p["name"] == "image_urls":
                    p["max_files"] = 2

        def bad_i2v_without_first_frame(b: dict, s: dict, m: dict) -> None:
            m["models"]["seedance-2.5-3"]["raw"]["params"] = [
                p for p in m["models"]["seedance-2.5-3"]["raw"]["params"] if p["name"] != "image_mode"
            ]
            s["shots"][1]["mode"] = "i2v"
            s["shots"][1]["initial_frame"] = "plates/workshop_wide.png"

        def bad_unknown_model_id(b: dict, s: dict, m: dict) -> None:
            s["shots"][0]["model"] = "nonexistent-video-model"

        def bad_costume_face_mismatch(b: dict, s: dict, m: dict) -> None:
            b["cast"]["Mara_coat"]["face_prompt"] = "a woman with blonde hair"

        def bad_aspect_ratio(b: dict, s: dict, m: dict) -> None:
            for p in m["models"]["seedance-2.5-3"]["raw"]["params"]:
                if p["name"] == "aspect_ratio":
                    p["options"] = [{"value": "9:16", "label": "9:16"}]

        def bad_chain_forward_ref(b: dict, s: dict, m: dict) -> None:
            s["shots"][0]["mode"] = "chain"
            s["shots"][0]["chain_from"] = "ka02"

        def bad_combinations_unlisted(b: dict, s: dict, m: dict) -> None:
            m["models"]["seedance-2.5-3"]["raw"]["combinations"] = [
                {"duration": "4", "resolution": "480p"}
            ]

        def bad_combinations_uninterpretable(b: dict, s: dict, m: dict) -> None:
            m["models"]["seedance-2.5-3"]["raw"]["combinations"] = "not-a-valid-structure"

        def bad_missing_required_param(b: dict, s: dict, m: dict) -> None:
            m["models"]["seedance-2.5-3"]["raw"]["params"].append(
                {"name": "mystery_token", "type": "string", "required": True}
            )

        def bad_r2v_no_image_param(b: dict, s: dict, m: dict) -> None:
            m["models"]["seedance-2.5-3"]["raw"]["params"] = [
                p for p in m["models"]["seedance-2.5-3"]["raw"]["params"] if p["name"] != "image_urls"
            ]

        cases.extend(
            [
                ("film_format", "format", bad_format),
                ("light_journey", "travel verb", bad_light_journey),
                ("age_word", "age phrasing", bad_age),
                ("wps_over_2_5", "units/s", bad_wps),
                ("axis_break", "axis_owner", bad_axis),
                ("shot_id_regex", "shot id", bad_shot_id),
                ("over_1400_chars", "1400", bad_overlength),
                ("duration_not_in_durations", "duration", bad_duration_not_in_durations),
                ("too_many_references", "reference", bad_too_many_references),
                ("i2v_without_first_frame", "first_frame", bad_i2v_without_first_frame),
                ("unknown_model_id", "unknown model", bad_unknown_model_id),
                ("costume_face_mismatch", "face_prompt", bad_costume_face_mismatch),
                ("aspect_not_supported", "aspect", bad_aspect_ratio),
                ("chain_forward_ref", "chain_from", bad_chain_forward_ref),
                ("combinations_unlisted", "combinations", bad_combinations_unlisted),
                ("combinations_uninterpretable", "combinations", bad_combinations_uninterpretable),
                ("missing_required_param", "mystery_token", bad_missing_required_param),
                ("r2v_no_image_param", "image_param", bad_r2v_no_image_param),
            ]
        )

        for label, expected_substr, mutator in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                run_py("new_film.py", str(film), "--title", "Harbor")
                b = copy.deepcopy(sample_bible())
                s = copy.deepcopy(sample_shots())
                m = build_models_doc()
                script = SAMPLE_SCRIPT
                mutator(b, s, m)
                if label == "wps_over_2_5":
                    script = NO_DIALOGUE_SCRIPT + "Mara: One two three four five six seven eight nine ten eleven twelve.\n"
                write_project_fixtures(film, b, s, script, models_doc=m)
                res = run_py("compile_film.py", str(film))
                self.assertNotEqual(res.returncode, 0, f"expected {label} to fail compilation")
                self.assertIn(
                    expected_substr,
                    res.stderr.lower(),
                    f"case {label} failed for wrong reason: {res.stderr}",
                )
                if label == "i2v_without_first_frame":
                    self.assertEqual(res.stderr.count("COMPILE ERROR"), 1, res.stderr)
                    self.assertIn(
                        "COMPILE ERROR: shot 'ka02' mode 'i2v' requires first_frame support on model 'seedance-2.5-3'",
                        res.stderr,
                    )

    def test_clip_check_and_review_board(self) -> None:
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            self.skipTest("ffmpeg not found")

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor <Night>", "--aspect", "16:9").returncode,
                0,
            )
            write_project_fixtures(film, sample_bible(), sample_shots())

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertFalse((film / "build" / "run.sh").exists())
            self.assertFalse((film / "build" / "movie.toml").exists())

            # Synthesize ka01.mp4 (passing 16:9 clip) and ka02.mp4 (failing 9:16 clip)
            clip_ok = film / "clips" / "ka01.mp4"
            clip_bad = film / "clips" / "ka02.mp4"
            for out_path, size in ((clip_ok, "320x180"), (clip_bad, "180x320")):
                ff = subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-loglevel",
                        "error",
                        "-f",
                        "lavfi",
                        "-i",
                        f"testsrc2=size={size}:rate=24:duration=2",
                        "-f",
                        "lavfi",
                        "-i",
                        "sine=frequency=440:duration=2",
                        "-c:v",
                        "libx264",
                        "-pix_fmt",
                        "yuv420p",
                        "-c:a",
                        "aac",
                        str(out_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                self.assertEqual(ff.returncode, 0, ff.stderr)

            # Run clip_check.py without --aspect so it reads aspect from schema 2 production.json
            cc = run_py("clip_check.py", str(film / "clips"))
            self.assertEqual(cc.returncode, 1, cc.stderr)
            self.assertTrue((film / "clips" / "ka01_1fps.png").is_file())
            self.assertTrue((film / "clips" / "ka02_1fps.png").is_file())
            self.assertTrue((film / "clips" / "clip_check.json").is_file())

            (film / "qa" / "verdicts.json").write_text(
                json.dumps({"ka01": {"status": "PASS", "defects": [], "transcript": "You came before the tide turned."}}),
                encoding="utf-8",
            )
            rev = run_py("build_review.py", str(film), "--json")
            self.assertEqual(rev.returncode, 0, rev.stderr)
            html_text = (film / "review" / "index.html").read_text(encoding="utf-8")

            self.assertIn("Harbor &lt;Night&gt;", html_text)
            self.assertIn("../clips/ka01_1fps.png", html_text)
            self.assertIn("../clips/ka02_1fps.png", html_text)
            self.assertIn("320x180", html_text)
            self.assertIn("180x320", html_text)
            self.assertIn("aspect_ok=true", html_text)
            self.assertIn("aspect_ok=false", html_text)
            self.assertIn("av_duration_delta_s=", html_text)
            self.assertIn("black=0", html_text)
            self.assertIn("freeze=0", html_text)
            self.assertIn("pass=true", html_text)
            self.assertIn("pass=false", html_text)
            self.assertIn("duration_s=2.00", html_text)

            # No legacy motion, face, or sync wording anywhere in the review board HTML
            lower_html = html_text.lower()
            for forbidden in ("frame_median", "motion", "face", "sync"):
                self.assertNotIn(forbidden, lower_html, f"unexpected legacy wording {forbidden!r} in review HTML")

    def test_build_review_url_encodes_strip_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            shots = {
                "scenes": [{"scene_id": "sc01", "location": "workshop", "axis_owner": "Mara"}],
                "shots": [
                    {
                        "id": "ka01",
                        "scene_id": "sc01",
                        "setup": "A_WIDE",
                        "mode": "r2v",
                        "duration": 4,
                        "dialogue": [],
                    },
                    {
                        "id": "ka 02",
                        "scene_id": "sc01",
                        "setup": "A_WIDE",
                        "mode": "r2v",
                        "duration": 4,
                        "dialogue": [],
                    },
                ],
            }
            (film / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")

            # Strip path in a subdirectory with space and '#', plus fallback stem with space
            sub_dir = film / "clips" / "sub dir"
            sub_dir.mkdir(parents=True, exist_ok=True)
            (sub_dir / "ka01 take 1#2_1fps.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            (film / "clips" / "ka 02_1fps.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            (film / "clips" / "clip_check.json").write_text(
                json.dumps(
                    {
                        "clips": {
                            "ka01": {
                                "has_video": True,
                                "has_audio": False,
                                "duration_s": 4.0,
                                "width": 320,
                                "height": 180,
                                "aspect_ok": True,
                                "av_duration_delta_s": None,
                                "black_segments": [],
                                "freeze_segments": [],
                                "strip_path": "sub dir/ka01 take 1#2_1fps.png",
                                "pass": True,
                            }
                        }
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

            rev = run_py("build_review.py", str(film), "--json")
            self.assertEqual(rev.returncode, 0, rev.stderr)
            html_text = (film / "review" / "index.html").read_text(encoding="utf-8")
            self.assertIn('src="../clips/sub%20dir/ka01%20take%201%232_1fps.png"', html_text)
            self.assertIn('src="../clips/ka%2002_1fps.png"', html_text)
            self.assertNotIn('src="../clips/sub dir/', html_text)
            self.assertNotIn('src="../clips/ka 02_1fps.png"', html_text)
            self.assertEqual(
                build_review._format_strip_src("sub dir/ka01 take 1#2&x_1fps.png"),
                "../clips/sub%20dir/ka01%20take%201%232%26x_1fps.png",
            )

    def test_compile_film_requests_json_modes_and_depends_on(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue")
            shots = sample_shots()
            shots["shots"].append(
                {
                    "id": "ka03",
                    "scene_id": "sc01",
                    "setup": "C_CU_MARA",
                    "lighting_state": "dawn_cool",
                    "mode": "chain",
                    "chain_from": "ka02",
                    "duration": 5,
                    "camera_move": "locked_still",
                    "move_motivation": "",
                    "primary_subject": "Mara",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "Mara's hands resting flat on the oak bench",
                    "action": "Mara exhales slowly and turns her gaze toward the rain-streaked window",
                    "dialogue": [],
                }
            )
            shots["shots"].append(
                {
                    "id": "ka04",
                    "scene_id": "sc01",
                    "setup": "A_WIDE",
                    "lighting_state": "dawn_cool",
                    "mode": "i2v",
                    "initial_frame": "plates/workshop_wide.png",
                    "duration": 4,
                    "camera_move": "locked_still",
                    "move_motivation": "",
                    "primary_subject": "",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "empty oak workbench lit by pale blue dawn fill",
                    "action": "raindrops slide steadily down the tall window glass",
                    "dialogue": [],
                }
            )
            shots["shots"].append(
                {
                    "id": "ka05",
                    "scene_id": "sc01",
                    "setup": "A_WIDE",
                    "lighting_state": "dawn_cool",
                    "mode": "t2v",
                    "duration": 4,
                    "camera_move": "locked_still",
                    "move_motivation": "",
                    "primary_subject": "",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "quiet harbor mist visible beyond the workshop window",
                    "action": "pale harbor mist drifts across the distant stone breakwater",
                    "dialogue": [],
                }
            )
            write_project_fixtures(film, shots=shots)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout)
            req_path = film / "build" / "requests.json"
            self.assertTrue(req_path.is_file(), "expected build/requests.json to be written")
            req_doc = json.loads(req_path.read_text(encoding="utf-8"))
            self.assertIn("requests", req_doc)
            self.assertIn("rebill_ids", req_doc)
            self.assertNotIn("http://", req_path.read_text(encoding="utf-8"))
            self.assertNotIn("https://", req_path.read_text(encoding="utf-8"))

            reqs_by_id = {r["id"]: r for r in req_doc["requests"]}
            self.assertEqual(
                [r["id"] for r in req_doc["requests"]],
                ["ka01", "ka02_start", "ka02", "ka03", "ka04", "ka05"],
            )
            self.assertEqual(out["rebill_count"], 6)
            self.assertEqual(out["rebill_ids"], ["ka01", "ka02_start", "ka02", "ka03", "ka04", "ka05"])
            self.assertEqual(req_doc["rebill_ids"], out["rebill_ids"])

            # ka01: r2v video request
            r1 = reqs_by_id["ka01"]
            self.assertEqual(r1["kind"], "video")
            self.assertEqual(r1["model"], "seedance-2.5-3")
            self.assertEqual(r1["server_id"], "sv18")
            self.assertTrue(r1["strict"])
            self.assertEqual(r1["params"]["duration"], "8")
            self.assertIsInstance(r1["params"]["duration"], str)
            self.assertEqual(r1["params"]["aspect_ratio"], "16:9")
            self.assertEqual(r1["params"]["image_mode"], "reference")
            self.assertIs(r1["params"]["audio"], True)
            self.assertEqual(r1["image_param"], "image_urls")
            self.assertEqual(
                [rf["path"] for rf in r1["reference_files"]],
                ["plates/cast_turnaround_01.png", "plates/workshop_wide.png", "plates/prop_chronometer.png"],
            )
            self.assertTrue(all(isinstance(rf["sha256"], str) and len(rf["sha256"]) == 64 for rf in r1["reference_files"]))
            self.assertIsNone(r1["start_frame"])
            self.assertEqual(r1["depends_on"], [])

            # ka02_start: composited_i2v image start-frame request
            r2s = reqs_by_id["ka02_start"]
            self.assertEqual(r2s["kind"], "image")
            self.assertEqual(r2s["model"], "nano-banana-2.1")
            self.assertEqual(r2s["server_id"], "sv3")
            self.assertTrue(r2s["strict"])
            self.assertEqual(r2s["image_param"], "reference_image_urls")
            self.assertEqual(
                [rf["path"] for rf in r2s["reference_files"]],
                ["plates/cast_turnaround_01.png", "plates/workshop_rev.png", "plates/prop_chronometer.png"],
            )
            self.assertIsNone(r2s["start_frame"])
            self.assertEqual(r2s["depends_on"], [])

            # ka02: composited_i2v video request
            r2 = reqs_by_id["ka02"]
            self.assertEqual(r2["kind"], "video")
            self.assertEqual(r2["params"]["duration"], "6")
            self.assertEqual(r2["params"]["image_mode"], "first_frame")
            self.assertNotEqual(r2["params"]["prompt"], r2s["params"]["prompt"])
            self.assertIn("Start state:", r2s["params"]["prompt"])
            self.assertIn("Action:", r2["params"]["prompt"])
            self.assertEqual(r2["image_param"], "image_urls")
            self.assertEqual(r2["reference_files"], [])
            self.assertEqual(r2["start_frame"], {"path": "plates/ka02_start.png", "source": "request:ka02_start"})
            self.assertEqual(r2["depends_on"], ["ka02_start"])

            # ka03: chain video request
            r3 = reqs_by_id["ka03"]
            self.assertEqual(r3["kind"], "video")
            self.assertEqual(r3["params"]["duration"], "5")
            self.assertEqual(r3["params"]["image_mode"], "first_frame")
            self.assertEqual(r3["reference_files"], [])
            self.assertEqual(
                r3["start_frame"],
                {"path": "plates/ka03_start.png", "source": "clip_last_frame:clips/ka02.mp4"},
            )
            self.assertEqual(r3["depends_on"], ["ka02"])

            # ka04: i2v video request
            r4 = reqs_by_id["ka04"]
            self.assertEqual(r4["kind"], "video")
            self.assertEqual(r4["params"]["image_mode"], "first_frame")
            self.assertEqual(r4["image_param"], "image_urls")
            self.assertEqual(r4["reference_files"], [])
            self.assertEqual(r4["start_frame"]["path"], "plates/workshop_wide.png")
            self.assertEqual(r4["depends_on"], [])

            # ka05: t2v video request
            r5 = reqs_by_id["ka05"]
            self.assertEqual(r5["kind"], "video")
            self.assertNotIn("image_mode", r5["params"])
            self.assertIsNone(r5["image_param"])
            self.assertEqual(r5["reference_files"], [])
            self.assertIsNone(r5["start_frame"])
            self.assertEqual(r5["depends_on"], [])

    def test_compile_film_voiceover_post_voice_requests_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post")
            shots = sample_shots()
            script = SAMPLE_SCRIPT + "Visitor: The harbor closes at midnight.\n"
            shots["shots"][0]["dialogue"].append(
                {
                    "speaker": "Visitor",
                    "delivery": "low, steady",
                    "words": "The harbor closes at midnight.",
                }
            )
            write_project_fixtures(film, shots=shots, script=script)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            reqs_by_id = {r["id"]: r for r in req_doc["requests"]}

            # Video audio param must be False when audio_mode != native_dialogue
            self.assertIs(reqs_by_id["ka01"]["params"]["audio"], False)
            self.assertIs(reqs_by_id["ka02"]["params"]["audio"], False)

            # 01-based voice requests emitted for each dialogue line
            self.assertIn("ka01-vo01", reqs_by_id)
            self.assertIn("ka01-vo02", reqs_by_id)
            vo1 = reqs_by_id["ka01-vo01"]
            vo2 = reqs_by_id["ka01-vo02"]
            self.assertEqual(vo1["kind"], "voice")
            self.assertEqual(vo1["model"], "tts")
            self.assertEqual(vo1["server_id"], "sv3")
            self.assertTrue(vo1["strict"])
            self.assertEqual(
                vo1["params"],
                {"text": "You came before the tide turned.", "voice": "ICL_en_female_erica"},
            )
            self.assertEqual(
                vo2["params"],
                {"text": "The harbor closes at midnight.", "voice": "ICL_en_male_henry1"},
            )
            self.assertIsNone(vo1["image_param"])
            self.assertEqual(vo1["reference_files"], [])
            self.assertIsNone(vo1["start_frame"])
            self.assertEqual(vo1["depends_on"], [])

        # Missing defaults.voice in voiceover_post -> COMPILE ERROR
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post")
            write_project_fixtures(film, models_doc=build_models_doc(audio_fixture=None))
            bad = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("defaults.voice", bad.stderr)

        # Invalid voice_id in voiceover_post -> COMPILE ERROR
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post")
            b = sample_bible()
            b["cast"]["Mara"]["voice_id"] = "nonexistent_voice_id"
            write_project_fixtures(film, bible=b)
            bad = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("voice_id", bad.stderr)

    def test_compile_film_voice_descriptor_insertion_and_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue")
            shots = sample_shots()
            script = SAMPLE_SCRIPT + "Mara: Keep the lantern steady.\n"
            shots["shots"][1]["dialogue"] = [
                {
                    "speaker": "Mara",
                    "delivery": "quiet",
                    "words": "Keep the lantern steady.",
                }
            ]
            write_project_fixtures(film, shots=shots, script=script)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            desc = sample_bible()["cast"]["Mara"]["voice_descriptor"]
            p1 = (film / "build" / "prompts" / "ka01.txt").read_text(encoding="utf-8")
            p2 = (film / "build" / "prompts" / "ka02.txt").read_text(encoding="utf-8")
            self.assertIn(desc, p1)
            self.assertIn(desc, p2)

            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            reqs_by_id = {r["id"]: r for r in req_doc["requests"]}
            self.assertIn(desc, reqs_by_id["ka01"]["params"]["prompt"])
            self.assertIn(desc, reqs_by_id["ka02"]["params"]["prompt"])

        # Missing voice_descriptor for speaking cast in native_dialogue -> COMPILE ERROR
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue")
            b = sample_bible()
            b["cast"]["Mara"]["voice_descriptor"] = ""
            write_project_fixtures(film, bible=b)
            bad = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("voice_descriptor", bad.stderr)

    def test_compile_film_request_hashes_rebill_and_media_json_invariance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue")
            write_project_fixtures(film)

            plate_cast = film / "plates" / "cast_turnaround_01.png"
            plate_wide = film / "plates" / "workshop_wide.png"
            plate_rev = film / "plates" / "workshop_rev.png"
            plate_prop = film / "plates" / "prop_chronometer.png"
            plate_cast.write_bytes(b"cast-v1")
            plate_wide.write_bytes(b"wide-v1")
            plate_rev.write_bytes(b"rev-v1")
            plate_prop.write_bytes(b"prop-v1")

            # Check-only does not write build outputs or update production.json
            chk = run_py("compile_film.py", str(film), "--check-only", "--json")
            self.assertEqual(chk.returncode, 0, chk.stderr)
            self.assertEqual(json.loads(chk.stdout)["rebill_count"], 3)
            self.assertFalse((film / "build" / "requests.json").exists())

            # First full compile -> 3 rebills (ka01, ka02_start, ka02)
            res1 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res1.returncode, 0, res1.stderr)
            out1 = json.loads(res1.stdout)
            self.assertEqual(out1["rebill_count"], 3)
            self.assertEqual(out1["rebill_ids"], ["ka01", "ka02_start", "ka02"])
            hashes1 = {
                r["id"]: r["hash"]
                for r in json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"]
            }

            # Verify reference sha256 values are populated when files exist
            req_doc1 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            r1 = {r["id"]: r for r in req_doc1["requests"]}["ka01"]
            self.assertTrue(all(isinstance(rf["sha256"], str) and len(rf["sha256"]) == 64 for rf in r1["reference_files"]))

            # Adding or changing URLs in media.json must NOT change any request hash
            (film / "media.json").write_text(
                json.dumps({"entries": {"abc": {"url": "https://cdn.nov.ai.vn/upload-1.png"}}}),
                encoding="utf-8",
            )
            res2 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res2.returncode, 0, res2.stderr)
            out2 = json.loads(res2.stdout)
            self.assertEqual(out2["rebill_count"], 0)
            self.assertEqual(out2["rebill_ids"], [])
            hashes2 = {
                r["id"]: r["hash"]
                for r in json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"]
            }
            self.assertEqual(hashes1, hashes2)

            (film / "media.json").write_text(
                json.dumps({"entries": {"abc": {"url": "https://cdn.nov.ai.vn/upload-2-expired-reupload.png"}}}),
                encoding="utf-8",
            )
            res3 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(json.loads(res3.stdout)["rebill_count"], 0)
            hashes3 = {
                r["id"]: r["hash"]
                for r in json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"]
            }
            self.assertEqual(hashes1, hashes3)

            # Changing bytes of workshop_rev.png (used only by ka02_start) rebills ka02_start and dependent ka02
            plate_rev.write_bytes(b"rev-v2-changed-bytes")
            res4 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res4.returncode, 0, res4.stderr)
            out4 = json.loads(res4.stdout)
            self.assertEqual(out4["rebill_count"], 2)
            self.assertEqual(out4["rebill_ids"], ["ka02_start", "ka02"])
            hashes4 = {
                r["id"]: r["hash"]
                for r in json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"]
            }
            self.assertEqual(hashes4["ka01"], hashes1["ka01"])
            self.assertNotEqual(hashes4["ka02_start"], hashes1["ka02_start"])
            self.assertNotEqual(hashes4["ka02"], hashes1["ka02"])

            # Editing only ka01 action -> 1 rebill (ka01)
            shots = sample_shots()
            shots["shots"][0]["action"] = "Mara sets her brass loupe down carefully and looks toward the Visitor"
            (film / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")
            res5 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res5.returncode, 0, res5.stderr)
            out5 = json.loads(res5.stdout)
            self.assertEqual(out5["rebill_count"], 1)
            self.assertEqual(out5["rebill_ids"], ["ka01"])

    def test_compile_film_integer_duration_type_preserved_in_requests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["models"]["num-dur-video"] = {
                "model": "num-dur-video",
                "server_id": "sv9",
                "version_hash": "h1",
                "raw": {
                    "id": "num-dur-video",
                    "server_id": "sv9",
                    "output": "video",
                    "params": [
                        {"name": "prompt", "type": "string", "required": True},
                        {"name": "seconds", "type": "integer", "required": True, "min": 4, "max": 10},
                        {"name": "aspect_ratio", "type": "enum", "required": True, "options": [{"value": "16:9"}]},
                        {
                            "name": "image_urls",
                            "type": "file_url",
                            "file_type": "image",
                            "required": False,
                            "multiple": True,
                            "max_files": 5,
                        },
                    ],
                },
            }
            shots = sample_shots()
            shots["shots"] = [shots["shots"][0]]
            shots["shots"][0]["model"] = "num-dur-video"
            write_project_fixtures(film, shots=shots, models_doc=models_doc)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            r1 = req_doc["requests"][0]
            self.assertEqual(r1["params"]["seconds"], 8)
            self.assertIs(type(r1["params"]["seconds"]), int)
            self.assertNotIn("duration", r1["params"])
            self.assertNotIn("audio", r1["params"])
            self.assertNotIn("image_mode", r1["params"])

            # Valid combinations matching (duration, resolution) should pass
            models_doc2 = build_models_doc()
            models_doc2["models"]["seedance-2.5-3"]["raw"]["combinations"] = [
                {"duration": "8", "resolution": "480p"},
                {"duration": "6", "resolution": "480p"},
            ]
            write_project_fixtures(film, shots=sample_shots(), models_doc=models_doc2)
            res_combo = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res_combo.returncode, 0, res_combo.stderr)

    def test_compile_film_defaulted_params_reported_and_only_if_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            write_project_fixtures(film)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout)
            self.assertIn("defaulted_params", out)
            self.assertEqual(
                out["defaulted_params"],
                [
                    {"id": "ka01", "param": "resolution", "value": "480p"},
                    {"id": "ka02", "param": "resolution", "value": "480p"},
                ],
            )

            # Explicit resolution on ka01 removes it from defaulted_params
            shots = sample_shots()
            shots["shots"][0]["resolution"] = "720p"
            write_project_fixtures(film, shots=shots)
            res2 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res2.returncode, 0, res2.stderr)
            out2 = json.loads(res2.stdout)
            self.assertEqual(
                out2["defaulted_params"],
                [{"id": "ka02", "param": "resolution", "value": "480p"}],
            )

        # Required param with only_if must NOT be filled from schema default
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["models"]["seedance-2.5-3"]["raw"]["params"].append(
                {
                    "name": "conditional_mode",
                    "type": "enum",
                    "required": True,
                    "default": "fast",
                    "only_if": {"resolution": "720p"},
                    "options": [{"value": "fast", "label": "Fast"}],
                }
            )
            write_project_fixtures(film, models_doc=models_doc)
            bad = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad.returncode, 0, "expected unset required param with only_if to fail")
            self.assertIn("COMPILE ERROR", bad.stderr)
            self.assertIn("conditional_mode", bad.stderr)
            self.assertIn("only_if", bad.stderr)

    def test_compile_film_audio_mode_validation(self) -> None:
        # Invalid audio_mode with dialogue -> COMPILE ERROR
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            prod["audio_mode"] = "dubbed"
            (film / "production.json").write_text(json.dumps(prod, indent=2), encoding="utf-8")
            write_project_fixtures(film)

            bad = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad.returncode, 0, "expected invalid audio_mode to fail")
            self.assertIn("COMPILE ERROR", bad.stderr)
            self.assertIn("audio_mode", bad.stderr)
            self.assertIn("dubbed", bad.stderr)

        # Invalid audio_mode even when no shot has dialogue -> COMPILE ERROR
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            prod["audio_mode"] = "unknown_audio"
            (film / "production.json").write_text(json.dumps(prod, indent=2), encoding="utf-8")
            shots = sample_shots()
            shots["shots"][0]["dialogue"] = []
            write_project_fixtures(film, shots=shots)

            bad_silent = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad_silent.returncode, 0)
            self.assertIn("COMPILE ERROR", bad_silent.stderr)
            self.assertIn("audio_mode", bad_silent.stderr)

        # silent_strip is valid and disables native video audio without emitting voice requests
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "silent_strip")
            shots = sample_shots()
            shots["shots"][0]["dialogue"] = []
            write_project_fixtures(film, shots=shots)

            ok = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            self.assertFalse(any(r["kind"] == "voice" for r in req_doc["requests"]))
            self.assertIs(req_doc["requests"][0]["params"]["audio"], False)

    def test_compile_film_i2v_start_frame_file_source_and_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            shots = sample_shots()
            shots["shots"] = [
                {
                    "id": "ka01",
                    "scene_id": "sc01",
                    "setup": "A_WIDE",
                    "lighting_state": "dawn_cool",
                    "mode": "i2v",
                    "initial_frame": "plates/workshop_wide.png",
                    "duration": 4,
                    "camera_move": "locked_still",
                    "move_motivation": "",
                    "primary_subject": "",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "empty oak workbench lit by pale blue dawn fill",
                    "action": "raindrops slide steadily down the tall window glass",
                    "dialogue": [],
                }
            ]
            write_project_fixtures(film, shots=shots, script=NO_DIALOGUE_SCRIPT)

            # Fixture placeholder bytes -> source "file" with placeholder sha256
            res1 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res1.returncode, 0, res1.stderr)
            req1 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"][0]
            self.assertEqual(
                req1["start_frame"],
                {
                    "path": "plates/workshop_wide.png",
                    "source": "file",
                    "sha256": hashlib.sha256(b"placeholder:plates/workshop_wide.png").hexdigest(),
                },
            )

            # File exists -> source "file" with content sha256
            frame_path = film / "plates" / "workshop_wide.png"
            v1_bytes = b"i2v-start-frame-v1"
            frame_path.write_bytes(v1_bytes)
            res2 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res2.returncode, 0, res2.stderr)
            req2 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"][0]
            self.assertEqual(
                req2["start_frame"],
                {
                    "path": "plates/workshop_wide.png",
                    "source": "file",
                    "sha256": hashlib.sha256(v1_bytes).hexdigest(),
                },
            )
            self.assertNotEqual(req2["hash"], req1["hash"])

            # Mutating file bytes updates sha256 and triggers rebill
            v2_bytes = b"i2v-start-frame-v2"
            frame_path.write_bytes(v2_bytes)
            res3 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res3.returncode, 0, res3.stderr)
            out3 = json.loads(res3.stdout)
            req3 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"][0]
            self.assertEqual(req3["start_frame"]["sha256"], hashlib.sha256(v2_bytes).hexdigest())
            self.assertNotEqual(req3["hash"], req2["hash"])
            self.assertEqual(out3["rebill_ids"], ["ka01"])

    def test_compile_film_numeric_duration_range_cap(self) -> None:
        base_raw = {
            "id": "range-video",
            "server_id": "sv9",
            "output": "video",
            "params": [
                {"name": "prompt", "type": "string", "required": True},
                {"name": "seconds", "type": "integer", "required": True, "min": 1, "max": 1000},
                {"name": "aspect_ratio", "type": "enum", "required": True, "options": [{"value": "16:9"}]},
            ],
        }
        c_ok = compile_film.normalize_model_constraints(base_raw)
        self.assertEqual(len(c_ok["durations"]), 1000)
        self.assertEqual(c_ok["durations"][0], 1)
        self.assertEqual(c_ok["durations"][-1], 1000)
        self.assertEqual(c_ok["duration_param"], "seconds")

        over_raw = copy.deepcopy(base_raw)
        over_raw["params"][1]["max"] = 1001
        c_over = compile_film.normalize_model_constraints(over_raw)
        self.assertEqual(c_over["durations"], [])
        self.assertIsNone(c_over["duration_param"])

        # End-to-end compile fails closed with COMPILE ERROR when range exceeds 1000
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["models"]["range-video"] = {
                "model": "range-video",
                "server_id": "sv9",
                "version_hash": "h1",
                "raw": over_raw,
            }
            models_doc["defaults"]["video"] = "range-video"
            write_project_fixtures(film, models_doc=models_doc)

            bad = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad.returncode, 0, "expected duration range > 1000 to fail closed")
            self.assertIn("COMPILE ERROR", bad.stderr)
            self.assertIn("range-video", bad.stderr)
            self.assertIn("duration", bad.stderr.lower())

    def test_compile_film_models_entry_raw_mismatch(self) -> None:
        # entry["model"] != raw["id"] -> COMPILE ERROR naming both values
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["models"]["seedance-2.5-3"]["model"] = "seedance-wrong-alias"
            write_project_fixtures(film, models_doc=models_doc)

            bad_model = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad_model.returncode, 0, "expected entry.model != raw.id to fail")
            self.assertIn("COMPILE ERROR", bad_model.stderr)
            self.assertIn("seedance-wrong-alias", bad_model.stderr)
            self.assertIn("seedance-2.5-3", bad_model.stderr)

        # entry["server_id"] != raw["server_id"] -> COMPILE ERROR naming both values
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            models_doc = build_models_doc()
            models_doc["models"]["seedance-2.5-3"]["server_id"] = "sv99"
            write_project_fixtures(film, models_doc=models_doc)

            bad_server = run_py("compile_film.py", str(film))
            self.assertNotEqual(bad_server.returncode, 0, "expected entry.server_id != raw.server_id to fail")
            self.assertIn("COMPILE ERROR", bad_server.stderr)
            self.assertIn("sv99", bad_server.stderr)
            self.assertIn("sv18", bad_server.stderr)

    def test_media_index_add_get_invalidate_and_security(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            film = tmp_path / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)

            plate = film / "plates" / "anchor.png"
            v1_bytes = b"anchor-image-v1"
            plate.write_bytes(v1_bytes)
            sha_v1 = hashlib.sha256(v1_bytes).hexdigest()

            # Cache miss on unindexed file exits 3 with a message
            miss0 = run_py("media_index.py", "get", str(film), "--path", "plates/anchor.png")
            self.assertEqual(miss0.returncode, 3, miss0.stderr)
            self.assertTrue((miss0.stderr or miss0.stdout).strip())

            # Non-https URLs rejected and write nothing
            for bad_url in (
                "http://cdn.nov.ai.vn/anchor.png",
                "file:///tmp/anchor.png",
                "ftp://cdn.nov.ai.vn/anchor.png",
                "https://",
                "not-a-url",
            ):
                bad_add = run_py("media_index.py", "add", str(film), "--path", "plates/anchor.png", "--url", bad_url)
                self.assertNotEqual(bad_add.returncode, 0, f"expected non-https url {bad_url!r} rejected")
            self.assertFalse((film / "media.json").exists())

            # Path escape rejection: absolute path, .. traversal, and symlink leaving film dir
            outside = tmp_path / "outside.png"
            outside.write_bytes(b"secret")
            symlink_escape = film / "plates" / "escape_link.png"
            symlink_escape.symlink_to(outside)

            for bad_path in (str(outside), "../outside.png", "plates/../../outside.png", "plates/escape_link.png"):
                for sub_args in (
                    ("add", str(film), "--path", bad_path, "--url", "https://cdn.nov.ai.vn/x.png"),
                    ("get", str(film), "--path", bad_path),
                    ("invalidate", str(film), "--path", bad_path),
                ):
                    esc = run_py("media_index.py", *sub_args)
                    self.assertNotEqual(esc.returncode, 0, f"expected escape rejected for {sub_args}")
                    self.assertNotEqual(esc.returncode, 3, f"escape must fail with error, not cache miss 3: {sub_args}")

            # Valid add stores expected media.json structure keyed by content sha256
            url_v1 = "https://cdn.nov.ai.vn/uploads/anchor-v1.png"
            add1 = run_py("media_index.py", "add", str(film), "--path", "plates/anchor.png", "--url", url_v1, "--json")
            self.assertEqual(add1.returncode, 0, add1.stderr)
            media_doc = json.loads((film / "media.json").read_text(encoding="utf-8"))
            self.assertIn("files", media_doc)
            self.assertIn(sha_v1, media_doc["files"])
            entry1 = media_doc["files"][sha_v1]
            self.assertEqual(entry1["path"], "plates/anchor.png")
            self.assertEqual(entry1["url"], url_v1)
            self.assertIsInstance(entry1["uploaded_at"], str)
            self.assertTrue(entry1["uploaded_at"])

            # get hits and returns URL (plain and --json)
            get1 = run_py("media_index.py", "get", str(film), "--path", "plates/anchor.png")
            self.assertEqual(get1.returncode, 0, get1.stderr)
            self.assertEqual(get1.stdout.strip(), url_v1)
            get1_json = run_py("media_index.py", "get", str(film), "--path", "plates/anchor.png", "--json")
            self.assertEqual(get1_json.returncode, 0, get1_json.stderr)
            self.assertEqual(json.loads(get1_json.stdout)["url"], url_v1)
            self.assertEqual(json.loads(get1_json.stdout)["sha256"], sha_v1)

            # Changing file content changes sha256 -> get exits 3
            v2_bytes = b"anchor-image-v2-modified"
            plate.write_bytes(v2_bytes)
            sha_v2 = hashlib.sha256(v2_bytes).hexdigest()
            miss_changed = run_py("media_index.py", "get", str(film), "--path", "plates/anchor.png")
            self.assertEqual(miss_changed.returncode, 3, miss_changed.stderr)
            self.assertTrue((miss_changed.stderr or miss_changed.stdout).strip())

            # Re-add modified file, verify hit, then invalidate -> get exits 3
            url_v2 = "https://cdn.nov.ai.vn/uploads/anchor-v2.png"
            self.assertEqual(
                run_py("media_index.py", "add", str(film), "--path", "plates/anchor.png", "--url", url_v2).returncode,
                0,
            )
            get2 = run_py("media_index.py", "get", str(film), "--path", "plates/anchor.png")
            self.assertEqual(get2.returncode, 0, get2.stderr)
            self.assertEqual(get2.stdout.strip(), url_v2)

            inv = run_py("media_index.py", "invalidate", str(film), "--path", "plates/anchor.png", "--json")
            self.assertEqual(inv.returncode, 0, inv.stderr)
            media_after = json.loads((film / "media.json").read_text(encoding="utf-8"))
            self.assertNotIn(sha_v2, media_after["files"])
            self.assertNotIn(sha_v1, media_after["files"])
            miss_after_inv = run_py("media_index.py", "get", str(film), "--path", "plates/anchor.png")
            self.assertEqual(miss_after_inv.returncode, 3)

            # Schema version refusal on media_index.py
            for bad_prod in ({"title": "Old"}, {"schema_version": 1, "title": "Old"}):
                legacy = tmp_path / f"legacy-{bad_prod.get('schema_version', 'none')}"
                (legacy / "plates").mkdir(parents=True)
                (legacy / "production.json").write_text(json.dumps(bad_prod), encoding="utf-8")
                (legacy / "plates" / "a.png").write_bytes(b"img")
                for sub_args in (
                    ("add", str(legacy), "--path", "plates/a.png", "--url", "https://cdn.nov.ai.vn/a.png"),
                    ("get", str(legacy), "--path", "plates/a.png"),
                    ("invalidate", str(legacy), "--path", "plates/a.png"),
                ):
                    ref = run_py("media_index.py", *sub_args)
                    self.assertNotEqual(ref.returncode, 0)
                    self.assertIn("schema_version", ref.stderr)

    def test_build_review_vnd_display_and_schema_refusal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor VND", "--max-vnd", "120000").returncode,
                0,
            )
            write_project_fixtures(film)
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    "ef" * 32,
                    "--quoted-vnd",
                    "45000",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-create",
                    str(film),
                    "--id",
                    "ka01",
                    "--cost-vnd",
                    "45000",
                    "--generation-id",
                    "gen-rev",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-result",
                    str(film),
                    "--id",
                    "ka01",
                    "--state",
                    "succeeded",
                ).returncode,
                0,
            )

            rev = run_py("build_review.py", str(film), "--json")
            self.assertEqual(rev.returncode, 0, rev.stderr)
            html_text = (film / "review" / "index.html").read_text(encoding="utf-8")
            self.assertIn("45000", html_text)
            self.assertIn("120000", html_text)
            self.assertIn("VND", html_text)
            self.assertNotIn("Host Lane", html_text)
            self.assertNotIn("credit", html_text.lower())

            # Gated film without ceiling displays spent VND without credit or lane wording
            film_open = Path(tmp) / "harbor-open"
            self.assertEqual(run_py("new_film.py", str(film_open), "--title", "Open Film").returncode, 0)
            rev_open = run_py("build_review.py", str(film_open))
            self.assertEqual(rev_open.returncode, 0, rev_open.stderr)
            html_open = (film_open / "review" / "index.html").read_text(encoding="utf-8")
            self.assertIn("0 VND", html_open)
            self.assertNotIn("Host Lane", html_open)
            self.assertNotIn("credit", html_open.lower())

            # Schema version refusal on build_review.py
            for bad_prod in ({"title": "Old"}, {"schema_version": 1, "title": "Old"}):
                legacy = Path(tmp) / f"legacy-rev-{bad_prod.get('schema_version', 'none')}"
                legacy.mkdir(parents=True)
                (legacy / "production.json").write_text(json.dumps(bad_prod), encoding="utf-8")
                ref = run_py("build_review.py", str(legacy))
                self.assertNotEqual(ref.returncode, 0)
                self.assertIn("schema_version", ref.stderr)

    @unittest.skipIf(os.name == "nt", "POSIX file mode bits and umask")
    def test_atomic_writes_preserve_mode_or_apply_umask(self) -> None:
        def run_with_umask(umask_val: int, script: str, *args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, str(SCRIPTS / script), *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                umask=umask_val,
            )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # 1. new_film.py creates production.json with 0o644 & ~umask (not 0o600)
            for umask_val, expected_mode in ((0o022, 0o644), (0o027, 0o640)):
                film = tmp_path / f"film-{umask_val:03o}"
                res = run_with_umask(umask_val, "new_film.py", str(film), "--title", "Harbor")
                self.assertEqual(res.returncode, 0, res.stderr)
                actual = stat.S_IMODE((film / "production.json").stat().st_mode)
                self.assertEqual(actual, expected_mode, f"new_film umask {oct(umask_val)} gave {oct(actual)}")

            # 2. new_film.write_json_atomic preserves existing file mode
            custom_json = tmp_path / "custom.json"
            custom_json.write_text("{}\n", encoding="utf-8")
            os.chmod(custom_json, 0o640)
            new_film.write_json_atomic(custom_json, {"ok": True})
            self.assertEqual(stat.S_IMODE(custom_json.stat().st_mode), 0o640)

            # 3. gate_state.py save_prod preserves existing mode and uses 0o644 & ~umask for new files
            film_gs = tmp_path / "film-gs"
            self.assertEqual(
                run_with_umask(0o022, "new_film.py", str(film_gs), "--title", "Harbor", "--max-vnd", "50000").returncode,
                0,
            )
            prod_path = film_gs / "production.json"
            os.chmod(prod_path, 0o640)
            ce = run_with_umask(0o022, "gate_state.py", "confirm-estimate", str(film_gs), "--total-vnd", "25000")
            self.assertEqual(ce.returncode, 0, ce.stderr)
            self.assertEqual(stat.S_IMODE(prod_path.stat().st_mode), 0o640)

            os.chmod(prod_path, 0o664)
            ls = run_with_umask(
                0o022,
                "gate_state.py",
                "log-submit",
                str(film_gs),
                "--id",
                "ka01",
                "--kind",
                "video",
                "--request-hash",
                "a" * 64,
                "--quoted-vnd",
                "10000",
            )
            self.assertEqual(ls.returncode, 0, ls.stderr)
            self.assertEqual(stat.S_IMODE(prod_path.stat().st_mode), 0o664)

            fresh_prod = tmp_path / "fresh_prod.json"
            old_umask = os.umask(0o027)
            try:
                gate_state.save_prod(fresh_prod, {"schema_version": 2})
            finally:
                os.umask(old_umask)
            self.assertEqual(stat.S_IMODE(fresh_prod.stat().st_mode), 0o640)

            # 4. media_index.py uses 0o644 & ~umask for new media.json and preserves existing mode
            for umask_val, expected_mode in ((0o022, 0o644), (0o027, 0o640)):
                film_mi = tmp_path / f"film-mi-{umask_val:03o}"
                self.assertEqual(run_with_umask(umask_val, "new_film.py", str(film_mi), "--title", "Harbor").returncode, 0)
                plate = film_mi / "plates" / "p.png"
                plate.write_bytes(b"img-bytes")
                add_res = run_with_umask(
                    umask_val,
                    "media_index.py",
                    "add",
                    str(film_mi),
                    "--path",
                    "plates/p.png",
                    "--url",
                    "https://cdn.nov.ai.vn/p.png",
                )
                self.assertEqual(add_res.returncode, 0, add_res.stderr)
                actual = stat.S_IMODE((film_mi / "media.json").stat().st_mode)
                self.assertEqual(actual, expected_mode, f"media_index umask {oct(umask_val)} gave {oct(actual)}")

            film_mi_keep = tmp_path / "film-mi-022"
            media_path = film_mi_keep / "media.json"
            os.chmod(media_path, 0o640)
            plate2 = film_mi_keep / "plates" / "p2.png"
            plate2.write_bytes(b"img-bytes-2")
            add2 = run_with_umask(
                0o022,
                "media_index.py",
                "add",
                str(film_mi_keep),
                "--path",
                "plates/p2.png",
                "--url",
                "https://cdn.nov.ai.vn/p2.png",
            )
            self.assertEqual(add2.returncode, 0, add2.stderr)
            self.assertEqual(stat.S_IMODE(media_path.stat().st_mode), 0o640)

    def test_gate_state_id_stripping_and_whitespace_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "100000").returncode,
                0,
            )
            req_hash = "ab" * 32

            # Leading/trailing whitespace is stripped consistently across log-submit, record-create, record-result
            ls = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "  ka01  ",
                "--kind",
                "video",
                "--request-hash",
                req_hash,
                "--quoted-vnd",
                "10000",
                "--json",
            )
            self.assertEqual(ls.returncode, 0, ls.stderr)
            ls_doc = json.loads(ls.stdout)
            self.assertEqual(ls_doc["id"], "ka01")
            self.assertIn("-ka01-", ls_doc["idempotency_key"])

            rc = run_py(
                "gate_state.py",
                "record-create",
                str(film),
                "--id",
                "\tka01\n",
                "--cost-vnd",
                "10000",
                "--generation-id",
                "gen-strip",
                "--json",
            )
            self.assertEqual(rc.returncode, 0, rc.stderr)
            self.assertEqual(json.loads(rc.stdout)["id"], "ka01")

            rr = run_py(
                "gate_state.py",
                "record-result",
                str(film),
                "--id",
                "  ka01 ",
                "--state",
                "succeeded",
                "--qa-status",
                "pass",
                "--json",
            )
            self.assertEqual(rr.returncode, 0, rr.stderr)
            self.assertEqual(json.loads(rr.stdout)["id"], "ka01")
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertIn("ka01", prod["qa_verdicts"])
            self.assertNotIn("  ka01 ", prod["qa_verdicts"])
            self.assertEqual(prod["rerolls"].get("ka01"), 1)

            # Empty, whitespace-only, or internal-whitespace IDs are rejected in all three subcommands
            before_bytes = (film / "production.json").read_bytes()
            for bad_id in ("", "   ", "\t\n", "ka 01", "ka\t01", "ka\n01", "  ka 01  "):
                for sub_args in (
                    (
                        "log-submit",
                        str(film),
                        "--id",
                        bad_id,
                        "--kind",
                        "video",
                        "--request-hash",
                        req_hash,
                        "--quoted-vnd",
                        "1000",
                    ),
                    (
                        "record-create",
                        str(film),
                        "--id",
                        bad_id,
                        "--cost-vnd",
                        "1000",
                        "--generation-id",
                        "gen-bad",
                    ),
                    (
                        "record-result",
                        str(film),
                        "--id",
                        bad_id,
                        "--state",
                        "failed",
                    ),
                ):
                    rej = run_py("gate_state.py", *sub_args)
                    self.assertEqual(rej.returncode, 2, f"expected rc=2 for {sub_args}, got {rej.returncode}: {rej.stderr}")
                    self.assertEqual(rej.stdout.strip(), "")
                    self.assertIn("--id", rej.stderr)
            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

    def test_gate_state_production_lock_serialization(self) -> None:
        # 1. On POSIX, verify every mutating subcommand blocks on <film>/.production.lock
        #    and holds the exclusive lock across both load_prod and save_prod.
        if os.name != "nt":
            with tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                self.assertEqual(
                    run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "100000").returncode,
                    0,
                )
                write_project_fixtures(film)
                lock_path = film / ".production.lock"
                req_hash = "cd" * 32

                mutating_cmds = [
                    ("approve", str(film), "--gate", "script"),
                    ("confirm-estimate", str(film), "--total-vnd", "60000"),
                    (
                        "log-submit",
                        str(film),
                        "--id",
                        "ka01",
                        "--kind",
                        "video",
                        "--request-hash",
                        req_hash,
                        "--quoted-vnd",
                        "10000",
                    ),
                    (
                        "record-create",
                        str(film),
                        "--id",
                        "ka01",
                        "--cost-vnd",
                        "10000",
                        "--generation-id",
                        "gen-lock",
                    ),
                    (
                        "record-result",
                        str(film),
                        "--id",
                        "ka01",
                        "--state",
                        "succeeded",
                    ),
                ]

                for cmd_args in mutating_cmds:
                    with open(lock_path, "a+b") as lock_fh:
                        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        before_bytes = (film / "production.json").read_bytes()
                        with subprocess.Popen(
                            [sys.executable, str(SCRIPTS / "gate_state.py"), *cmd_args],
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                            encoding="utf-8",
                        ) as proc:
                            try:
                                with self.assertRaises(
                                    subprocess.TimeoutExpired,
                                    msg=f"expected {cmd_args[0]} to block while .production.lock is held",
                                ):
                                    proc.wait(timeout=0.25)
                                self.assertEqual((film / "production.json").read_bytes(), before_bytes)
                            finally:
                                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
                            out, err = proc.communicate(timeout=5)
                            self.assertEqual(proc.returncode, 0, f"{cmd_args[0]} failed after unlock: {err}\n{out}")

                # Verify in-process that lock is held across load_prod and save_prod and released afterwards
                def assert_lock_held() -> None:
                    with open(lock_path, "a+b") as probe_fh:
                        with self.assertRaises(BlockingIOError):
                            fcntl.flock(probe_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

                orig_load = gate_state.load_prod
                orig_save = gate_state.save_prod
                seen: list[str] = []

                def wrapped_load(d: Path) -> tuple[Path, dict]:
                    assert_lock_held()
                    seen.append("load")
                    return orig_load(d)

                def wrapped_save(p: Path, doc: dict) -> None:
                    assert_lock_held()
                    seen.append("save")
                    return orig_save(p, doc)

                with mock.patch.object(gate_state, "load_prod", side_effect=wrapped_load), mock.patch.object(
                    gate_state, "save_prod", side_effect=wrapped_save
                ), contextlib.redirect_stdout(io.StringIO()):
                    rc = gate_state.main(["confirm-estimate", str(film), "--total-vnd", "70000"])
                self.assertEqual(rc, 0)
                self.assertEqual(seen, ["load", "save"])
                # Lock must be released once the subcommand exits
                with open(lock_path, "a+b") as probe_fh:
                    fcntl.flock(probe_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(probe_fh.fileno(), fcntl.LOCK_UN)

                # Verify Windows msvcrt.locking branch (retry on EDEADLK, then unlock on exit)
                lock_calls: list[tuple[int, int]] = []
                attempts = {"count": 0}

                def fake_locking(fd: int, mode: int, nbytes: int) -> None:
                    lock_calls.append((mode, nbytes))
                    if mode == 1 and attempts["count"] == 0:
                        attempts["count"] += 1
                        raise OSError(errno.EDEADLK, "locked")

                fake_msvcrt = SimpleNamespace(LK_LOCK=1, LK_UNLCK=2, locking=fake_locking)
                with mock.patch.object(gate_state.os, "name", "nt"), mock.patch.object(
                    gate_state, "msvcrt", fake_msvcrt, create=True
                ):
                    with gate_state.production_lock(film):
                        pass
                self.assertEqual(lock_calls, [(1, 1), (1, 1), (2, 1)])

        # 2. Concurrent log-submit calls serialize cleanly against the budget ceiling without lost updates
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor-race"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--max-vnd", "30000").returncode,
                0,
            )
            req_hash = "ef" * 32
            procs = [
                subprocess.Popen(
                    [
                        sys.executable,
                        str(SCRIPTS / "gate_state.py"),
                        "log-submit",
                        str(film),
                        "--id",
                        f"ka{idx:02d}",
                        "--kind",
                        "video",
                        "--request-hash",
                        req_hash,
                        "--quoted-vnd",
                        "10000",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                )
                for idx in range(1, 7)
            ]
            results = [(p.communicate(timeout=15), p.returncode) for p in procs]
            ok_count = sum(1 for _, rc in results if rc == 0)
            refused_count = sum(1 for _, rc in results if rc == 45)
            self.assertEqual(ok_count, 3, f"expected exactly 3 approved submits, got {results}")
            self.assertEqual(refused_count, 3, f"expected exactly 3 ceiling refusals, got {results}")
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(len(prod["submits"]), 3)
            self.assertEqual(sum(r["quoted_vnd"] for r in prod["submits"]), 30000)

    def test_media_index_rejects_url_userinfo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            plate = film / "plates" / "anchor.png"
            plate.write_bytes(b"anchor-bytes")

            for bad_url in (
                "https://user:s3cr3t@cdn.nov.ai.vn/anchor.png",
                "https://user@cdn.nov.ai.vn/anchor.png",
                "https://:s3cr3t@cdn.nov.ai.vn/anchor.png",
                "https://user:@cdn.nov.ai.vn/anchor.png",
                "https://@cdn.nov.ai.vn/anchor.png",
                "https://:@cdn.nov.ai.vn/anchor.png",
            ):
                with self.assertRaises(ValueError, msg=f"validate_https_url should reject {bad_url!r}"):
                    media_index.validate_https_url(bad_url)
                res = run_py("media_index.py", "add", str(film), "--path", "plates/anchor.png", "--url", bad_url)
                self.assertNotEqual(res.returncode, 0, f"CLI should reject userinfo url {bad_url!r}")
                self.assertNotIn("s3cr3t", res.stderr)
            self.assertFalse((film / "media.json").exists())

            # Valid https URL with '@' in path (not userinfo) still succeeds
            ok_url = "https://cdn.nov.ai.vn/uploads/@anchor.png"
            self.assertEqual(media_index.validate_https_url(ok_url), ok_url)
            ok = run_py("media_index.py", "add", str(film), "--path", "plates/anchor.png", "--url", ok_url)
            self.assertEqual(ok.returncode, 0, ok.stderr)

    def test_new_film_invalid_existing_production_json_clean_error(self) -> None:
        for raw_text in ("{not valid json", "", '{"schema_version": 2'):
            with self.subTest(raw=raw_text), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "corrupt"
                film.mkdir(parents=True)
                prod_path = film / "production.json"
                prod_path.write_text(raw_text, encoding="utf-8")

                res = run_py("new_film.py", str(film), "--title", "Harbor")
                self.assertNotEqual(res.returncode, 0)
                self.assertEqual(res.stdout, "")
                lines = res.stderr.splitlines()
                self.assertEqual(len(lines), 1, f"expected single error line, got: {res.stderr!r}")
                self.assertTrue(lines[0].startswith("error: "), f"expected 'error: ' prefix, got: {lines[0]!r}")
                self.assertNotIn("Traceback", res.stderr)
                self.assertEqual(prod_path.read_text(encoding="utf-8"), raw_text)
                self.assertFalse((film / "plates").exists())

    def test_compile_film_pending_ids_ledger_and_check_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post").returncode,
                0,
            )
            write_project_fixtures(film)

            # --check-only --json prints pending_ids and pending_count and writes no file
            prod_before = (film / "production.json").read_bytes()
            chk0 = run_py("compile_film.py", str(film), "--check-only", "--json")
            self.assertEqual(chk0.returncode, 0, chk0.stderr)
            chk0_out = json.loads(chk0.stdout)
            expected_all = ["ka01", "ka01-vo01", "ka02_start", "ka02"]
            self.assertEqual(chk0_out.get("pending_ids"), expected_all)
            self.assertEqual(chk0_out.get("pending_count"), 4)
            self.assertFalse((film / "build" / "requests.json").exists())
            self.assertFalse((film / "build" / "model_constraints.json").exists())
            self.assertFalse((film / "build" / "prompts" / "ka01.txt").exists())
            self.assertEqual((film / "production.json").read_bytes(), prod_before)

            # Two compiles with no submits: pending_ids lists every request both times; rebill_ids empty second time
            res1 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res1.returncode, 0, res1.stderr)
            out1 = json.loads(res1.stdout)
            self.assertEqual(out1.get("pending_ids"), expected_all)
            self.assertEqual(out1.get("pending_count"), 4)
            self.assertEqual(out1["rebill_ids"], expected_all)
            req_doc1 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            self.assertEqual(req_doc1.get("pending_ids"), expected_all)
            self.assertEqual(req_doc1.get("pending_count"), 4)
            hashes = {r["id"]: r["hash"] for r in req_doc1["requests"]}

            res2 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res2.returncode, 0, res2.stderr)
            out2 = json.loads(res2.stdout)
            self.assertEqual(out2.get("pending_ids"), expected_all)
            self.assertEqual(out2.get("pending_count"), 4)
            self.assertEqual(out2["rebill_ids"], [])
            req_doc2 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            self.assertEqual(req_doc2.get("pending_ids"), expected_all)
            self.assertEqual(req_doc2.get("pending_count"), 4)

            def submit_and_finish(
                req_id: str,
                kind: str,
                req_hash: str,
                state: str,
                qa_status: str | None = None,
            ) -> None:
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "log-submit",
                        str(film),
                        "--id",
                        req_id,
                        "--kind",
                        kind,
                        "--request-hash",
                        req_hash,
                        "--quoted-vnd",
                        "1000",
                    ).returncode,
                    0,
                )
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "record-create",
                        str(film),
                        "--id",
                        req_id,
                        "--cost-vnd",
                        "1000",
                        "--generation-id",
                        f"gen-{req_id}-{state}",
                    ).returncode,
                    0,
                )
                rr_args = ["gate_state.py", "record-result", str(film), "--id", req_id, "--state", state]
                if qa_status is not None:
                    rr_args.extend(["--qa-status", qa_status])
                self.assertEqual(run_py(*rr_args).returncode, 0)

            # Video request with state=failed stays pending
            submit_and_finish("ka01", "video", hashes["ka01"], "failed")
            # Video request with wrong hash + succeeded + qa_status=pass stays pending
            submit_and_finish("ka01", "video", "0" * 64, "succeeded", "pass")
            # Video request with matching hash + succeeded + qa_status=fail stays pending
            submit_and_finish("ka02", "video", hashes["ka02"], "succeeded", "fail")

            chk_mid = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertEqual(chk_mid["pending_ids"], expected_all)

            # Non-video requests (voice and image) need only succeeded + matching hash (no qa_status)
            submit_and_finish("ka01-vo01", "voice", hashes["ka01-vo01"], "succeeded")
            submit_and_finish("ka02_start", "image", hashes["ka02_start"], "succeeded")
            # Video request with matching hash + succeeded + qa_status=pass leaves pending_ids
            submit_and_finish("ka01", "video", hashes["ka01"], "succeeded", "pass")

            # Verify record-result stored qa_status on the latest submit record AND updated qa_verdicts
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            ka01_submits = [rec for rec in prod["submits"] if rec["id"] == "ka01"]
            self.assertEqual(ka01_submits[-1].get("qa_status"), "pass")
            self.assertEqual(prod["qa_verdicts"]["ka01"]["status"], "pass")

            chk_after = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertEqual(chk_after["pending_ids"], ["ka02"])
            self.assertEqual(chk_after["pending_count"], 1)

            # Legacy production.json submit without qa_status (no qa_status key on any submit for ka02)
            # falls back to qa_verdicts[<id>]["status"] when it is the latest succeeded submit
            prod["submits"] = [rec for rec in prod["submits"] if rec.get("id") != "ka02"]
            prod["submits"].append(
                {
                    "id": "ka02",
                    "kind": "video",
                    "attempt": 0,
                    "request_hash": hashes["ka02"],
                    "idempotency_key": f"{prod['film_uid']}-ka02-{hashes['ka02'][:12]}-a0",
                    "quoted_vnd": 1000,
                    "charged_vnd": 1000,
                    "state": "succeeded",
                    "generation_id": "gen-legacy",
                    "refunded": False,
                    "submitted_at": "2026-01-01T00:00:00+00:00",
                }
            )
            prod["qa_verdicts"]["ka02"] = {"status": "pass", "updated_at": "2026-01-01T00:00:00+00:00", "note": ""}
            (film / "production.json").write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")
            chk_legacy = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertEqual(chk_legacy["pending_ids"], [])
            self.assertEqual(chk_legacy["pending_count"], 0)

    def test_compile_film_chain_pending_tracks_source_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            shots = sample_shots()
            shots["shots"].append(
                {
                    "id": "ka03",
                    "scene_id": "sc01",
                    "setup": "C_CU_MARA",
                    "lighting_state": "dawn_cool",
                    "mode": "chain",
                    "chain_from": "ka02",
                    "duration": 6,
                    "camera_move": "locked_still",
                    "move_motivation": "",
                    "primary_subject": "Mara",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "continuation from previous frame",
                    "action": "Mara exhales quietly and rests her palms flat on the oak bench",
                    "dialogue": [],
                }
            )
            write_project_fixtures(film, shots=shots)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            hashes = {r["id"]: r["hash"] for r in req_doc["requests"]}

            # log-submit --source-sha256 rejects values that are not 64 hex characters with exit 2
            before_bytes = (film / "production.json").read_bytes()
            for bad_sha in ("", "abc", "g" * 64, "a" * 63, "a" * 65, " " + "a" * 63):
                rej = run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka03",
                    "--kind",
                    "video",
                    "--request-hash",
                    hashes["ka03"],
                    "--quoted-vnd",
                    "1000",
                    "--source-sha256",
                    bad_sha,
                )
                self.assertEqual(rej.returncode, 2, f"expected rc=2 for bad source_sha256 {bad_sha!r}, got {rej.returncode}: {rej.stderr}")
            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

            # Submit ka03 with valid source_sha256 while clips/ka02.mp4 is missing -> still pending
            clip_v1 = b"ka02-video-take-1"
            sha_v1 = hashlib.sha256(clip_v1).hexdigest()
            ls = run_py(
                "gate_state.py",
                "log-submit",
                str(film),
                "--id",
                "ka03",
                "--kind",
                "video",
                "--request-hash",
                hashes["ka03"],
                "--quoted-vnd",
                "1000",
                "--source-sha256",
                sha_v1,
                "--json",
            )
            self.assertEqual(ls.returncode, 0, ls.stderr)
            self.assertEqual(json.loads(ls.stdout).get("source_sha256"), sha_v1)
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-create",
                    str(film),
                    "--id",
                    "ka03",
                    "--cost-vnd",
                    "1000",
                    "--generation-id",
                    "gen-ka03",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-result",
                    str(film),
                    "--id",
                    "ka03",
                    "--state",
                    "succeeded",
                    "--qa-status",
                    "pass",
                ).returncode,
                0,
            )

            chk_missing = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertIn("ka03", chk_missing["pending_ids"])

            # Writing matching clips/ka02.mp4 marks ka03 done
            clip_path = film / "clips" / "ka02.mp4"
            clip_path.write_bytes(clip_v1)
            chk_match = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertNotIn("ka03", chk_match["pending_ids"])

            # Replacing clips/ka02.mp4 bytes makes ka03 pending again
            clip_path.write_bytes(b"ka02-video-take-2-replaced")
            chk_changed = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertIn("ka03", chk_changed["pending_ids"])

    def test_gate_state_request_digest_binding_and_compile_failure_open(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post").returncode,
                0,
            )
            write_project_fixtures(film)
            plate_wide = film / "plates" / "workshop_wide.png"
            plate_wide.write_bytes(b"wide-plate-v1")

            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "script").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "vision").returncode, 0)
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            app_shots = run_py("gate_state.py", "approve", str(film), "--gate", "shots", "--json")
            self.assertEqual(app_shots.returncode, 0, app_shots.stderr)
            app_doc = json.loads(app_shots.stdout)
            self.assertRegex(app_doc.get("request_digest", ""), r"^[0-9a-f]{64}$")

            # Verify stored request_digest matches canonical SHA-256 of sorted [id, hash] pairs
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod["gates"]["shots"].get("request_digest"), app_doc["request_digest"])
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "shots").returncode, 0)

            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            expected_digest = hashlib.sha256(
                json.dumps(sorted([r["id"], r["hash"]] for r in req_doc["requests"]), separators=(",", ":")).encode(
                    "utf-8"
                )
            ).hexdigest()
            self.assertEqual(app_doc["request_digest"], expected_digest)

            # Mutating plate bytes reopens shots gate with request_digest in JSON reason
            plate_wide.write_bytes(b"wide-plate-v2-mutated")
            chk_plate_txt = run_py("gate_state.py", "check", str(film), "--gate", "shots")
            self.assertEqual(chk_plate_txt.returncode, 1)
            self.assertNotIn("Traceback", chk_plate_txt.stderr)
            self.assertIn("request_digest", chk_plate_txt.stderr)
            chk_plate_json = run_py("gate_state.py", "check", str(film), "--gate", "shots", "--json")
            self.assertEqual(chk_plate_json.returncode, 1)
            plate_payload = json.loads(chk_plate_json.stdout)
            self.assertEqual(plate_payload["status"], "open")
            self.assertIn("request_digest", plate_payload.get("reason", ""))

            # Restoring plate bytes closes gate again
            plate_wide.write_bytes(b"wide-plate-v1")
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "shots").returncode, 0)

            # Mutating production.json audio_mode reopens shots gate with request_digest in JSON reason
            prod_orig = (film / "production.json").read_text(encoding="utf-8")
            prod_mut = json.loads(prod_orig)
            prod_mut["audio_mode"] = "native_dialogue"
            (film / "production.json").write_text(json.dumps(prod_mut, indent=2) + "\n", encoding="utf-8")
            chk_audio_json = run_py("gate_state.py", "check", str(film), "--gate", "shots", "--json")
            self.assertEqual(chk_audio_json.returncode, 1)
            self.assertNotIn("Traceback", chk_audio_json.stderr)
            audio_payload = json.loads(chk_audio_json.stdout)
            self.assertEqual(audio_payload["status"], "open")
            self.assertIn("request_digest", audio_payload.get("reason", ""))

            # Compile failure (invalid audio_mode) is treated as open gate with exit 1 and no traceback
            prod_bad = json.loads(prod_orig)
            prod_bad["audio_mode"] = "bogus_mode"
            (film / "production.json").write_text(json.dumps(prod_bad, indent=2) + "\n", encoding="utf-8")
            chk_fail_txt = run_py("gate_state.py", "check", str(film), "--gate", "shots")
            self.assertEqual(chk_fail_txt.returncode, 1)
            self.assertNotIn("Traceback", chk_fail_txt.stderr)
            self.assertNotIn("Traceback", chk_fail_txt.stdout)
            chk_fail_json = run_py("gate_state.py", "check", str(film), "--gate", "shots", "--json")
            self.assertEqual(chk_fail_json.returncode, 1)
            self.assertNotIn("Traceback", chk_fail_json.stderr)
            fail_payload = json.loads(chk_fail_json.stdout)
            self.assertEqual(fail_payload["status"], "open")
            self.assertTrue(fail_payload.get("reason"))

            # Missing input file is treated as open gate with exit 1 and no traceback
            (film / "production.json").write_text(prod_orig, encoding="utf-8")
            (film / "shots.json").unlink()
            chk_missing = run_py("gate_state.py", "check", str(film), "--gate", "shots", "--json")
            self.assertEqual(chk_missing.returncode, 1)
            self.assertNotIn("Traceback", chk_missing.stderr)
            self.assertEqual(json.loads(chk_missing.stdout)["status"], "open")

    def test_gate_state_prerequisites_and_canary_done_video_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            write_project_fixtures(film)

            # Prerequisites: vision needs script; shots needs script and vision; canary needs shots
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "vision").returncode, 1)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 1)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "script").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 1)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "vision").returncode, 0)

            # Reopening script blocks approving shots
            (film / "script.md").write_text(SAMPLE_SCRIPT + "\nVisitor: Wait.\n", encoding="utf-8")
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 1)
            (film / "script.md").write_text(SAMPLE_SCRIPT, encoding="utf-8")

            # Compile so build/requests.json exists before approving shots
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            hashes = {r["id"]: r["hash"] for r in req_doc["requests"]}

            # Canary fails while shots is open
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "canary").returncode, 1)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 0)

            # Canary fails with no done video request, or only non-video request done, or QA-failed video
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "canary").returncode, 1)

            def complete_req(req_id: str, kind: str, req_hash: str, qa_status: str | None = None) -> None:
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "log-submit",
                        str(film),
                        "--id",
                        req_id,
                        "--kind",
                        kind,
                        "--request-hash",
                        req_hash,
                        "--quoted-vnd",
                        "1000",
                    ).returncode,
                    0,
                )
                self.assertEqual(
                    run_py(
                        "gate_state.py",
                        "record-create",
                        str(film),
                        "--id",
                        req_id,
                        "--cost-vnd",
                        "1000",
                        "--generation-id",
                        f"gen-{req_id}",
                    ).returncode,
                    0,
                )
                rr_args = ["gate_state.py", "record-result", str(film), "--id", req_id, "--state", "succeeded"]
                if qa_status is not None:
                    rr_args.extend(["--qa-status", qa_status])
                self.assertEqual(run_py(*rr_args).returncode, 0)

            complete_req("ka02_start", "image", hashes["ka02_start"])
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "canary").returncode, 1)

            complete_req("ka01", "video", hashes["ka01"], "fail")
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "canary").returncode, 1)

            # QA-passed video matching current compiled hash allows canary approval
            complete_req("ka01", "video", hashes["ka01"], "pass")
            app_canary = run_py("gate_state.py", "approve", str(film), "--gate", "canary", "--json")
            self.assertEqual(app_canary.returncode, 0, app_canary.stderr)
            self.assertRegex(json.loads(app_canary.stdout).get("request_digest", ""), r"^[0-9a-f]{64}$")
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "canary").returncode, 0)

            # Editing ka01 action after QA pass invalidates the done request even after recompiling and re-approving shots
            shots = sample_shots()
            shots["shots"][0]["action"] = "Mara sets her brass loupe down slowly and turns toward Visitor on screen-right"
            (film / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 0)
            stale_canary_app = run_py("gate_state.py", "approve", str(film), "--gate", "canary")
            self.assertEqual(stale_canary_app.returncode, 1)

    def test_compile_film_production_lock_serialization_and_check_only_unlocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            write_project_fixtures(film)
            lock_path = film / ".production.lock"

            # --check-only takes no lock and does not create .production.lock
            chk_clean = run_py("compile_film.py", str(film), "--check-only", "--json")
            self.assertEqual(chk_clean.returncode, 0, chk_clean.stderr)
            self.assertFalse(lock_path.exists())

            if os.name != "nt":
                # --check-only completes without blocking while .production.lock is held
                with open(lock_path, "a+b") as lock_fh:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    try:
                        chk_held = run_py("compile_film.py", str(film), "--check-only", "--json")
                        self.assertEqual(chk_held.returncode, 0, chk_held.stderr)
                    finally:
                        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

                # Writing compile blocks on .production.lock, re-reads production.json inside the lock,
                # preserves concurrent ledger updates, and updates only compiled_hashes
                with open(lock_path, "a+b") as lock_fh:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    before_bytes = (film / "production.json").read_bytes()
                    with subprocess.Popen(
                        [sys.executable, str(SCRIPTS / "compile_film.py"), str(film), "--json"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="utf-8",
                    ) as proc:
                        try:
                            with self.assertRaises(
                                subprocess.TimeoutExpired,
                                msg="expected compile_film.py to block while .production.lock is held",
                            ):
                                proc.wait(timeout=0.25)
                            self.assertEqual((film / "production.json").read_bytes(), before_bytes)

                            # Simulate a concurrent ledger update written before unlock
                            concurrent_prod = json.loads(before_bytes.decode("utf-8"))
                            concurrent_prod["spent_vnd"] = 12345
                            concurrent_prod["submits"].append(
                                {
                                    "id": "plate-workshop",
                                    "kind": "plate",
                                    "attempt": 0,
                                    "request_hash": "a" * 64,
                                    "idempotency_key": f"{concurrent_prod['film_uid']}-plate-workshop-aaaaaaaaaaaa-a0",
                                    "quoted_vnd": 12345,
                                    "charged_vnd": 12345,
                                    "state": "succeeded",
                                    "generation_id": "gen-concurrent",
                                    "refunded": False,
                                    "submitted_at": "2026-01-01T00:00:00+00:00",
                                }
                            )
                            gate_state.save_prod(film / "production.json", concurrent_prod)
                        finally:
                            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
                        out, err = proc.communicate(timeout=5)
                        self.assertEqual(proc.returncode, 0, f"compile_film.py failed after unlock: {err}\n{out}")

                after_prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
                self.assertEqual(after_prod["spent_vnd"], 12345)
                self.assertEqual(len(after_prod["submits"]), 1)
                self.assertIn("ka01", after_prod["compiled_hashes"])

                # In-process verification: production_lock is held across load_prod and save_prod and released after
                def assert_lock_held() -> None:
                    with open(lock_path, "a+b") as probe_fh:
                        with self.assertRaises(BlockingIOError):
                            fcntl.flock(probe_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

                orig_load_json = compile_film._load_json_object
                orig_save = gate_state.save_prod
                seen: list[str] = []

                def wrapped_load_json(path: Path) -> dict:
                    if path.name == "production.json":
                        assert_lock_held()
                        seen.append("load")
                    return orig_load_json(path)

                def wrapped_save(p: Path, doc: dict) -> None:
                    assert_lock_held()
                    seen.append("save")
                    return orig_save(p, doc)

                with mock.patch.object(
                    compile_film, "_load_json_object", side_effect=wrapped_load_json
                ), mock.patch.object(gate_state, "save_prod", side_effect=wrapped_save):
                    compile_film.compile_project(film, check_only=False)
                self.assertEqual(seen, ["load", "save"])

                # Lock must be released after compile_project returns
                with open(lock_path, "a+b") as probe_fh:
                    fcntl.flock(probe_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(probe_fh.fileno(), fcntl.LOCK_UN)

    def test_gate_state_requires_matching_build_requests_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            write_project_fixtures(film)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "script").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "vision").returncode, 0)

            # Approving shots without build/requests.json must fail cleanly with no traceback
            app_missing = run_py("gate_state.py", "approve", str(film), "--gate", "shots")
            self.assertEqual(app_missing.returncode, 1)
            self.assertNotIn("Traceback", app_missing.stderr)
            self.assertIn("build/requests.json", app_missing.stderr)

            # Compiling creates build/requests.json, allowing shots approve and check
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "shots").returncode, 0)

            # Deleting build/requests.json reopens shots gate with a reason and no traceback
            req_path = film / "build" / "requests.json"
            req_backup = req_path.read_text(encoding="utf-8")
            req_path.unlink()
            chk_missing = run_py("gate_state.py", "check", str(film), "--gate", "shots", "--json")
            self.assertEqual(chk_missing.returncode, 1)
            self.assertNotIn("Traceback", chk_missing.stderr)
            missing_payload = json.loads(chk_missing.stdout)
            self.assertEqual(missing_payload["status"], "open")
            self.assertIn("build/requests.json", missing_payload.get("reason", ""))

            # Malformed build/requests.json is handled as open gate / failed approve with no traceback
            req_path.write_text("{not-valid-json", encoding="utf-8")
            chk_bad = run_py("gate_state.py", "check", str(film), "--gate", "shots", "--json")
            self.assertEqual(chk_bad.returncode, 1)
            self.assertNotIn("Traceback", chk_bad.stderr)
            self.assertEqual(json.loads(chk_bad.stdout)["status"], "open")
            app_bad = run_py("gate_state.py", "approve", str(film), "--gate", "shots")
            self.assertEqual(app_bad.returncode, 1)
            self.assertNotIn("Traceback", app_bad.stderr)

            # Restoring build/requests.json closes shots gate again
            req_path.write_text(req_backup, encoding="utf-8")
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "shots").returncode, 0)

            # Editing a shot without a writing compile leaves build/requests.json stale: approve must fail
            shots = sample_shots()
            shots["shots"][0]["action"] = "Mara lifts the brass loupe slowly and glances toward Visitor on screen-right"
            (film / "shots.json").write_text(json.dumps(shots, indent=2) + "\n", encoding="utf-8")
            app_stale = run_py("gate_state.py", "approve", str(film), "--gate", "shots")
            self.assertEqual(app_stale.returncode, 1)
            self.assertNotIn("Traceback", app_stale.stderr)
            self.assertIn("build/requests.json", app_stale.stderr)

            # Recompile, approve shots, complete canary video take, and approve canary
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 0)
            req_doc = json.loads(req_path.read_text(encoding="utf-8"))
            ka01_hash = {r["id"]: r["hash"] for r in req_doc["requests"]}["ka01"]
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    ka01_hash,
                    "--quoted-vnd",
                    "1000",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-create",
                    str(film),
                    "--id",
                    "ka01",
                    "--cost-vnd",
                    "1000",
                    "--generation-id",
                    "gen-ka01-build",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-result",
                    str(film),
                    "--id",
                    "ka01",
                    "--state",
                    "succeeded",
                    "--qa-status",
                    "pass",
                ).returncode,
                0,
            )
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "canary").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "canary").returncode, 0)

            # Mutating a request hash inside build/requests.json makes shots and canary open and blocks re-approval
            stale_doc = json.loads(req_path.read_text(encoding="utf-8"))
            stale_doc["requests"][0]["hash"] = "0" * 64
            req_path.write_text(json.dumps(stale_doc, indent=2) + "\n", encoding="utf-8")
            for gate_name in ("shots", "canary"):
                chk_stale = run_py("gate_state.py", "check", str(film), "--gate", gate_name, "--json")
                self.assertEqual(chk_stale.returncode, 1)
                self.assertNotIn("Traceback", chk_stale.stderr)
                payload = json.loads(chk_stale.stdout)
                self.assertEqual(payload["status"], "open")
                self.assertIn("build/requests.json", payload.get("reason", ""))

                app_again = run_py("gate_state.py", "approve", str(film), "--gate", gate_name)
                self.assertEqual(app_again.returncode, 1)
                self.assertNotIn("Traceback", app_again.stderr)
                self.assertIn("build/requests.json", app_again.stderr)

    def test_gate_state_build_requests_permission_error_leaves_gate_open(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            write_project_fixtures(film)
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "script").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "vision").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "shots").returncode, 0)

            req_path = film.resolve() / "build" / "requests.json"
            req_doc = json.loads(req_path.read_text(encoding="utf-8"))
            ka01_hash = {r["id"]: r["hash"] for r in req_doc["requests"]}["ka01"]
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "log-submit",
                    str(film),
                    "--id",
                    "ka01",
                    "--kind",
                    "video",
                    "--request-hash",
                    ka01_hash,
                    "--quoted-vnd",
                    "1000",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-create",
                    str(film),
                    "--id",
                    "ka01",
                    "--cost-vnd",
                    "1000",
                    "--generation-id",
                    "gen-ka01-perm",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_py(
                    "gate_state.py",
                    "record-result",
                    str(film),
                    "--id",
                    "ka01",
                    "--state",
                    "succeeded",
                    "--qa-status",
                    "pass",
                ).returncode,
                0,
            )
            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "canary").returncode, 0)

            orig_is_file = Path.is_file
            orig_read_text = Path.read_text

            def run_gate_in_process(argv: list[str], patch_attr: str, deny_fn) -> tuple[int, str, str]:
                out_buf = io.StringIO()
                err_buf = io.StringIO()
                with mock.patch.object(Path, patch_attr, deny_fn), contextlib.redirect_stdout(
                    out_buf
                ), contextlib.redirect_stderr(err_buf):
                    rc = gate_state.main(argv)
                return rc, out_buf.getvalue(), err_buf.getvalue()

            for patch_attr, orig_fn in (("is_file", orig_is_file), ("read_text", orig_read_text)):
                for gate_name in ("shots", "canary"):
                    hits = 0

                    def deny_req(self_path: Path, *args, _orig=orig_fn, **kwargs):
                        nonlocal hits
                        if self_path == req_path:
                            hits += 1
                            raise PermissionError(errno.EACCES, "Permission denied", str(self_path))
                        return _orig(self_path, *args, **kwargs)

                    # check --json: exit 1, status=open with reason, no Traceback
                    hits = 0
                    rc, out, err = run_gate_in_process(
                        ["check", str(film), "--gate", gate_name, "--json"], patch_attr, deny_req
                    )
                    self.assertGreaterEqual(hits, 1, f"expected {patch_attr} probe on {req_path}")
                    self.assertEqual(rc, 1)
                    self.assertNotIn("Traceback", out)
                    self.assertNotIn("Traceback", err)
                    payload = json.loads(out)
                    self.assertEqual(payload["status"], "open")
                    self.assertIn("build/requests.json", payload.get("reason", ""))
                    self.assertIn("Permission denied", payload.get("reason", ""))

                    # check (plain): exit 1, reason on stderr, no Traceback
                    hits = 0
                    rc, out, err = run_gate_in_process(
                        ["check", str(film), "--gate", gate_name], patch_attr, deny_req
                    )
                    self.assertGreaterEqual(hits, 1, f"expected {patch_attr} probe on {req_path}")
                    self.assertEqual(rc, 1)
                    self.assertNotIn("Traceback", out)
                    self.assertNotIn("Traceback", err)
                    self.assertIn("build/requests.json", err)

                    # approve: exit 1, error reason on stderr, no Traceback
                    hits = 0
                    rc, out, err = run_gate_in_process(
                        ["approve", str(film), "--gate", gate_name], patch_attr, deny_req
                    )
                    self.assertGreaterEqual(hits, 1, f"expected {patch_attr} probe on {req_path}")
                    self.assertEqual(rc, 1)
                    self.assertNotIn("Traceback", out)
                    self.assertNotIn("Traceback", err)
                    self.assertIn("build/requests.json", err)

    def test_compile_film_legacy_qa_fallback_two_attempts_different_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            shots_a = sample_shots()
            write_project_fixtures(film, shots=shots_a)
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            req_a = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            hash_a = {r["id"]: r["hash"] for r in req_a["requests"]}["ka01"]

            shots_b = sample_shots()
            shots_b["shots"][0]["action"] = "Mara lifts her brass loupe and turns toward Visitor on screen-right"
            (film / "shots.json").write_text(json.dumps(shots_b, indent=2) + "\n", encoding="utf-8")
            self.assertEqual(run_py("compile_film.py", str(film), "--json").returncode, 0)
            req_b = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            hash_b = {r["id"]: r["hash"] for r in req_b["requests"]}["ka01"]
            self.assertNotEqual(hash_a, hash_b)

            prod_path = film / "production.json"
            base_prod = json.loads(prod_path.read_text(encoding="utf-8"))
            uid = base_prod["film_uid"]

            # 1. Pure legacy submits (no qa_status key): attempt 0 for hash A, attempt 1 for hash B,
            #    qa_verdicts["ka01"] = pass (from attempt 1).
            prod_legacy = json.loads(json.dumps(base_prod))
            prod_legacy["submits"] = [
                {
                    "id": "ka01",
                    "kind": "video",
                    "attempt": 0,
                    "request_hash": hash_a,
                    "idempotency_key": f"{uid}-ka01-{hash_a[:12]}-a0",
                    "quoted_vnd": 1000,
                    "charged_vnd": 1000,
                    "state": "succeeded",
                    "generation_id": "gen-legacy-a",
                    "refunded": False,
                    "submitted_at": "2026-01-01T00:00:00+00:00",
                },
                {
                    "id": "ka01",
                    "kind": "video",
                    "attempt": 1,
                    "request_hash": hash_b,
                    "idempotency_key": f"{uid}-ka01-{hash_b[:12]}-a1",
                    "quoted_vnd": 1000,
                    "charged_vnd": 1000,
                    "state": "succeeded",
                    "generation_id": "gen-legacy-b",
                    "refunded": False,
                    "submitted_at": "2026-01-01T00:05:00+00:00",
                },
            ]
            prod_legacy["qa_verdicts"] = {
                "ka01": {"status": "pass", "updated_at": "2026-01-01T00:06:00+00:00", "note": ""}
            }
            prod_path.write_text(json.dumps(prod_legacy, indent=2) + "\n", encoding="utf-8")

            # Hash B matches the latest succeeded submit with no qa_status keys -> fallback marks it done
            chk_b = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertNotIn("ka01", chk_b["pending_ids"])

            # Reverting to hash A must NOT treat older attempt 0 as done via qa_verdicts["ka01"]
            (film / "shots.json").write_text(json.dumps(shots_a, indent=2) + "\n", encoding="utf-8")
            chk_a_legacy = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertIn("ka01", chk_a_legacy["pending_ids"])

            # 2. Mixed submits: legacy attempt 0 (hash A, no qa_status) + newer attempt 1 (hash B, qa_status=pass)
            prod_mixed = json.loads(json.dumps(prod_legacy))
            prod_mixed["submits"][1]["qa_status"] = "pass"
            prod_path.write_text(json.dumps(prod_mixed, indent=2) + "\n", encoding="utf-8")
            chk_a_mixed = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertIn("ka01", chk_a_mixed["pending_ids"])

            # 3. Even if attempt 1 is failed (so attempt 0 is latest succeeded), any qa_status key for ka01 disables fallback
            prod_mixed_fail = json.loads(json.dumps(prod_legacy))
            prod_mixed_fail["submits"][1]["state"] = "failed"
            prod_mixed_fail["submits"][1]["qa_status"] = "unset"
            prod_path.write_text(json.dumps(prod_mixed_fail, indent=2) + "\n", encoding="utf-8")
            chk_a_mixed_fail = json.loads(run_py("compile_film.py", str(film), "--check-only", "--json").stdout)
            self.assertIn("ka01", chk_a_mixed_fail["pending_ids"])

    def test_compile_film_holds_lock_before_first_read_through_writes(self) -> None:
        if os.name == "nt":
            return
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "native_dialogue").returncode,
                0,
            )
            write_project_fixtures(film)
            lock_path = film / ".production.lock"

            def is_lock_held() -> bool:
                with open(lock_path, "a+b") as probe_fh:
                    try:
                        fcntl.flock(probe_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        return True
                    fcntl.flock(probe_fh.fileno(), fcntl.LOCK_UN)
                    return False

            # 1. In-process: lock must already be held on the VERY FIRST read of production.json
            #    and every other input file, and remain held through build/ writes and save_prod.
            events: list[tuple[str, str, bool]] = []
            orig_read_text = Path.read_text
            orig_write_text = Path.write_text
            orig_save = gate_state.save_prod
            watched_reads = {"production.json", "bible.json", "shots.json", "models.json", "script.md"}

            def wrapped_read_text(p: Path, *args, **kwargs) -> str:
                if p.parent == film.resolve() and p.name in watched_reads:
                    events.append(("read", p.name, is_lock_held()))
                return orig_read_text(p, *args, **kwargs)

            def wrapped_write_text(p: Path, *args, **kwargs) -> int:
                if p.is_relative_to(film.resolve() / "build"):
                    events.append(("write", str(p.relative_to(film.resolve())), is_lock_held()))
                return orig_write_text(p, *args, **kwargs)

            def wrapped_save(p: Path, doc: dict) -> None:
                events.append(("save_prod", p.name, is_lock_held()))
                return orig_save(p, doc)

            with mock.patch.object(Path, "read_text", wrapped_read_text), mock.patch.object(
                Path, "write_text", wrapped_write_text
            ), mock.patch.object(gate_state, "save_prod", side_effect=wrapped_save):
                compile_film.compile_project(film.resolve(), check_only=False)

            read_events = [e for e in events if e[0] == "read"]
            write_events = [e for e in events if e[0] in ("write", "save_prod")]
            self.assertTrue(any(e[1] == "production.json" for e in read_events))
            self.assertTrue(any(e[1] == "shots.json" for e in read_events))
            self.assertTrue(any(e[1] == "build/requests.json" for e in write_events))
            self.assertTrue(any(e[0] == "save_prod" for e in write_events))
            for kind, name, held in events:
                self.assertTrue(held, f"expected .production.lock to be held during {kind} of {name}")
            self.assertFalse(is_lock_held())

            # 2. --check-only must NOT hold the lock during input reads
            events.clear()
            with mock.patch.object(Path, "read_text", wrapped_read_text):
                compile_film.compile_project(film.resolve(), check_only=True)
            self.assertTrue(any(e[1] == "production.json" for e in events))
            for kind, name, held in events:
                self.assertFalse(held, f"expected --check-only to stay unlocked during {kind} of {name}")

            # 3. Subprocess race: changing production.json audio_mode while lock is held must be seen
            #    by a waiting writing compile so it publishes the updated request set, not an obsolete one.
            with open(lock_path, "a+b") as lock_fh:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                with subprocess.Popen(
                    [sys.executable, str(SCRIPTS / "compile_film.py"), str(film), "--json"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                ) as proc:
                    try:
                        with self.assertRaises(subprocess.TimeoutExpired):
                            proc.wait(timeout=0.25)
                        prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
                        prod["audio_mode"] = "voiceover_post"
                        gate_state.save_prod(film / "production.json", prod)
                    finally:
                        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
                    try:
                        out, err = proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        out, err = proc.communicate()
                        self.fail(f"compile_film.py timed out after unlock: {err}\n{out}")
                    self.assertEqual(proc.returncode, 0, f"compile_film.py failed after unlock: {err}\n{out}")

            req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
            req_ids = [r["id"] for r in req_doc["requests"]]
            self.assertIn("ka01-vo01", req_ids)
            prod_after = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertIn("ka01-vo01", prod_after["compiled_hashes"])

    def test_compile_film_bible_only_preflight_no_writes_no_lock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "stage2_only"
            film.mkdir(parents=True)
            prod = {
                "schema_version": 2,
                "film_uid": "a" * 32,
                "slug": "stage2-only",
                "title": "Stage 2 Only",
                "aspect": "16:9",
                "audio_mode": "voiceover_post",
                "captions": "none",
                "mode": "gated",
                "budget_ceiling_vnd": None,
                "spent_vnd": 0,
                "confirmed_estimate_vnd": None,
                "gates": {},
                "compiled_hashes": {},
                "submits": [],
                "rerolls": {},
                "qa_verdicts": {},
            }
            (film / "production.json").write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")
            write_models_json(film)
            (film / "bible.json").write_text(json.dumps(sample_bible(), indent=2) + "\n", encoding="utf-8")

            # Mutually exclusive with --check-only
            both = run_py("compile_film.py", str(film), "--bible-only", "--check-only")
            self.assertEqual(both.returncode, 2, both.stderr)

            prod_before = (film / "production.json").read_bytes()
            bible_before = (film / "bible.json").read_bytes()
            models_before = (film / "models.json").read_bytes()

            # Succeeds without shots.json, script.md, plates, or build/
            res_txt = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_txt.returncode, 0, res_txt.stderr)
            self.assertEqual(res_txt.stdout.strip(), "bible ok: 1 locations, 3 cast, 1 props")
            self.assertFalse((film / "build").exists())
            self.assertFalse((film / ".production.lock").exists())

            res_json = run_py("compile_film.py", str(film), "--bible-only", "--json")
            self.assertEqual(res_json.returncode, 0, res_json.stderr)
            self.assertEqual(
                json.loads(res_json.stdout),
                {"bible_only": True, "location_count": 1, "cast_count": 3, "prop_count": 1},
            )
            self.assertFalse((film / "build").exists())
            self.assertFalse((film / ".production.lock").exists())
            self.assertEqual((film / "production.json").read_bytes(), prod_before)
            self.assertEqual((film / "bible.json").read_bytes(), bible_before)
            self.assertEqual((film / "models.json").read_bytes(), models_before)

            # Never imports gate_state in --bible-only mode
            import_probe = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        f"import sys; sys.path.insert(0, {str(SCRIPTS)!r}); "
                        "import compile_film; "
                        f"rc = compile_film.main([{str(film)!r}, '--bible-only']); "
                        "assert rc == 0, rc; "
                        "assert 'gate_state' not in sys.modules, 'gate_state was imported'"
                    ),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(import_probe.returncode, 0, import_probe.stderr)
            self.assertFalse((film / ".production.lock").exists())
            self.assertFalse((film / "build").exists())

            # --check-only still requires shots.json
            chk_no_shots = run_py("compile_film.py", str(film), "--check-only")
            self.assertEqual(chk_no_shots.returncode, 1)
            self.assertIn("COMPILE ERROR:", chk_no_shots.stderr)
            self.assertIn("shots.json", chk_no_shots.stderr)

            # Never reads shots.json or script.md even if they exist and are broken
            (film / "shots.json").write_text("{broken json", encoding="utf-8")
            (film / "script.md").write_bytes(b"\xff\xfeinvalid-utf8")
            res_ignore = run_py("compile_film.py", str(film), "--bible-only", "--json")
            self.assertEqual(res_ignore.returncode, 0, res_ignore.stderr)

            # Takes no lock (completes immediately while .production.lock is held)
            if os.name != "nt":
                lock_path = film / ".production.lock"
                with open(lock_path, "a+b") as lock_fh:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    try:
                        res_held = run_py("compile_film.py", str(film), "--bible-only", "--json")
                        self.assertEqual(res_held.returncode, 0, res_held.stderr)
                    finally:
                        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

            # Reports every bible error in one run and exits 1
            bad_bible = sample_bible()
            bad_bible["style_tokens"] = ""
            bad_bible["locations"]["workshop"]["geometry"] = ""
            bad_bible["props"]["chronometer"]["scale_anchor"] = ""
            (film / "bible.json").write_text(json.dumps(bad_bible, indent=2) + "\n", encoding="utf-8")
            res_multi = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_multi.returncode, 1)
            self.assertNotIn("Traceback", res_multi.stderr)
            err_lines = [ln for ln in res_multi.stderr.splitlines() if ln.startswith("COMPILE ERROR:")]
            self.assertGreaterEqual(len(err_lines), 3, res_multi.stderr)
            self.assertIn("style_tokens", res_multi.stderr)
            self.assertIn("geometry", res_multi.stderr)
            self.assertIn("scale_anchor", res_multi.stderr)

    def test_compile_film_json_errors_and_missing_audio_mode(self) -> None:
        # Malformed JSON in each input file gives COMPILE ERROR naming the file, no Traceback
        for fname in ("production.json", "bible.json", "shots.json", "models.json"):
            with self.subTest(malformed=fname), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                run_py("new_film.py", str(film), "--title", "Harbor")
                write_project_fixtures(film)
                (film / fname).write_text("{not valid json", encoding="utf-8")

                for extra in ([], ["--check-only"]):
                    res = run_py("compile_film.py", str(film), *extra)
                    self.assertEqual(res.returncode, 1, f"{fname} {extra}: {res.stderr}")
                    self.assertNotIn("Traceback", res.stderr)
                    self.assertIn("COMPILE ERROR:", res.stderr)
                    self.assertIn(fname, res.stderr)
                    self.assertIn("not valid JSON", res.stderr)

                if fname != "shots.json":
                    res_b = run_py("compile_film.py", str(film), "--bible-only")
                    self.assertEqual(res_b.returncode, 1, f"{fname} --bible-only: {res_b.stderr}")
                    self.assertNotIn("Traceback", res_b.stderr)
                    self.assertIn("COMPILE ERROR:", res_b.stderr)
                    self.assertIn(fname, res_b.stderr)
                    self.assertIn("not valid JSON", res_b.stderr)

        # Invalid UTF-8 bytes in input JSON files -> COMPILE ERROR naming file, no Traceback
        for fname in ("production.json", "bible.json"):
            with self.subTest(bad_utf8=fname), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                run_py("new_film.py", str(film), "--title", "Harbor")
                write_project_fixtures(film)
                (film / fname).write_bytes(b"\xff\xfe\x00")
                for extra in ([], ["--bible-only"]):
                    res = run_py("compile_film.py", str(film), *extra)
                    self.assertEqual(res.returncode, 1, f"{fname} {extra}: {res.stderr}")
                    self.assertNotIn("Traceback", res.stderr)
                    self.assertIn("COMPILE ERROR:", res.stderr)
                    self.assertIn(fname, res.stderr)

        # Top-level non-object JSON value -> "<file> must contain a JSON object"
        for fname in ("production.json", "bible.json", "shots.json", "models.json"):
            with self.subTest(non_object=fname), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                run_py("new_film.py", str(film), "--title", "Harbor")
                write_project_fixtures(film)
                (film / fname).write_text("[]\n", encoding="utf-8")

                flag = "--bible-only" if fname != "shots.json" else "--check-only"
                for extra in ([flag], []):
                    res = run_py("compile_film.py", str(film), *extra)
                    self.assertEqual(res.returncode, 1, f"{fname} {extra}: {res.stderr}")
                    self.assertNotIn("Traceback", res.stderr)
                    self.assertIn(f"COMPILE ERROR: {fname} must contain a JSON object", res.stderr)
                    self.assertNotIn("schema_version", res.stderr)

        # Missing audio_mode in production.json -> COMPILE ERROR with no default
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            write_project_fixtures(film)
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            del prod["audio_mode"]
            (film / "production.json").write_text(json.dumps(prod, indent=2) + "\n", encoding="utf-8")

            for extra in ([], ["--check-only"], ["--bible-only"]):
                res = run_py("compile_film.py", str(film), *extra)
                self.assertEqual(res.returncode, 1, f"missing audio_mode {extra}: {res.stderr}")
                self.assertNotIn("Traceback", res.stderr)
                self.assertIn("COMPILE ERROR: production.json missing audio_mode", res.stderr)
                self.assertIn("allowed:", res.stderr)

    def test_compile_film_rejects_nonstandard_json_constants_and_decoder_value_errors(self) -> None:
        huge_int = "1" + "0" * 5000
        bad_texts = {
            "nan": '{"x": NaN}',
            "infinity": '{"x": Infinity}',
            "neg_infinity": '{"x": -Infinity}',
            "digit_limit": '{"x": ' + huge_int + "}",
        }
        for label, text in bad_texts.items():
            for fname in ("production.json", "bible.json", "models.json", "shots.json"):
                with self.subTest(case=label, file=fname), tempfile.TemporaryDirectory() as tmp:
                    film = Path(tmp) / "harbor"
                    run_py("new_film.py", str(film), "--title", "Harbor")
                    write_project_fixtures(film)
                    doc = json.loads((film / fname).read_text(encoding="utf-8"))
                    doc_text = json.dumps(doc)
                    # Splice the bad value into a valid document as an extra top-level key.
                    (film / fname).write_text(doc_text[:-1] + ", " + text[1:], encoding="utf-8")

                    modes = [[], ["--check-only"]]
                    if fname != "shots.json":
                        modes.append(["--bible-only"])
                    for extra in modes:
                        res = run_py("compile_film.py", str(film), *extra)
                        self.assertEqual(res.returncode, 1, f"{label} {fname} {extra}: {res.stderr}")
                        self.assertNotIn("Traceback", res.stderr)
                        self.assertIn(f"COMPILE ERROR: {fname} is not valid JSON", res.stderr)

    def test_compile_film_bible_type_checks_no_traceback(self) -> None:
        type_cases: list[tuple[str, tuple[str, ...], callable]] = [
            ("style_tokens_list", ("bible", "style_tokens"), lambda b: b.__setitem__("style_tokens", ["warm", "amber"])),
            ("style_tokens_null", ("bible", "style_tokens"), lambda b: b.__setitem__("style_tokens", None)),
            ("avoid_tokens_str", ("bible", "avoid_tokens"), lambda b: b.__setitem__("avoid_tokens", "border, vignette")),
            ("avoid_tokens_non_str_item", ("bible", "avoid_tokens"), lambda b: b.__setitem__("avoid_tokens", ["border", 42])),
            ("avoid_tokens_empty_item", ("bible", "avoid_tokens"), lambda b: b.__setitem__("avoid_tokens", ["border", "  "])),
            ("locations_list", ("bible", "locations"), lambda b: b.__setitem__("locations", [])),
            ("location_entry_str", ("bible.locations['workshop'] must be an object",), lambda b: b["locations"].__setitem__("workshop", "not-an-object")),
            ("location_geometry_list", ("workshop", "geometry"), lambda b: b["locations"]["workshop"].__setitem__("geometry", ["bench"])),
            ("location_description_int", ("workshop", "description"), lambda b: b["locations"]["workshop"].__setitem__("description", 123)),
            ("location_anchor_plate_list", ("workshop", "anchor_plate"), lambda b: b["locations"]["workshop"].__setitem__("anchor_plate", [])),
            ("location_lighting_states_list", ("workshop", "lighting_states"), lambda b: b["locations"]["workshop"].__setitem__("lighting_states", ["warm"])),
            ("location_lighting_state_val_int", ("workshop", "lighting_states"), lambda b: b["locations"]["workshop"]["lighting_states"].__setitem__("lamp_warm", 99)),
            ("location_plates_list", ("workshop", "plates"), lambda b: b["locations"]["workshop"].__setitem__("plates", ["wide.png"])),
            ("location_plate_val_int", ("workshop", "plates"), lambda b: b["locations"]["workshop"]["plates"].__setitem__("wide", 7)),
            ("setups_list", ("bible", "setups"), lambda b: b.__setitem__("setups", [])),
            ("setup_entry_str", ("bible.setups['A_WIDE'] must be an object",), lambda b: b["setups"].__setitem__("A_WIDE", "wide")),
            ("cast_list", ("bible", "cast"), lambda b: b.__setitem__("cast", [])),
            ("cast_entry_str", ("bible.cast['Mara'] must be an object",), lambda b: b["cast"].__setitem__("Mara", "a woman")),
            ("cast_face_prompt_list", ("Mara", "face_prompt"), lambda b: b["cast"]["Mara"].__setitem__("face_prompt", ["a woman"])),
            ("cast_gender_noun_int", ("Mara", "gender_noun"), lambda b: b["cast"]["Mara"].__setitem__("gender_noun", 1)),
            ("cast_wardrobe_token_dict", ("Mara", "wardrobe_token"), lambda b: b["cast"]["Mara"].__setitem__("wardrobe_token", {})),
            ("cast_body_prompt_list", ("Mara", "body_prompt"), lambda b: b["cast"]["Mara"].__setitem__("body_prompt", ["apron"])),
            ("cast_voice_descriptor_int", ("Mara", "voice_descriptor"), lambda b: b["cast"]["Mara"].__setitem__("voice_descriptor", 5)),
            ("cast_voice_id_list", ("Mara", "voice_id"), lambda b: b["cast"]["Mara"].__setitem__("voice_id", ["ICL_en_female_erica"])),
            ("cast_plate_bool", ("Mara", "plate"), lambda b: b["cast"]["Mara"].__setitem__("plate", True)),
            ("cast_base_character_int", ("Mara", "base_character"), lambda b: b["cast"]["Mara"].__setitem__("base_character", 10)),
            ("props_list", ("bible", "props"), lambda b: b.__setitem__("props", [])),
            ("prop_entry_str", ("bible.props['chronometer'] must be an object",), lambda b: b["props"].__setitem__("chronometer", "brass")),
            ("prop_scale_anchor_int", ("chronometer", "scale_anchor"), lambda b: b["props"]["chronometer"].__setitem__("scale_anchor", 3)),
            ("prop_description_list", ("chronometer", "description"), lambda b: b["props"]["chronometer"].__setitem__("description", ["brass"])),
            ("prop_sheet_int", ("chronometer", "sheet"), lambda b: b["props"]["chronometer"].__setitem__("sheet", 1)),
            ("prop_glyph_master_list", ("chronometer", "glyph_master"), lambda b: b["props"]["chronometer"].__setitem__("glyph_master", [])),
            ("prop_has_text_str", ("chronometer", "has_text"), lambda b: b["props"]["chronometer"].__setitem__("has_text", "false")),
            ("prop_has_text_int", ("chronometer", "has_text"), lambda b: b["props"]["chronometer"].__setitem__("has_text", 1)),
        ]

        def run_compile_in_process(argv: list[str]) -> tuple[int, str, str]:
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = compile_film.main(argv)
            return rc, out_buf.getvalue(), err_buf.getvalue()

        cli_probe_cases = {
            "style_tokens_list",
            "avoid_tokens_str",
            "locations_list",
            "cast_body_prompt_list",
            "prop_has_text_str",
        }
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            write_project_fixtures(film)

            for label, expected_tokens, mutator in type_cases:
                with self.subTest(case=label):
                    b = copy.deepcopy(sample_bible())
                    mutator(b)
                    (film / "bible.json").write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")

                    for extra in (["--bible-only"], ["--check-only"], []):
                        if label in cli_probe_cases:
                            res = run_py("compile_film.py", str(film), *extra)
                            rc, err = res.returncode, res.stderr
                        else:
                            rc, _, err = run_compile_in_process([str(film), *extra])
                        self.assertEqual(rc, 1, f"{label} {extra} expected exit 1: {err}")
                        self.assertNotIn("Traceback", err, f"{label} {extra} raised traceback:\n{err}")
                        self.assertIn("COMPILE ERROR:", err, f"{label} {extra}: {err}")
                        for tok in expected_tokens:
                            self.assertIn(tok, err, f"{label} {extra} missing {tok!r} in:\n{err}")

        # Type error skips content checks for that field (no spurious secondary error)
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor")
            b = copy.deepcopy(sample_bible())
            b["props"]["chronometer"]["has_text"] = "yes"
            b["props"]["chronometer"]["glyph_master"] = ""
            write_project_fixtures(film, bible=b)
            res = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res.returncode, 1)
            self.assertNotIn("glyph_master", res.stderr)
            self.assertIn("has_text", res.stderr)

        # Optional string fields accept missing keys and null (None) without error or traceback
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "silent_strip")
            b = copy.deepcopy(sample_bible())
            b["locations"]["workshop"]["description"] = None
            del b["locations"]["workshop"]["anchor_plate"]
            b["cast"]["Mara"]["body_prompt"] = None
            b["cast"]["Mara"]["voice_descriptor"] = None
            b["cast"]["Mara"]["voice_id"] = None
            b["cast"]["Mara"]["plate"] = None
            b["cast"]["Mara"]["base_character"] = None
            b["cast"]["Mara_coat"]["voice_descriptor"] = None
            b["cast"]["Mara_coat"]["voice_id"] = None
            del b["cast"]["Visitor"]["body_prompt"]
            b["props"]["chronometer"]["description"] = None
            b["props"]["chronometer"]["sheet"] = None
            b["props"]["chronometer"]["glyph_master"] = None
            del b["props"]["chronometer"]["has_text"]
            write_project_fixtures(film, bible=b)

            res_b = run_py("compile_film.py", str(film), "--bible-only", "--json")
            self.assertEqual(res_b.returncode, 0, res_b.stderr)
            # Phase 4: a null plate is accepted by the bible but fails r2v and composited_i2v shots
            res_full = run_py("compile_film.py", str(film), "--check-only", "--json")
            self.assertEqual(res_full.returncode, 1, res_full.stderr)
            self.assertNotIn("Traceback", res_full.stderr)
            self.assertIn("shot 'ka01' primary_subject 'Mara' has no plate for mode 'r2v'", res_full.stderr)

    def test_compile_film_letterbox_and_cast_prop_prose_checks(self) -> None:
        # Whole-word matching for letterbox and letterboxed
        self.assertIsNotNone(compile_film.FORMAT_TRAP_RE.search("classic letterbox crop"))
        self.assertIsNotNone(compile_film.FORMAT_TRAP_RE.search("Letterboxed widescreen"))
        self.assertIsNone(compile_film.FORMAT_TRAP_RE.search("letterboxing style"))
        self.assertIsNone(compile_film.FORMAT_TRAP_RE.search("nonletterbox frame"))

        def run_compile_in_process(argv: list[str]) -> tuple[int, str, str]:
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = compile_film.main(argv)
            return rc, out_buf.getvalue(), err_buf.getvalue()

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            write_project_fixtures(film)

            # avoid_tokens keeps "letterbox bars" and other format words without triggering FORMAT_TRAP_RE
            b_avoid = copy.deepcopy(sample_bible())
            b_avoid["avoid_tokens"] = ["border", "letterbox bars", "letterbox", "letterboxed", "35mm", "film grain"]
            (film / "bible.json").write_text(json.dumps(b_avoid, indent=2) + "\n", encoding="utf-8")
            rc_avoid, _, err_avoid = run_compile_in_process([str(film), "--bible-only"])
            self.assertEqual(rc_avoid, 0, err_avoid)
            rc_avoid_full, _, err_avoid_full = run_compile_in_process([str(film), "--check-only"])
            self.assertEqual(rc_avoid_full, 0, err_avoid_full)

            # letterbox / letterboxed rejected in positive prose fields across bible, setup optics, and shots
            letterbox_cases: list[tuple[str, list[str], callable]] = [
                ("style_tokens_letterbox", ["--bible-only"], lambda b, s: b.__setitem__("style_tokens", "warm key, letterbox ratio")),
                ("loc_geometry_letterboxed", ["--bible-only"], lambda b, s: b["locations"]["workshop"].__setitem__("geometry", "oak bench in letterboxed view")),
                ("loc_desc_letterbox", ["--bible-only"], lambda b, s: b["locations"]["workshop"].__setitem__("description", "quiet letterbox workshop")),
                ("lighting_state_letterboxed", ["--bible-only"], lambda b, s: b["locations"]["workshop"]["lighting_states"].__setitem__("lamp_warm", "steady lamp glow, letterboxed")),
                ("setup_optics_letterbox", ["--check-only"], lambda b, s: b["setups"]["A_WIDE"].__setitem__("optics", "deep focus, letterbox crop")),
                ("shot_start_state_letterbox", ["--check-only"], lambda b, s: s["shots"][0].__setitem__("start_state", "chronometer in letterbox framing")),
                ("shot_action_letterboxed", ["--check-only"], lambda b, s: s["shots"][0].__setitem__("action", "Mara turns in a letterboxed frame")),
            ]
            for label, flags, mutator in letterbox_cases:
                with self.subTest(letterbox=label):
                    b = copy.deepcopy(sample_bible())
                    s = copy.deepcopy(sample_shots())
                    mutator(b, s)
                    (film / "bible.json").write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
                    (film / "shots.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
                    rc, _, err = run_compile_in_process([str(film), *flags])
                    self.assertEqual(rc, 1, f"{label} should fail")
                    self.assertIn("COMPILE ERROR:", err)
                    self.assertIn("format", err.lower())

            # Cast prose checks (FORMAT_TRAP_RE and AGE_TRAP_RE) across all 5 fields
            cast_prose_cases = [
                ("face_prompt", "format", "a woman with dark hair and film grain texture", "film grain"),
                ("face_prompt", "age", "a woman in her thirties with dark hair", "in her thirties"),
                ("gender_noun", "format", "a cinematic woman", "cinematic"),
                ("gender_noun", "age", "a 32-year-old woman", "32-year-old"),
                ("body_prompt", "format", "olive linen apron in 35mm texture", "35mm"),
                ("body_prompt", "age", "olive apron sized for a child", "child"),
                ("wardrobe_token", "format", "the olive apron with film grain weave", "film grain"),
                ("wardrobe_token", "age", "the schoolgirl blazer over charcoal shirt", "schoolgirl"),
                ("voice_descriptor", "format", "warm alto with cinematic reverb", "cinematic"),
                ("voice_descriptor", "age", "bright teenager cadence", "teenager"),
            ]
            for field, trap_kind, bad_val, matched_text in cast_prose_cases:
                with self.subTest(cast_field=field, kind=trap_kind):
                    b = copy.deepcopy(sample_bible())
                    b["cast"]["Mara"][field] = bad_val
                    if field in ("face_prompt", "voice_descriptor"):
                        b["cast"]["Mara_coat"][field] = bad_val
                    (film / "bible.json").write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
                    rc, _, err = run_compile_in_process([str(film), "--bible-only"])
                    self.assertEqual(rc, 1, f"cast {field} {trap_kind} should fail")
                    self.assertIn("cast 'Mara'", err)
                    self.assertIn(field, err)
                    self.assertIn(matched_text, err.lower())

            # Prop prose checks (FORMAT_TRAP_RE and AGE_TRAP_RE) across description and scale_anchor
            prop_prose_cases = [
                ("description", "format", "brass chronometer with letterboxed dial", "letterboxed"),
                ("description", "age", "brass chronometer made for a child", "child"),
                ("scale_anchor", "format", "beside an adult hand on 35mm bench", "35mm"),
                ("scale_anchor", "age", "beside a toddler hand on the bench", "toddler"),
            ]
            for field, trap_kind, bad_val, matched_text in prop_prose_cases:
                with self.subTest(prop_field=field, kind=trap_kind):
                    b = copy.deepcopy(sample_bible())
                    b["props"]["chronometer"][field] = bad_val
                    (film / "bible.json").write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
                    rc, _, err = run_compile_in_process([str(film), "--bible-only"])
                    self.assertEqual(rc, 1, f"prop {field} {trap_kind} should fail")
                    self.assertIn("prop 'chronometer'", err)
                    self.assertIn(field, err)
                    self.assertIn(matched_text, err.lower())

    def test_compile_film_adult_descriptor_and_base_character_voice_parity(self) -> None:
        self.assertTrue(hasattr(compile_film, "ADULT_DESCRIPTOR_RE"))
        for ok_word in ("man", "woman", "male", "female", "gentleman", "lady", "adult", "ADULT"):
            self.assertIsNotNone(compile_film.ADULT_DESCRIPTOR_RE.search(f"a {ok_word} in coat"))
        for bad_word in ("adulthood", "adults", "human", "person"):
            self.assertIsNone(compile_film.ADULT_DESCRIPTOR_RE.search(f"a {bad_word} in coat"))

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            write_project_fixtures(film)

            # Use case 4: "a non-binary adult" + face_prompt with "adult" passes
            b_nb = copy.deepcopy(sample_bible())
            b_nb["cast"]["Mara"]["gender_noun"] = "a non-binary adult"
            b_nb["cast"]["Mara"]["face_prompt"] = "an adult with silver-streaked dark hair, dark eyes, plain background"
            b_nb["cast"]["Mara_coat"]["gender_noun"] = "a non-binary adult"
            b_nb["cast"]["Mara_coat"]["face_prompt"] = b_nb["cast"]["Mara"]["face_prompt"]
            (film / "bible.json").write_text(json.dumps(b_nb, indent=2) + "\n", encoding="utf-8")
            ok_b = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(ok_b.returncode, 0, ok_b.stderr)
            ok_full = run_py("compile_film.py", str(film), "--check-only")
            self.assertEqual(ok_full.returncode, 0, ok_full.stderr)

            # face_prompt with only "adulthood", "adults", or "human" fails and names face_prompt only
            for bad_face in (
                "in early adulthood with dark hair, plain background",
                "two adults standing with dark hair, plain background",
                "a human with dark hair, plain background",
            ):
                with self.subTest(bad_face=bad_face):
                    b_bad = copy.deepcopy(b_nb)
                    b_bad["cast"]["Mara"]["face_prompt"] = bad_face
                    b_bad["cast"]["Mara_coat"]["face_prompt"] = bad_face
                    (film / "bible.json").write_text(json.dumps(b_bad, indent=2) + "\n", encoding="utf-8")
                    res = run_py("compile_film.py", str(film), "--bible-only")
                    self.assertEqual(res.returncode, 1)
                    self.assertIn("cast 'Mara'", res.stderr)
                    self.assertIn("face_prompt", res.stderr)
                    self.assertNotIn("gender_noun", res.stderr)

            # gender_noun missing adult descriptor while face_prompt is valid names gender_noun only
            b_bad_gn = copy.deepcopy(b_nb)
            b_bad_gn["cast"]["Mara"]["gender_noun"] = "a human in adulthood"
            (film / "bible.json").write_text(json.dumps(b_bad_gn, indent=2) + "\n", encoding="utf-8")
            res_gn = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_gn.returncode, 1)
            self.assertIn("cast 'Mara'", res_gn.stderr)
            self.assertIn("gender_noun", res_gn.stderr)
            self.assertNotIn("face_prompt", res_gn.stderr)

            # base_character voice_id mismatch -> error names both cast keys, base_character, and voice_id
            b_vid_diff = copy.deepcopy(sample_bible())
            b_vid_diff["cast"]["Mara_coat"]["voice_id"] = "ICL_en_male_henry1"
            (film / "bible.json").write_text(json.dumps(b_vid_diff, indent=2) + "\n", encoding="utf-8")
            res_vid = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_vid.returncode, 1)
            self.assertIn("Mara", res_vid.stderr)
            self.assertIn("Mara_coat", res_vid.stderr)
            self.assertIn("base_character", res_vid.stderr)
            self.assertIn("voice_id", res_vid.stderr)

            # base_character missing voice_id vs non-empty -> mismatch (missing == "")
            b_vid_missing = copy.deepcopy(sample_bible())
            del b_vid_missing["cast"]["Mara_coat"]["voice_id"]
            (film / "bible.json").write_text(json.dumps(b_vid_missing, indent=2) + "\n", encoding="utf-8")
            res_vid_m = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_vid_m.returncode, 1)
            self.assertIn("Mara", res_vid_m.stderr)
            self.assertIn("Mara_coat", res_vid_m.stderr)
            self.assertIn("voice_id", res_vid_m.stderr)

            # base_character voice_descriptor mismatch -> error names both cast keys, base_character, and voice_descriptor
            b_vdesc_diff = copy.deepcopy(sample_bible())
            b_vdesc_diff["cast"]["Mara_coat"]["voice_descriptor"] = "sharp soprano, rapid pace"
            (film / "bible.json").write_text(json.dumps(b_vdesc_diff, indent=2) + "\n", encoding="utf-8")
            res_vdesc = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_vdesc.returncode, 1)
            self.assertIn("Mara", res_vdesc.stderr)
            self.assertIn("Mara_coat", res_vdesc.stderr)
            self.assertIn("base_character", res_vdesc.stderr)
            self.assertIn("voice_descriptor", res_vdesc.stderr)

            # Equal after strip passes
            b_strip = copy.deepcopy(sample_bible())
            b_strip["cast"]["Mara_coat"]["voice_id"] = "  ICL_en_female_erica  "
            b_strip["cast"]["Mara_coat"]["voice_descriptor"] = "  warm alto, unhurried cadence, quiet crisp diction  "
            (film / "bible.json").write_text(json.dumps(b_strip, indent=2) + "\n", encoding="utf-8")
            res_strip = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_strip.returncode, 0, res_strip.stderr)

    def test_compile_film_deeply_nested_json_reports_file_without_traceback(self) -> None:
        for fname in ("production.json", "bible.json"):
            with self.subTest(deep=fname), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
                write_project_fixtures(film)
                (film / fname).write_text("[" * 1_000_000, encoding="utf-8")
                for extra in (["--bible-only"], ["--check-only"], []):
                    res = run_py("compile_film.py", str(film), *extra)
                    self.assertEqual(res.returncode, 1, f"{fname} {extra}: {res.stderr[-300:]}")
                    self.assertNotIn("Traceback", res.stderr)
                    self.assertIn("COMPILE ERROR:", res.stderr)
                    self.assertIn(f"{fname} is not valid JSON: nesting is too deep", res.stderr)

    def test_compile_film_base_character_group_key_is_exact_string(self) -> None:
        def extra_cast(base1: object, base2: object, **second: str) -> dict:
            bible = copy.deepcopy(sample_bible())
            for key, base in (("Extra1", base1), ("Extra2", base2)):
                entry = copy.deepcopy(bible["cast"]["Mara"])
                entry["base_character"] = base
                entry["face_prompt"] = "an adult with grey eyes, plain background"
                entry["voice_id"] = "ICL_en_female_erica"
                entry["voice_descriptor"] = "warm alto, unhurried cadence, quiet crisp diction"
                if key == "Extra2":
                    entry.update(second)
                bible["cast"][key] = entry
            return bible

        different = {
            "face_prompt": "an adult with green eyes, plain background",
            "voice_id": "ICL_en_male_henry1",
            "voice_descriptor": "sharp soprano, rapid pace",
        }
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            write_project_fixtures(film)

            def bible_only(bible: dict) -> subprocess.CompletedProcess[str]:
                (film / "bible.json").write_text(json.dumps(bible, indent=2) + "\n", encoding="utf-8")
                return run_py("compile_film.py", str(film), "--bible-only")

            # An explicit empty string is its own group key and is not replaced by the cast key.
            for field, value in different.items():
                with self.subTest(empty_group=field):
                    res = bible_only(extra_cast("", "", **{field: value}))
                    self.assertEqual(res.returncode, 1, res.stderr)
                    self.assertIn("Extra1", res.stderr)
                    self.assertIn("Extra2", res.stderr)
                    self.assertIn(field, res.stderr)

            # An exact string is not stripped: "Quill" and " Quill" are separate groups.
            for field, value in different.items():
                with self.subTest(unstripped_group=field):
                    res = bible_only(extra_cast("Quill", " Quill", **{field: value}))
                    self.assertEqual(res.returncode, 0, res.stderr)

            # A missing or null base_character falls back to the cast key: no cross-entry check.
            for base in (None, "missing"):
                with self.subTest(fallback=base):
                    bible = extra_cast(base, base, **different)
                    if base == "missing":
                        for key in ("Extra1", "Extra2"):
                            del bible["cast"][key]["base_character"]
                    res = bible_only(bible)
                    self.assertEqual(res.returncode, 0, res.stderr)

    def test_compile_film_voice_id_membership_and_empty_enum_options(self) -> None:
        # 1. voiceover_post with enum voice_options: invalid voice_id caught in --bible-only and reported once in full compile
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post").returncode,
                0,
            )
            b = copy.deepcopy(sample_bible())
            b["cast"]["Mara"]["voice_id"] = "bogus_voice_xyz"
            b["cast"]["Mara_coat"]["voice_id"] = "bogus_voice_xyz"
            shots = copy.deepcopy(sample_shots())
            script = SAMPLE_SCRIPT + "Mara: Keep the lantern steady.\n"
            shots["shots"][1]["dialogue"] = [
                {"speaker": "Mara", "delivery": "quiet", "words": "Keep the lantern steady."}
            ]
            write_project_fixtures(film, bible=b, shots=shots, script=script)

            res_b = run_py("compile_film.py", str(film), "--bible-only")
            self.assertEqual(res_b.returncode, 1)
            self.assertIn("cast 'Mara'", res_b.stderr)
            self.assertIn("bogus_voice_xyz", res_b.stderr)

            # Full compile with Mara speaking twice reports Mara's invalid voice_id exactly once
            res_full = run_py("compile_film.py", str(film), "--check-only")
            self.assertEqual(res_full.returncode, 1)
            mara_vid_lines = [
                ln for ln in res_full.stderr.splitlines() if "cast 'Mara'" in ln and "bogus_voice_xyz" in ln
            ]
            self.assertEqual(len(mara_vid_lines), 1, f"expected Mara invalid voice_id once:\n{res_full.stderr}")

        # 2. native_dialogue and silent_strip skip voice_id membership check
        for mode in ("native_dialogue", "silent_strip"):
            with self.subTest(audio_mode=mode), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                self.assertEqual(
                    run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", mode).returncode,
                    0,
                )
                b = copy.deepcopy(sample_bible())
                b["cast"]["Mara"]["voice_id"] = "any_arbitrary_voice"
                b["cast"]["Mara_coat"]["voice_id"] = "any_arbitrary_voice"
                shots = sample_shots()
                if mode == "silent_strip":
                    shots["shots"][0]["dialogue"] = []
                write_project_fixtures(film, bible=b, shots=shots)
                res_b = run_py("compile_film.py", str(film), "--bible-only")
                self.assertEqual(res_b.returncode, 0, res_b.stderr)
                res_full = run_py("compile_film.py", str(film), "--check-only")
                self.assertEqual(res_full.returncode, 0, res_full.stderr)

        # 3. Use case 5: voice model whose voice param has NO enum options accepts non-empty voice_id and rejects empty voice_id
        for voice_param_spec in (
            {"name": "voice", "type": "string", "required": True},
            {"name": "voice", "type": "enum", "required": True, "options": []},
        ):
            with self.subTest(voice_param=voice_param_spec), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                self.assertEqual(
                    run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", "voiceover_post").returncode,
                    0,
                )
                models_doc = build_models_doc()
                models_doc["models"]["custom-tts"] = {
                    "model": "custom-tts",
                    "server_id": "sv7",
                    "version_hash": "v1",
                    "raw": {
                        "id": "custom-tts",
                        "server_id": "sv7",
                        "output": "audio",
                        "params": [
                            voice_param_spec,
                            {"name": "text", "type": "string", "required": True},
                        ],
                    },
                }
                models_doc["defaults"]["voice"] = "custom-tts"

                b = copy.deepcopy(sample_bible())
                b["cast"]["Mara"]["voice_id"] = "freeform_custom_voice_42"
                b["cast"]["Mara_coat"]["voice_id"] = "freeform_custom_voice_42"
                write_project_fixtures(film, bible=b, models_doc=models_doc)

                ok_b = run_py("compile_film.py", str(film), "--bible-only")
                self.assertEqual(ok_b.returncode, 0, ok_b.stderr)
                ok_full = run_py("compile_film.py", str(film), "--json")
                self.assertEqual(ok_full.returncode, 0, ok_full.stderr)
                req_doc = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))
                vo_reqs = [r for r in req_doc["requests"] if r["kind"] == "voice"]
                self.assertEqual(len(vo_reqs), 1)
                self.assertEqual(vo_reqs[0]["params"]["voice"], "freeform_custom_voice_42")

                # Empty voice_id on a speaker still fails with COMPILE ERROR
                b_empty = copy.deepcopy(b)
                b_empty["cast"]["Mara"]["voice_id"] = ""
                b_empty["cast"]["Mara_coat"]["voice_id"] = ""
                (film / "bible.json").write_text(json.dumps(b_empty, indent=2) + "\n", encoding="utf-8")
                bad_empty = run_py("compile_film.py", str(film), "--check-only")
                self.assertEqual(bad_empty.returncode, 1)
                self.assertIn("COMPILE ERROR:", bad_empty.stderr)
                self.assertIn("Mara", bad_empty.stderr)
                self.assertIn("voice_id", bad_empty.stderr)

    def test_compile_film_missing_voice_fields_reported_once_per_cast_key(self) -> None:
        shots = copy.deepcopy(sample_shots())
        script = SAMPLE_SCRIPT + "Mara: Mind the tide.\nMara: Keep the lantern steady.\n"
        shots["shots"][0]["dialogue"].append(
            {"speaker": "Mara", "delivery": "low", "words": "Mind the tide."}
        )
        shots["shots"][1]["dialogue"] = [
            {"speaker": "Mara", "delivery": "quiet", "words": "Keep the lantern steady."}
        ]
        cases = (
            ("voiceover_post", "voice_id", "cast 'Mara' missing voice_id required for voiceover_post"),
            (
                "native_dialogue",
                "voice_descriptor",
                "cast 'Mara' missing non-empty voice_descriptor required for native_dialogue",
            ),
        )
        for mode, field, message in cases:
            with self.subTest(audio_mode=mode), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                self.assertEqual(
                    run_py("new_film.py", str(film), "--title", "Harbor", "--audio-mode", mode).returncode, 0
                )
                b = copy.deepcopy(sample_bible())
                b["cast"]["Mara"][field] = ""
                b["cast"]["Mara_coat"][field] = ""
                write_project_fixtures(film, bible=b, shots=shots, script=script)
                for extra in (["--check-only"], []):
                    res = run_py("compile_film.py", str(film), *extra)
                    self.assertEqual(res.returncode, 1, f"{mode} {extra}: {res.stderr}")
                    hits = [ln for ln in res.stderr.splitlines() if message in ln]
                    self.assertEqual(len(hits), 1, f"{mode} {extra} expected one report:\n{res.stderr}")

    def test_directorial_vision_banned_tokens_and_director_verification_doc(self) -> None:
        dv_path = ROOT / "skills" / "film-studio" / "references" / "directorial-vision.md"
        lines = dv_path.read_text(encoding="utf-8").splitlines()
        col_header = "Banned Tokens (Rejected by `compile_film.py`)"
        header_idx: int | None = None
        col_idx: int | None = None
        for idx, line in enumerate(lines):
            if line.strip().startswith("|") and col_header in line:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if col_header in cells:
                    header_idx = idx
                    col_idx = cells.index(col_header)
                    break
        self.assertIsNotNone(header_idx, f"missing table column {col_header!r} in directorial-vision.md")
        assert header_idx is not None and col_idx is not None

        tokens: list[str] = []
        for line in lines[header_idx + 1 :]:
            stripped = line.strip()
            if not stripped.startswith("|"):
                break
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(set(c) <= {"-", ":", " "} and c for c in cells):
                continue
            self.assertLess(col_idx, len(cells), f"malformed table row: {line!r}")
            tokens.extend(re.findall(r"`([^`]+)`", cells[col_idx]))

        self.assertGreater(len(tokens), 0, "no backtick tokens found in Banned Tokens column")
        self.assertIn("letterbox", tokens)
        for tok in tokens:
            self.assertIsNotNone(
                compile_film.FORMAT_TRAP_RE.search(tok),
                f"directorial-vision.md lists banned token {tok!r} not matched by FORMAT_TRAP_RE",
            )

        # agents/director.md must end with a verification command using --bible-only
        director_text = (ROOT / "agents" / "director.md").read_text(encoding="utf-8")
        self.assertIn("## Verification", director_text)
        non_empty_lines = [ln.strip() for ln in director_text.splitlines() if ln.strip()]
        # Strip closing markdown code fence if present so the final command line is checked
        last_cmd_line = non_empty_lines[-2] if non_empty_lines[-1] == "```" else non_empty_lines[-1]
        self.assertIn("compile_film.py", last_cmd_line)
        self.assertIn("--bible-only", last_cmd_line)


class PromptStagingTest(unittest.TestCase):
    """Phase 3: start-frame prompt staging, axis phrase, setup fields, eyeline, light journey."""

    def _compile(
        self,
        bible: dict | None = None,
        shots: dict | None = None,
        *flags: str,
        audio_mode: str | None = None,
        script: str = SAMPLE_SCRIPT,
    ) -> tuple[int, str, dict]:
        """Compile in a temp film dir. Return (rc, stderr, requests_by_id)."""
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            new_args = ["--audio-mode", audio_mode] if audio_mode else []
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor", *new_args).returncode, 0)
            write_project_fixtures(film, bible, shots, script)
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = compile_film.main([str(film), *flags])
            by_id: dict = {}
            req_path = film / "build" / "requests.json"
            if rc == 0 and "--check-only" not in flags and req_path.is_file():
                by_id = {r["id"]: r for r in json.loads(req_path.read_text(encoding="utf-8"))["requests"]}
            return rc, err_buf.getvalue(), by_id

    def _ok(self, bible: dict | None = None, shots: dict | None = None, **kw: object) -> dict:
        rc, err, by_id = self._compile(bible, shots, **kw)
        self.assertEqual(rc, 0, err)
        return by_id

    # Task 1: start-frame prompt

    def test_composited_start_frame_prompt_is_staged(self) -> None:
        shots = sample_shots()
        shots["shots"][1]["dialogue"] = [
            {"speaker": "Mara", "delivery": "quiet, measured", "words": "You came before the tide turned."}
        ]
        script = SAMPLE_SCRIPT + "Mara: You came before the tide turned.\n"
        by_id = self._ok(None, shots, audio_mode="native_dialogue", script=script)
        start = by_id["ka02_start"]["params"]["prompt"]
        video = by_id["ka02"]["params"]["prompt"]
        self.assertIn("Start state: Mara's fingers hovering two inches above the open brass chronometer lid.", start)
        self.assertIn("Avoid:", start)
        for banned in ("camera", "Action:", "Dialogue:", "slides it into the bench drawer", "quiet room acoustics"):
            self.assertNotIn(banned, start)
        positions = [start.index(s) for s in ("Setting:", "Geometry:", "Cast:", "Setup C_CU_MARA:", "Start state:", "Avoid:")]
        self.assertEqual(positions, sorted(positions))
        self.assertTrue(start.startswith("full-frame 16:9 image filling the entire frame edge to edge"))
        self.assertIn("dawn", start)
        self.assertTrue(start.index("Setup C_CU_MARA:") < start.index(". Start state:"))
        for kept in ("camera slow motivated dolly push-in", "Action:", "Dialogue:", "quiet room acoustics"):
            self.assertIn(kept, video)

    def test_composited_i2v_requires_start_state(self) -> None:
        for label, value in (("blank", "   "), ("missing", None)):
            with self.subTest(case=label):
                shots = sample_shots()
                if value is None:
                    del shots["shots"][1]["start_state"]
                else:
                    shots["shots"][1]["start_state"] = value
                rc, err, _ = self._compile(None, shots, "--check-only")
                self.assertEqual(rc, 1)
                self.assertIn("shot 'ka02' field start_state is required for composited_i2v", err)

    def test_start_frame_prompt_over_limit_names_shot(self) -> None:
        shots = sample_shots()
        shots["shots"][1]["start_state"] = "Mara's fingers rest on the brass lid. " * 40
        rc, err, _ = self._compile(None, shots, "--check-only")
        self.assertEqual(rc, 1)
        self.assertRegex(err, r"shot 'ka02' start-frame prompt is \d+ chars \(limit 1400\)")

    def test_axis_phrase_only_when_cast_matches_axis_owner(self) -> None:
        by_id = self._ok()
        self.assertIn("Mara holds screen-left", by_id["ka01"]["params"]["prompt"])
        self.assertIn("Mara holds screen-left", by_id["ka02_start"]["params"]["prompt"])
        self.assertNotIn("Mara on screen-left", by_id["ka01"]["params"]["prompt"])

        shots = sample_shots()
        shots["shots"][0]["primary_subject"] = "Visitor"
        shots["shots"][0]["secondary_cast"] = []
        shots["shots"][1]["primary_subject"] = "Mara_coat"
        by_id = self._ok(None, shots)
        self.assertNotIn("holds screen-left", by_id["ka01"]["params"]["prompt"])
        self.assertNotIn("screen-left", by_id["ka01"]["params"]["prompt"].split("Setup A_WIDE:")[1])
        self.assertIn("Mara holds screen-left", by_id["ka02"]["params"]["prompt"])
        self.assertIn("Mara holds screen-left", by_id["ka02_start"]["params"]["prompt"])

        shots = sample_shots()
        shots["shots"][0]["primary_subject"] = "Visitor"
        shots["shots"][0]["secondary_cast"] = ["Mara_coat"]
        by_id = self._ok(None, shots)
        self.assertIn("Mara holds screen-left", by_id["ka01"]["params"]["prompt"])

        shots = sample_shots()
        shots["shots"][0]["primary_subject"] = ""
        shots["shots"][0]["secondary_cast"] = []
        by_id = self._ok(None, shots)
        self.assertNotIn("holds screen-left", by_id["ka01"]["params"]["prompt"])

    def test_axis_owner_not_in_cast_gives_no_axis_phrase(self) -> None:
        bible = sample_bible()
        shots = sample_shots()
        for setup in bible["setups"].values():
            setup["axis_owner"] = "the brass lamp"
        shots["scenes"][0]["axis_owner"] = "the brass lamp"
        by_id = self._ok(bible, shots)
        self.assertNotIn("holds screen-left", by_id["ka01"]["params"]["prompt"])
        self.assertNotIn("None", by_id["ka01"]["params"]["prompt"])

    def test_axis_match_helper_resolves_base_character(self) -> None:
        cast = sample_bible()["cast"]
        self.assertTrue(compile_film.matches_axis_owner("Mara_coat", "Mara", cast))
        self.assertTrue(compile_film.matches_axis_owner("Mara", "Mara", cast))
        self.assertFalse(compile_film.matches_axis_owner("Visitor", "Mara", cast))
        self.assertTrue(compile_film.matches_axis_owner("Visitor", "Visitor", cast))
        self.assertFalse(compile_film.matches_axis_owner("Mara", "the brass lamp", cast))
        explicit_null = {"Solo": {"base_character": None}}
        self.assertTrue(compile_film.matches_axis_owner("Solo", "Solo", explicit_null))

    def test_start_request_hash_ignores_video_only_fields(self) -> None:
        def shots_doc() -> dict:
            shots = sample_shots()
            shots["shots"].append(
                {
                    "id": "ka03",
                    "scene_id": "sc01",
                    "setup": "A_WIDE",
                    "lighting_state": "dawn_cool",
                    "mode": "i2v",
                    "initial_frame": "plates/workshop_wide.png",
                    "duration": 4,
                    "camera_move": "locked_still",
                    "primary_subject": "",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "empty oak workbench lit by pale blue dawn fill",
                    "action": "raindrops slide steadily down the tall window glass",
                    "dialogue": [],
                }
            )
            shots["shots"].append(
                dict(shots["shots"][2], id="ka04", mode="chain", chain_from="ka03", initial_frame="")
            )
            return shots

        base = self._ok(None, shots_doc())
        self.assertNotIn("ka01_start", base)
        self.assertNotIn("ka03_start", base)
        self.assertNotIn("ka04_start", base)
        changed_doc = shots_doc()
        changed_doc["shots"][1]["action"] = "Mara closes the brass chronometer lid and rests her hand on it"
        changed_doc["shots"][1]["camera_move"] = "pull_back"
        changed = self._ok(None, changed_doc)
        self.assertEqual(changed["ka02_start"]["hash"], base["ka02_start"]["hash"])
        self.assertNotEqual(changed["ka02"]["hash"], base["ka02"]["hash"])
        for sid in ("ka01", "ka03", "ka04"):
            self.assertEqual(changed[sid]["hash"], base[sid]["hash"])


    # Task 2: scene and setup fields, optics, eyeline, light journey

    def test_scene_axis_owner_must_be_non_empty_string(self) -> None:
        for label, value in (("missing", None), ("empty", "  "), ("int", 7)):
            with self.subTest(case=label):
                shots = sample_shots()
                if value is None:
                    del shots["scenes"][0]["axis_owner"]
                else:
                    shots["scenes"][0]["axis_owner"] = value
                rc, err, _ = self._compile(None, shots, "--check-only")
                self.assertEqual(rc, 1)
                self.assertIn("scene 'sc01' field axis_owner must be a non-empty string", err)

    def test_setup_fields_are_validated_in_bible_only(self) -> None:
        def setter(setup_id: str, field: str, value: object):
            def mutate(b: dict) -> None:
                if value is None:
                    b["setups"][setup_id].pop(field, None)
                else:
                    b["setups"][setup_id][field] = value

            return mutate

        cases = [
            ("location_missing", "location", None),
            ("location_empty", "location", " "),
            ("location_int", "location", 5),
            ("plate_key_int", "plate_key", 5),
            ("optics_list", "optics", ["deep focus"]),
            ("optics_format", "optics", "deep focus, letterbox crop"),
            ("scale_missing", "scale", None),
            ("scale_unknown", "scale", "XL"),
            ("scale_int", "scale", 5),
            ("angle_missing", "angle", None),
            ("angle_unknown", "angle", "dutch"),
            ("angle_int", "angle", 3),
            ("axis_owner_missing", "axis_owner", None),
            ("axis_owner_empty", "axis_owner", ""),
            ("axis_owner_int", "axis_owner", 7),
            ("framing_missing", "framing", None),
            ("framing_blank", "framing", "  "),
            ("framing_list", "framing", ["wide"]),
            ("framing_format", "framing", "wide shot in 35mm look"),
            ("framing_age", "framing", "wide shot of a 12-year-old boy"),
            ("framing_vanish", "framing", "wide shot as Mara vanishes"),
            ("eyeline_unknown", "eyeline", "up"),
            ("eyeline_int", "eyeline", 3),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor").returncode, 0)
            write_project_fixtures(film)
            for label, field, value in cases:
                with self.subTest(case=label):
                    b = sample_bible()
                    setter("A_WIDE", field, value)(b)
                    (film / "bible.json").write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
                    err_buf = io.StringIO()
                    with contextlib.redirect_stderr(err_buf), contextlib.redirect_stdout(io.StringIO()):
                        rc = compile_film.main([str(film), "--bible-only"])
                    err = err_buf.getvalue()
                    self.assertEqual(rc, 1, f"{label} should fail")
                    self.assertTrue(
                        any("setup 'A_WIDE'" in ln and field in ln for ln in err.splitlines()),
                        f"{label}: no error names setup and field {field}: {err}",
                    )

    def test_setup_type_error_stops_before_shot_loop(self) -> None:
        bible = sample_bible()
        bible["setups"]["A_WIDE"]["scale"] = 5
        shots = sample_shots()
        shots["shots"][0]["lighting_state"] = "no_such_state"
        rc, err, _ = self._compile(bible, shots, "--check-only")
        self.assertEqual(rc, 1)
        self.assertIn("setup 'A_WIDE' field scale must be a string", err)
        self.assertNotIn("no_such_state", err)

    def test_valid_optional_setup_fields_pass(self) -> None:
        bible = sample_bible()
        del bible["setups"]["A_WIDE"]["optics"]
        del bible["setups"]["A_WIDE"]["plate_key"]
        bible["setups"]["A_WIDE"]["axis_owner"] = "Mara"
        bible["setups"]["C_CU_MARA"]["eyeline"] = "screen_right"
        rc, err, _ = self._compile(bible, None, "--bible-only")
        self.assertEqual(rc, 0, err)

    def test_empty_optics_leaves_no_empty_sentence(self) -> None:
        for label, value in (("missing", None), ("blank", "  ")):
            with self.subTest(case=label):
                bible = sample_bible()
                if value is None:
                    del bible["setups"]["A_WIDE"]["optics"]
                else:
                    bible["setups"]["A_WIDE"]["optics"] = value
                prompt = self._ok(bible)["ka01"]["params"]["prompt"]
                self.assertNotIn(". .", prompt)
                self.assertIn("natural skin texture. Setting:", prompt)

    def test_setup_slot_has_no_blank_parts(self) -> None:
        prompt = self._ok()["ka01"]["params"]["prompt"]
        self.assertNotIn(", ,", prompt)
        self.assertIn("Setup A_WIDE: WS, eye_level, wide two-shot across the oak workbench, Mara seated at the bench end nearest the lamp, Mara holds screen-left,", prompt)

    def test_eyeline_phrase_and_check(self) -> None:
        bible = sample_bible()
        bible["setups"]["C_CU_MARA"]["eyeline"] = "screen_right"
        by_id = self._ok(bible)
        for pid in ("ka02", "ka02_start"):
            self.assertIn("looking toward screen-right", by_id[pid]["params"]["prompt"].split("Setup C_CU_MARA:")[1])

        bible["setups"]["C_CU_MARA"]["eyeline"] = "screen_left"
        rc, err, _ = self._compile(bible, None, "--check-only")
        self.assertEqual(rc, 1)
        self.assertIn("shot 'ka02' setup 'C_CU_MARA' field eyeline must be screen_right", err)

        # base_character match: Mara_coat as primary also owns the axis
        shots = sample_shots()
        shots["shots"][1]["primary_subject"] = "Mara_coat"
        rc, err, _ = self._compile(bible, shots, "--check-only")
        self.assertEqual(rc, 1)
        self.assertIn("shot 'ka02' setup 'C_CU_MARA' field eyeline must be screen_right", err)

        # non-owner primary subject needs screen_left
        shots = sample_shots()
        shots["shots"][1]["primary_subject"] = "Visitor"
        bible["setups"]["C_CU_MARA"]["eyeline"] = "screen_right"
        rc, err, _ = self._compile(bible, shots, "--check-only")
        self.assertEqual(rc, 1)
        self.assertIn("shot 'ka02' setup 'C_CU_MARA' field eyeline must be screen_left", err)
        bible["setups"]["C_CU_MARA"]["eyeline"] = "screen_left"
        rc, err, _ = self._compile(bible, shots, "--check-only")
        self.assertEqual(rc, 0, err)

    def test_eyeline_check_skips_wide_scale_and_empty_primary(self) -> None:
        bible = sample_bible()
        bible["setups"]["A_WIDE"]["eyeline"] = "screen_left"
        by_id = self._ok(bible)
        self.assertIn("looking toward screen-left", by_id["ka01"]["params"]["prompt"])

        bible = sample_bible()
        bible["setups"]["C_CU_MARA"]["eyeline"] = "screen_left"
        shots = sample_shots()
        shots["shots"][1]["primary_subject"] = ""
        self._ok(bible, shots)

    LIGHT_FAILING = [
        "sunlight sweeps across the bench",
        "the lamp's glow creeps toward the door",
        "a shaft of light travels down the wall",
        "sunlight from the window slowly sweeps across the floor",
        "the light slowly rises",
        "The light is moving across the bench",
        "Light from the lamp creeps up the wall",
        "the shadows of the trees sweep across the floor",
        "Through the window sunlight sweeps across the bench",
        "the glow keeps rising",
    ]
    LIGHT_PASSING = [
        "Mara rises from the bench",
        "the lamp light stays steady while Mara rises",
        "Mara stands in the light, then rises",
        "From the shadows Mara rises",
        "The light catches Mara rising from the bench",
        "In the light of dawn Mara rises",
        "In the pale light of dawn Mara rises",
        "Mara steps out of the shadow and rises",
        "Mara rises into the warm light",
        "Under the lamplight Mara sweeps the floor",
        "The light holds steady as Mara rises",
    ]

    def test_light_journey_match_unit(self) -> None:
        for text in self.LIGHT_FAILING:
            with self.subTest(text=text):
                self.assertIsNotNone(compile_film._light_journey_match(text))
        for text in self.LIGHT_PASSING:
            with self.subTest(text=text):
                self.assertIsNone(compile_film._light_journey_match(text))
        self.assertEqual(
            compile_film._light_journey_match("The light is moving across the bench"),
            "light is moving across",
        )

    def test_light_journey_check_on_action_and_start_state(self) -> None:
        for field in ("action", "start_state"):
            for text in self.LIGHT_FAILING:
                with self.subTest(field=field, text=text):
                    shots = sample_shots()
                    shots["shots"][0][field] = text
                    rc, err, _ = self._compile(None, shots, "--check-only")
                    self.assertEqual(rc, 1)
                    self.assertIn(f"shot 'ka01' field {field} uses light travel", err)
            for text in self.LIGHT_PASSING:
                with self.subTest(field=field, text=text):
                    shots = sample_shots()
                    shots["shots"][0][field] = text
                    rc, err, _ = self._compile(None, shots, "--check-only")
                    self.assertEqual(rc, 0, err)

    def test_shot_text_fields_reject_null_and_wrong_types(self) -> None:
        for field in ("start_state", "action"):
            for label, value in (("null", None), ("int", 7), ("list", ["a"])):
                with self.subTest(field=field, case=label):
                    shots = sample_shots()
                    shots["shots"][1][field] = value
                    rc, err, _ = self._compile(None, shots, "--check-only")
                    self.assertEqual(rc, 1)
                    if value is None:
                        expected = (
                            "shot 'ka02' field start_state is required for composited_i2v"
                            if field == "start_state"
                            else "shot 'ka02' missing action"
                        )
                    else:
                        expected = f"shot 'ka02' field {field} must be a string"
                    self.assertIn(expected, err)
        for label, value in (("null", None), ("missing", "")):
            with self.subTest(field="start_state", case=f"optional_{label}"):
                shots = sample_shots()
                if value is None:
                    shots["shots"][0]["start_state"] = None
                else:
                    del shots["shots"][0]["start_state"]
                by_id = self._ok(None, shots)
                self.assertNotIn("None", by_id["ka01"]["params"]["prompt"])

    def test_null_optional_setup_fields_are_absent(self) -> None:
        bible = sample_bible()
        shots = sample_shots()
        setup = bible["setups"]["A_WIDE"]
        setup["plate_key"] = None
        setup["optics"] = None
        setup["eyeline"] = None
        shots["shots"][0]["mode"] = "t2v"
        shots["shots"][0]["primary_subject"] = ""
        shots["shots"][0]["secondary_cast"] = []
        by_id = self._ok(bible, shots)
        self.assertNotIn("None", by_id["ka01"]["params"]["prompt"])
        self.assertNotIn("looking toward", by_id["ka01"]["params"]["prompt"])

        # null plate_key must not resolve to a plate that is literally named "None"
        bible = sample_bible()
        bible["locations"]["workshop"]["plates"]["None"] = "plates/workshop_wide.png"
        bible["setups"]["A_WIDE"]["plate_key"] = None
        rc, err, _ = self._compile(bible, sample_shots(), "--check-only")
        self.assertEqual(rc, 1)
        self.assertIn("shot 'ka01' requires a valid location plate for setup 'A_WIDE'", err)

    def test_start_state_edit_changes_only_its_start_frame_request(self) -> None:
        def shots_doc() -> dict:
            shots = sample_shots()
            shots["shots"].append(
                {
                    "id": "ka03",
                    "scene_id": "sc01",
                    "setup": "A_WIDE",
                    "lighting_state": "dawn_cool",
                    "mode": "i2v",
                    "initial_frame": "plates/workshop_wide.png",
                    "duration": 4,
                    "camera_move": "locked_still",
                    "primary_subject": "",
                    "secondary_cast": [],
                    "props": [],
                    "start_state": "empty oak workbench lit by pale blue dawn fill",
                    "action": "raindrops slide steadily down the tall window glass",
                    "dialogue": [],
                }
            )
            shots["shots"].append(
                dict(shots["shots"][2], id="ka04", mode="chain", chain_from="ka03", initial_frame="")
            )
            return shots

        base = self._ok(None, shots_doc())
        changed_doc = shots_doc()
        changed_doc["shots"][1]["start_state"] = "Mara's fingers hovering one inch above the open brass chronometer lid"
        changed = self._ok(None, changed_doc)
        self.assertNotEqual(changed["ka02_start"]["hash"], base["ka02_start"]["hash"])
        self.assertNotEqual(changed["ka02_start"]["params"]["prompt"], base["ka02_start"]["params"]["prompt"])
        for sid in ("ka01", "ka03", "ka04"):
            self.assertEqual(changed[sid], base[sid], sid)


    # Task 3: prompt hygiene and docs

    def test_compiled_prompts_are_free_of_blank_axis_and_people_in_geometry(self) -> None:
        bible = sample_bible()
        by_id = self._ok(bible)
        self.assertLessEqual({"ka01", "ka02_start", "ka02"}, set(by_id))
        cast_keys = list(bible["cast"])
        for rid in ("ka01", "ka02_start", "ka02"):
            prompt = by_id[rid]["params"]["prompt"]
            self.assertNotIn("None on screen-left", prompt)
            self.assertNotIn(", ,", prompt)
            geometry = prompt.split("Geometry: ")[1].split(" Cast:")[0]
            for key in cast_keys:
                self.assertNotRegex(geometry, rf"\b{re.escape(key)}\b", f"{rid} geometry names cast {key}")

    def test_phase3_docs_describe_setup_schema_and_people_free_geometry(self) -> None:
        cin = (ROOT / "skills" / "film-studio" / "references" / "cinematic-language.md").read_text(encoding="utf-8")
        for field in ("location", "plate_key", "optics", "scale", "angle", "axis_owner", "framing", "eyeline"):
            self.assertRegex(cin, rf"(?m)^\|\s*`{field}`\s*\|", f"setup schema row missing for {field}")
        for phrase in ("holds screen-left", "looking toward", "start_state", "WORKSHOP_A_WIDE", "start-frame prompt"):
            self.assertIn(phrase, cin)
        self.assertNotIn("gender-explicit", cin)
        self.assertIn("adult descriptor", cin)

        for rel in ("agents/director.md", "skills/film-studio/references/world-and-cast.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("who owns screen-left", text, rel)
            self.assertIn("people-free", text, rel)
        world = (ROOT / "skills" / "film-studio" / "references" / "world-and-cast.md").read_text(encoding="utf-8")
        self.assertNotIn("Mara seated screen-left", world)
        vision = (ROOT / "skills" / "film-studio" / "references" / "directorial-vision.md").read_text(encoding="utf-8")
        self.assertIn("people-free", vision)

        cine = (ROOT / "agents" / "cinematographer.md").read_text(encoding="utf-8")
        for phrase in ("stillness", "turn", "payoff", "eyeline", "does not check"):
            self.assertIn(phrase, cine)
        shots_cmd = (ROOT / "commands" / "shots.md").read_text(encoding="utf-8")
        self.assertIn("same-setup", shots_cmd)


class ShotInputValidationTest(unittest.TestCase):
    """Phase 4: shot input validation (D9)."""

    def _compile(
        self,
        bible: dict | None = None,
        shots: dict | None = None,
        *flags: str,
        audio_mode: str | None = None,
        script: str = SAMPLE_SCRIPT,
        models_doc: dict | None = None,
        mutate: object | None = None,
        capture: dict | None = None,
        pending: list | None = None,
    ) -> tuple[int, str]:
        """Compile in a temp film dir. Return (rc, stderr). An uncaught exception gives rc -1.

        When capture is a dict and a writing compile succeeds, it receives the requests by id.
        When pending is a list, it receives pending_ids from requests.json."""
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            new_args = ["--audio-mode", audio_mode] if audio_mode else []
            self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor", *new_args).returncode, 0)
            write_project_fixtures(film, bible, shots, script, models_doc=models_doc)
            if mutate is not None:
                mutate(film)
            out_buf, err_buf = io.StringIO(), io.StringIO()
            try:
                with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                    rc = compile_film.main([str(film), *flags])
            except Exception as exc:  # noqa: BLE001
                return -1, f"TRACEBACK {type(exc).__name__}: {exc}"
            req_path = film / "build" / "requests.json"
            if capture is not None and rc == 0 and req_path.is_file():
                doc = json.loads(req_path.read_text(encoding="utf-8"))
                capture.update({r["id"]: r for r in doc["requests"]})
                if pending is not None:
                    pending.extend(doc["pending_ids"])
            return rc, err_buf.getvalue()

    def _assert_error(self, rc: int, err: str, expected: str) -> None:
        self.assertEqual(rc, 1, err)
        self.assertNotIn("TRACEBACK", err)
        self.assertIn(f"COMPILE ERROR: {expected}", err)

    def _assert_ok(self, rc: int, err: str) -> None:
        self.assertEqual(rc, 0, err)

    @staticmethod
    def _extra_shot(sid: str, mode: str, **fields: object) -> dict:
        shot = {
            "id": sid,
            "scene_id": "sc01",
            "setup": "A_WIDE",
            "lighting_state": "dawn_cool",
            "mode": mode,
            "duration": 4,
            "camera_move": "locked_still",
            "move_motivation": "",
            "primary_subject": "",
            "secondary_cast": [],
            "props": [],
            "start_state": "empty oak workbench lit by pale blue dawn fill",
            "action": "raindrops slide steadily down the tall window glass",
            "dialogue": [],
        }
        shot.update(fields)
        return shot

    # Task 1: duplicate keys, UTF-8, shots.json types

    def test_duplicate_json_key_is_rejected_in_every_input_file(self) -> None:
        cases = (
            ("production.json", '"schema_version": 2', "schema_version", ((), ("--check-only",), ("--bible-only",))),
            ("bible.json", '"style_tokens": "x"', "style_tokens", ((), ("--check-only",), ("--bible-only",))),
            ("models.json", '"defaults": {}', "defaults", ((), ("--check-only",), ("--bible-only",))),
            ("shots.json", '"scenes": []', "scenes", ((), ("--check-only",))),
        )
        for name, pair, key, flag_sets in cases:
            for flags in flag_sets:
                with self.subTest(file=name, flags=flags):

                    def mutate(film: Path, name: str = name, pair: str = pair) -> None:
                        text = (film / name).read_text(encoding="utf-8")
                        (film / name).write_text(text.replace("{", "{" + pair + ",", 1), encoding="utf-8")

                    rc, err = self._compile(None, None, *flags, mutate=mutate)
                    self._assert_error(rc, err, f"{name} is not valid JSON: duplicate key '{key}'")

    def test_duplicate_json_key_is_rejected_at_depth(self) -> None:
        def mutate(film: Path) -> None:
            text = (film / "bible.json").read_text(encoding="utf-8")
            self.assertIn('"Mara": {', text)
            (film / "bible.json").write_text(text.replace('"Mara": {', '"Mara": {}, "Mara": {', 1), encoding="utf-8")

        rc, err = self._compile(None, None, "--check-only", mutate=mutate)
        self._assert_error(rc, err, "bible.json is not valid JSON: duplicate key 'Mara'")

    def test_script_with_invalid_utf8_is_a_compile_error(self) -> None:
        def mutate(film: Path) -> None:
            (film / "script.md").write_bytes(b"Mara: \xff\xfe broken\n")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                rc, err = self._compile(None, None, *flags, mutate=mutate)
                self._assert_error(rc, err, "script.md is not valid UTF-8:")

    def test_shots_json_wrong_types_stop_before_the_shot_loop(self) -> None:
        def at(sid_index: int, field: str, value: object):
            def apply(s: dict) -> None:
                s["shots"][sid_index][field] = value

            return apply

        def del_at(sid_index: int, field: str):
            def apply(s: dict) -> None:
                del s["shots"][sid_index][field]

            return apply

        def row(field: str, value: object):
            def apply(s: dict) -> None:
                s["shots"][0]["dialogue"][0][field] = value

            return apply

        def del_row(field: str):
            def apply(s: dict) -> None:
                del s["shots"][0]["dialogue"][0][field]

            return apply

        def scene(field: str, value: object):
            def apply(s: dict) -> None:
                s["scenes"][0][field] = value

            return apply

        cases = [
            ("scenes_not_list", lambda s: s.__setitem__("scenes", {"a": 1}), "shots.json field scenes must be a list of objects"),
            ("scene_not_object", lambda s: s["scenes"].append("sc02"), "shots.json scenes item 1 must be an object"),
            ("shots_not_list", lambda s: s.__setitem__("shots", {"ka01": {}}), "shots.json field shots must be a list of objects"),
            ("shot_not_object", lambda s: s["shots"].append(7), "shots.json shots item 2 must be an object"),
            ("scene_id_int", scene("scene_id", 5), "scene at index 0 field scene_id must be a non-empty string"),
            ("id_int", at(0, "id", 5), "shot at index 0 field id must be a string"),
            ("shot_scene_id_int", at(0, "scene_id", 4), "shot 'ka01' field scene_id must be a string"),
            ("setup_int", at(0, "setup", 5), "shot 'ka01' field setup must be a string"),
            ("mode_int", at(0, "mode", 5), "shot 'ka01' field mode must be a string"),
            ("lighting_state_list", at(0, "lighting_state", []), "shot 'ka01' field lighting_state must be a string"),
            ("camera_move_int", at(0, "camera_move", 1), "shot 'ka01' field camera_move must be a string"),
            ("move_motivation_int", at(0, "move_motivation", 2), "shot 'ka01' field move_motivation must be a string"),
            ("primary_subject_int", at(0, "primary_subject", 5), "shot 'ka01' field primary_subject must be a string or null"),
            ("initial_frame_int", at(0, "initial_frame", 5), "shot 'ka01' field initial_frame must be a string or null"),
            ("chain_from_int", at(0, "chain_from", 5), "shot 'ka01' field chain_from must be a string or null"),
            ("model_int", at(0, "model", 5), "shot 'ka01' field model must be a string or null"),
            ("secondary_cast_str", at(0, "secondary_cast", "Visitor"), "shot 'ka01' field secondary_cast must be a list of strings"),
            ("secondary_cast_item", at(0, "secondary_cast", [1]), "shot 'ka01' field secondary_cast must be a list of strings"),
            ("props_str", at(0, "props", "chronometer"), "shot 'ka01' field props must be a list of strings"),
            ("props_item", at(0, "props", [1]), "shot 'ka01' field props must be a list of strings"),
            ("dialogue_str", at(0, "dialogue", "hello"), "shot 'ka01' field dialogue must be a list of objects"),
            ("dialogue_row_not_object", at(0, "dialogue", ["hello"]), "shot 'ka01' dialogue row 1 must be an object"),
            ("speaker_int", row("speaker", 5), "shot 'ka01' dialogue row 1 field speaker must be a string"),
            ("words_int", row("words", 5), "shot 'ka01' dialogue row 1 field words must be a string"),
            ("delivery_int", row("delivery", 5), "shot 'ka01' dialogue row 1 field delivery must be a string"),
            ("speaker_missing", del_row("speaker"), "shot 'ka01' dialogue row 1 field speaker must be a string"),
            ("words_missing", del_row("words"), "shot 'ka01' dialogue row 1 field words must be a string"),
        ]
        for label, mutate_shots, expected in cases:
            with self.subTest(case=label):
                shots = sample_shots()
                mutate_shots(shots)
                # A later shot with an unknown setup must not be reported: the compile stops first.
                if isinstance(shots.get("shots"), list) and len(shots["shots"]) > 1 and isinstance(shots["shots"][1], dict):
                    shots["shots"][1]["setup"] = "NO_SUCH_SETUP"
                rc, err = self._compile(None, shots, "--check-only")
                self._assert_error(rc, err, expected)
                self.assertNotIn("unknown setup", err)

    def test_shots_json_type_error_in_writing_compile_has_no_traceback(self) -> None:
        shots = sample_shots()
        shots["shots"][0]["dialogue"] = ["hello"]
        rc, err = self._compile(None, shots)
        self._assert_error(rc, err, "shot 'ka01' dialogue row 1 must be an object")

    def test_null_optional_shot_fields_are_accepted(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "t2v", primary_subject=None, initial_frame=None, chain_from=None, model=None))
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_ok(rc, err)

    def test_scene_without_scene_id_names_its_index(self) -> None:
        shots = sample_shots()
        del shots["scenes"][0]["scene_id"]
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "scene at index 0 field scene_id must be a non-empty string")

        shots = sample_shots()
        shots["scenes"].append({"location": "workshop", "axis_owner": "Mara"})
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "scene at index 1 field scene_id must be a non-empty string")

    def test_duplicate_scene_id_is_an_error(self) -> None:
        shots = sample_shots()
        shots["scenes"].append(dict(shots["scenes"][0]))
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "duplicate scene_id 'sc01' at scene index 1")

    # Task 1: t2v, reference files, plates

    def test_t2v_must_not_name_cast(self) -> None:
        expected = "shot 'ka03' mode 't2v' must not name cast (primary_subject, secondary_cast)"
        for label, fields in (
            ("primary", {"primary_subject": "Mara"}),
            ("secondary", {"secondary_cast": ["Visitor"]}),
            ("both", {"primary_subject": "Mara", "secondary_cast": ["Visitor"]}),
        ):
            with self.subTest(case=label):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "t2v", **fields))
                rc, err = self._compile(None, shots, "--check-only")
                self._assert_error(rc, err, expected)
                self.assertEqual(err.count(expected), 1, err)
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "t2v", primary_subject="  ", secondary_cast=[]))
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_ok(rc, err)

    def test_missing_reference_files_are_compile_errors(self) -> None:
        def remove(rel: str):
            def mutate(film: Path) -> None:
                (film / rel).unlink()

            return mutate

        cases = (
            ("r2v_face_plate", "plates/cast_turnaround_01.png", "shot 'ka01' cast 'Mara' field plate"),
            (
                "r2v_location_plate",
                "plates/workshop_wide.png",
                "shot 'ka01' location 'workshop' field plates['wide']",
            ),
            ("r2v_prop_sheet", "plates/prop_chronometer.png", "shot 'ka01' prop 'chronometer' field sheet"),
            (
                "composited_location_plate",
                "plates/workshop_rev.png",
                "shot 'ka02' location 'workshop' field plates['reverse']",
            ),
        )
        for label, rel, entity in cases:
            for flags in ((), ("--check-only",)):
                with self.subTest(case=label, flags=flags):
                    rc, err = self._compile(None, None, *flags, mutate=remove(rel))
                    self._assert_error(rc, err, f"{entity} reference '{rel}' does not exist")

    def test_missing_i2v_initial_frame_is_a_compile_error(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/absent_frame.png"))
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "shot 'ka03' field initial_frame reference 'plates/absent_frame.png' does not exist")

    def test_generated_start_frames_are_exempt_from_the_existence_check(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/ka02_start.png"))
        shots["shots"].append(self._extra_shot("ka04", "chain", chain_from="ka03", primary_subject="Mara"))
        shots["shots"].append(self._extra_shot("ka05", "i2v", initial_frame="plates/ka04_start.png"))
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_ok(rc, err)

        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/ka09_start.png"))
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "shot 'ka03' field initial_frame reference 'plates/ka09_start.png' does not exist")

    def test_reference_path_url_absolute_and_escape_errors_are_kept(self) -> None:
        for label, path, expected in (
            ("url", "https://cdn.example/x.png", "must be a local path, not a URL"),
            ("absolute", "/etc/hostname", "must be relative to the film directory"),
            ("escape", "../outside.png", "escapes the film directory"),
        ):
            with self.subTest(case=label):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
                rc, err = self._compile(None, shots, "--check-only")
                self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' {expected}")
                self.assertNotIn("does not exist", err)

    def test_primary_subject_without_plate_is_an_error_for_r2v_and_composited(self) -> None:
        for label, apply in (
            ("empty", lambda b: b["cast"]["Mara"].__setitem__("plate", "")),
            ("missing", lambda b: b["cast"]["Mara"].pop("plate")),
        ):
            with self.subTest(case=label):
                bible = sample_bible()
                apply(bible)
                rc, err = self._compile(bible, None, "--check-only")
                self._assert_error(rc, err, "shot 'ka01' primary_subject 'Mara' has no plate for mode 'r2v'")
                self.assertIn("COMPILE ERROR: shot 'ka02' primary_subject 'Mara' has no plate for mode 'composited_i2v'", err)

        bible = sample_bible()
        bible["cast"]["Mara"]["plate"] = ""
        shots = sample_shots()
        shots["shots"] = [self._extra_shot("ka01", "i2v", initial_frame="plates/workshop_wide.png", primary_subject="Mara")]
        rc, err = self._compile(bible, shots, "--check-only", script=NO_DIALOGUE_SCRIPT)
        self._assert_ok(rc, err)

    def test_fixtures_write_every_reference_file_the_bible_names(self) -> None:
        bible = sample_bible()
        bible["props"]["chronometer"].update({"has_text": True, "glyph_master": "plates/chronometer_glyph.png"})
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            film.mkdir()
            write_project_fixtures(film, bible)
            for rel in bible_reference_paths(bible):
                self.assertTrue((film / rel).is_file(), rel)
            self.assertIn("plates/chronometer_glyph.png", bible_reference_paths(bible))


    # Task 2: dialogue rows, speaker presence, glyph masters

    def test_empty_dialogue_words_is_an_error(self) -> None:
        for label, words in (("empty", ""), ("blank", "   ")):
            with self.subTest(case=label):
                shots = sample_shots()
                shots["shots"][0]["dialogue"][0]["words"] = words
                rc, err = self._compile(None, shots, "--check-only")
                self._assert_error(rc, err, "shot 'ka01' dialogue row 1 field words is empty")

        shots = sample_shots()
        shots["shots"][0]["dialogue"].append({"speaker": "Mara", "delivery": "calm", "words": " "})
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "shot 'ka01' dialogue row 2 field words is empty")

    def test_silent_strip_rejects_dialogue_once_per_shot(self) -> None:
        shots = sample_shots()
        shots["shots"][0]["dialogue"].append({"speaker": "Visitor", "delivery": "low", "words": "Another line."})
        script = SAMPLE_SCRIPT + "Visitor: Another line.\n"
        expected = "shot 'ka01' has dialogue but audio_mode is silent_strip"
        rc, err = self._compile(None, shots, "--check-only", audio_mode="silent_strip", script=script)
        self._assert_error(rc, err, expected)
        self.assertEqual(err.count(expected), 1, err)

        shots = sample_shots()
        shots["shots"][0]["dialogue"] = []
        rc, err = self._compile(None, shots, "--check-only", audio_mode="silent_strip")
        self._assert_ok(rc, err)

    @staticmethod
    def _speaker_script(speaker: str) -> str:
        return f"# Harbor Time\n{speaker}: You came before the tide turned.\n"

    def _speaker_shots(self, speaker: str, primary: str, secondary: list[str]) -> dict:
        shots = sample_shots()
        shots["shots"][0].update(primary_subject=primary, secondary_cast=secondary)
        shots["shots"][0]["dialogue"][0]["speaker"] = speaker
        return shots

    def test_native_dialogue_speaker_must_be_on_screen(self) -> None:
        for label, speaker, primary, secondary in (
            ("primary_exact", "Mara", "Mara", []),
            ("speaker_base_of_primary", "Mara", "Mara_coat", []),
            ("speaker_variant_of_primary_base", "Mara_coat", "Mara", []),
            ("secondary", "Visitor", "Mara", ["Visitor"]),
        ):
            with self.subTest(case=label):
                rc, err = self._compile(
                    None,
                    self._speaker_shots(speaker, primary, secondary),
                    "--check-only",
                    audio_mode="native_dialogue",
                    script=self._speaker_script(speaker),
                )
                self._assert_ok(rc, err)

        shots = self._speaker_shots("Visitor", "Mara", [])
        rc, err = self._compile(
            None, shots, "--check-only", audio_mode="native_dialogue", script=self._speaker_script("Visitor")
        )
        self._assert_error(
            rc, err, "shot 'ka01' dialogue row 1 speaker 'Visitor' is not on screen (primary_subject or secondary_cast)"
        )

    def test_voiceover_post_allows_an_off_screen_speaker(self) -> None:
        rc, err = self._compile(
            None,
            self._speaker_shots("Visitor", "Mara", []),
            "--check-only",
            audio_mode="voiceover_post",
            script=self._speaker_script("Visitor"),
        )
        self._assert_ok(rc, err)

    def test_unknown_speaker_reports_only_the_cast_error(self) -> None:
        rc, err = self._compile(None, self._speaker_shots("Ghost", "Mara", []), "--check-only", audio_mode="native_dialogue")
        self._assert_error(rc, err, "shot 'ka01' dialogue speaker 'Ghost' not in bible.cast")
        self.assertNotIn("is not on screen", err)

    GLYPH_PATH = "plates/chronometer_glyph.png"

    def _glyph_bible(self, *, with_ledger: bool = False) -> dict:
        bible = sample_bible()
        bible["props"]["chronometer"].update({"has_text": True, "glyph_master": self.GLYPH_PATH})
        if with_ledger:
            bible["props"]["ledger"] = {
                "description": "plain cloth-bound ledger with a blank cover",
                "sheet": "plates/prop_ledger.png",
                "scale_anchor": "beside an adult hand on the oak bench edge",
                "has_text": True,
                "glyph_master": "plates/ledger_glyph.png",
            }
        return bible

    @staticmethod
    def _ref_paths(request: dict) -> list[str]:
        return [rf["path"] for rf in request["reference_files"]]

    def test_glyph_masters_attach_after_all_prop_sheets(self) -> None:
        shots = sample_shots()
        shots["shots"][0]["props"] = ["chronometer", "ledger"]
        by_id: dict = {}
        rc, err = self._compile(self._glyph_bible(with_ledger=True), shots, capture=by_id)
        self._assert_ok(rc, err)
        self.assertEqual(
            self._ref_paths(by_id["ka01"]),
            [
                "plates/cast_turnaround_01.png",
                "plates/workshop_wide.png",
                "plates/prop_chronometer.png",
                "plates/prop_ledger.png",
                self.GLYPH_PATH,
                "plates/ledger_glyph.png",
            ],
        )
        self.assertEqual(
            self._ref_paths(by_id["ka02_start"]),
            ["plates/cast_turnaround_01.png", "plates/workshop_rev.png", "plates/prop_chronometer.png", self.GLYPH_PATH],
        )

    def test_glyph_master_is_not_attached_without_has_text(self) -> None:
        bible = self._glyph_bible()
        bible["props"]["chronometer"]["has_text"] = False
        by_id: dict = {}
        rc, err = self._compile(bible, None, capture=by_id)
        self._assert_ok(rc, err)
        self.assertNotIn(self.GLYPH_PATH, self._ref_paths(by_id["ka01"]))
        self.assertEqual(len(by_id["ka01"]["reference_files"]), 3)

    def test_glyph_masters_count_toward_reference_limits(self) -> None:
        def limit(models_doc: dict, model_id: str, param: str, max_files: int) -> dict:
            for spec in models_doc["models"][model_id]["raw"]["params"]:
                if spec["name"] == param:
                    spec["max_files"] = max_files
            return models_doc

        video_id = "seedance-2.5-3"
        image_id = build_models_doc()["defaults"]["image"]

        plain = sample_bible()
        rc, err = self._compile(plain, None, "--check-only", models_doc=limit(build_models_doc(), video_id, "image_urls", 3))
        self._assert_ok(rc, err)

        rc, err = self._compile(
            self._glyph_bible(), None, "--check-only", models_doc=limit(build_models_doc(), video_id, "image_urls", 3)
        )
        self._assert_error(
            rc, err, f"shot 'ka01' attaches 4 references, exceeding model '{video_id}' max_reference_images (3)"
        )

        rc, err = self._compile(
            self._glyph_bible(),
            None,
            "--check-only",
            models_doc=limit(build_models_doc(), image_id, "reference_image_urls", 3),
        )
        self._assert_error(
            rc,
            err,
            f"shot 'ka02' composited_i2v attaches 4 references, exceeding image model '{image_id}' max_reference_images (3)",
        )

    def test_glyph_master_path_is_checked_like_other_references(self) -> None:
        def remove_glyph(film: Path) -> None:
            (film / self.GLYPH_PATH).unlink()

        rc, err = self._compile(self._glyph_bible(), None, "--check-only", mutate=remove_glyph)
        self._assert_error(
            rc, err, f"shot 'ka01' prop 'chronometer' field glyph_master reference '{self.GLYPH_PATH}' does not exist"
        )

        for label, path, expected in (
            ("url", "https://cdn.example/glyph.png", "must be a local path, not a URL"),
            ("absolute", "/etc/hostname", "must be relative to the film directory"),
            ("escape", "../glyph.png", "escapes the film directory"),
        ):
            with self.subTest(case=label):
                bible = self._glyph_bible()
                bible["props"]["chronometer"]["glyph_master"] = path
                rc, err = self._compile(bible, None, "--check-only")
                self._assert_error(
                    rc, err, f"shot 'ka01' prop 'chronometer' field glyph_master reference '{path}' {expected}"
                )


    # Fix 1: generated start frames, scene location, path strings, labels, null optional fields

    MARKER_SHEET = "plates/ka02_start.png"

    def _marker_bible(self, sheet: str) -> dict:
        bible = sample_bible()
        bible["props"]["marker"] = {
            "description": "plain wooden bench marker with a blank face",
            "sheet": sheet,
            "scale_anchor": "beside an adult hand on the oak bench edge",
            "has_text": False,
            "glyph_master": "",
        }
        return bible

    def test_shot_cannot_reference_its_own_generated_start_frame(self) -> None:
        path = "plates/ka02_start.png"
        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                shots = sample_shots()
                shots["shots"][1]["props"] = ["chronometer", "marker"]
                rc, err = self._compile(self._marker_bible(path), shots, *flags)
                self._assert_error(
                    rc,
                    err,
                    f"shot 'ka02' prop 'marker' field sheet reference '{path}' "
                    "is generated by shot 'ka02', which is not an earlier shot",
                )
                self.assertNotIn("does not exist", err)

    def test_shot_cannot_reference_the_start_frame_of_a_later_shot(self) -> None:
        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/ka04_start.png"))
                shots["shots"].append(self._extra_shot("ka04", "chain", chain_from="ka03"))
                rc, err = self._compile(None, shots, *flags)
                self._assert_error(
                    rc,
                    err,
                    "shot 'ka03' field initial_frame reference 'plates/ka04_start.png' "
                    "is generated by shot 'ka04', which is not an earlier shot",
                )
                self.assertNotIn("does not exist", err)

    def test_i2v_consumer_of_a_composited_start_frame_depends_on_its_producer(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/ka02_start.png"))
        by_id: dict = {}
        pending: list = []
        rc, err = self._compile(None, shots, capture=by_id, pending=pending)
        self._assert_ok(rc, err)
        self.assertEqual(by_id["ka03"]["depends_on"], ["ka02_start"])
        self.assertEqual(by_id["ka03"]["start_frame"], {"path": "plates/ka02_start.png", "source": "request:ka02_start"})
        self.assertLess(pending.index("ka02_start"), pending.index("ka03"))

    def test_i2v_consumer_of_a_chain_start_frame_depends_on_the_chain_video(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "chain", chain_from="ka02"))
        shots["shots"].append(self._extra_shot("ka04", "i2v", initial_frame="plates/ka03_start.png"))
        by_id: dict = {}
        pending: list = []
        rc, err = self._compile(None, shots, capture=by_id, pending=pending)
        self._assert_ok(rc, err)
        self.assertEqual(by_id["ka04"]["depends_on"], ["ka03"])
        self.assertEqual(by_id["ka04"]["start_frame"], {"path": "plates/ka03_start.png", "source": "request:ka03"})
        self.assertLess(pending.index("ka03"), pending.index("ka04"))

    def test_image_reference_to_an_earlier_generated_frame_adds_dependencies(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "composited_i2v", props=["marker"]))
        shots["shots"].append(self._extra_shot("ka04", "r2v", props=["marker"]))
        by_id: dict = {}
        pending: list = []
        rc, err = self._compile(self._marker_bible(self.MARKER_SHEET), shots, capture=by_id, pending=pending)
        self._assert_ok(rc, err)
        self.assertEqual(by_id["ka03_start"]["depends_on"], ["ka02_start"])
        self.assertEqual(by_id["ka03"]["depends_on"], ["ka03_start", "ka02_start"])
        self.assertEqual(by_id["ka04"]["depends_on"], ["ka02_start"])
        self.assertIn(self.MARKER_SHEET, self._ref_paths(by_id["ka04"]))
        self.assertLess(pending.index("ka02_start"), pending.index("ka03_start"))
        self.assertLess(pending.index("ka02_start"), pending.index("ka04"))

    def test_generated_frame_reference_does_not_change_when_the_frame_exists(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/ka02_start.png"))

        def write_frame(film: Path) -> None:
            (film / "plates" / "ka02_start.png").write_bytes(b"generated")

        before: dict = {}
        after: dict = {}
        self._assert_ok(*self._compile(None, shots, capture=before))
        self._assert_ok(*self._compile(None, shots, capture=after, mutate=write_frame))
        self.assertEqual(before["ka03"]["hash"], after["ka03"]["hash"])

    def test_scene_location_must_be_a_non_empty_string(self) -> None:
        expected = "scene 'sc01' field location must be a non-empty string"
        for label, value in (("list", []), ("dict", {}), ("number", 5)):
            for flags in ((), ("--check-only",)):
                with self.subTest(case=label, flags=flags):
                    shots = sample_shots()
                    shots["scenes"][0]["location"] = value
                    shots["shots"][1]["setup"] = "NO_SUCH_SETUP"
                    rc, err = self._compile(None, shots, *flags)
                    self._assert_error(rc, err, expected)
                    self.assertNotIn("unknown setup", err)
        for label, apply in (
            ("empty", lambda s: s["scenes"][0].__setitem__("location", "  ")),
            ("missing", lambda s: s["scenes"][0].pop("location")),
        ):
            with self.subTest(case=label):
                shots = sample_shots()
                apply(shots)
                rc, err = self._compile(None, shots, "--check-only")
                self._assert_error(rc, err, expected)

    def test_explicit_null_scenes_means_absent(self) -> None:
        shots = sample_shots()
        shots["scenes"] = None
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "shot 'ka01' references unknown scene_id 'sc01'")

    def test_reference_path_with_embedded_nul_is_a_compile_error(self) -> None:
        bad = "plates/a\x00b.png"
        for flags in ((), ("--check-only",)):
            with self.subTest(case="initial_frame", flags=flags):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=bad))
                rc, err = self._compile(None, shots, *flags)
                self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{bad}' is not a valid path:")
            with self.subTest(case="cast_plate", flags=flags):
                bible = sample_bible()
                bible["cast"]["Mara"]["plate"] = bad
                rc, err = self._compile(bible, None, *flags)
                self._assert_error(rc, err, f"shot 'ka01' cast 'Mara' field plate reference '{bad}' is not a valid path:")

    def test_generated_start_frame_symlink_outside_the_film_dir_is_an_escape(self) -> None:
        path = "plates/ka02_start.png"

        def link_outside(film: Path) -> None:
            outside = film.parent / "outside.png"
            outside.write_bytes(b"outside")
            (film / path).symlink_to(outside)

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
                rc, err = self._compile(None, shots, *flags, mutate=link_outside)
                self._assert_error(
                    rc, err, f"shot 'ka03' field initial_frame reference '{path}' escapes the film directory"
                )

    def test_safe_generated_start_frame_keeps_null_hash_and_producer_dependency(self) -> None:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame="plates/ka02_start.png"))
        by_id: dict = {}
        self._assert_ok(*self._compile(None, shots, capture=by_id))
        self.assertEqual(by_id["ka03"]["depends_on"], ["ka02_start"])
        self.assertEqual(by_id["ka03"]["start_frame"], {"path": "plates/ka02_start.png", "source": "request:ka02_start"})

    def test_symlink_loop_reference_is_a_compile_error(self) -> None:
        path = "plates/loop.png"

        def make_loop(film: Path) -> None:
            (film / path).unlink(missing_ok=True)
            (film / path).symlink_to("loop.png")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                bible = sample_bible()
                bible["cast"]["Mara"]["plate"] = path
                rc, err = self._compile(bible, None, *flags, mutate=make_loop)
                # Python 3.14 resolves a loop without error, so the file then does not exist.
                self.assertEqual(rc, 1, err)
                self.assertNotIn("TRACEBACK", err)
                self.assertRegex(
                    err,
                    rf"COMPILE ERROR: shot 'ka01' cast 'Mara' field plate reference '{path}' "
                    r"(is not a valid path:|does not exist)",
                )

    def test_generated_start_frame_symlink_loop_is_a_compile_error(self) -> None:
        path = "plates/ka02_start.png"

        def make_loop(film: Path) -> None:
            (film / path).symlink_to("ka02_start.png")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
                rc, err = self._compile(None, shots, *flags, mutate=make_loop)
                self._assert_error(
                    rc, err, f"shot 'ka03' field initial_frame reference '{path}' is not a valid path:"
                )

    # Fix 3 completion: classify reference paths by kernel calls

    def test_generated_start_frame_symlink_with_hidden_loop_is_a_compile_error(self) -> None:
        path = "plates/ka02_start.png"

        def link_through_missing_dir(film: Path) -> None:
            (film / "plates" / "loop.png").symlink_to("loop.png")
            (film / path).symlink_to("missing/../loop.png")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
                rc, err = self._compile(None, shots, *flags, mutate=link_through_missing_dir)
                self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' is a broken symlink")

    def test_reference_through_a_regular_file_is_a_compile_error(self) -> None:
        path = "plates/regular.png/../valid.png"

        def write_files(film: Path) -> None:
            (film / "plates" / "regular.png").write_bytes(b"regular")
            (film / "plates" / "valid.png").write_bytes(b"valid")

        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
        rc, err = self._compile(None, shots, "--check-only", mutate=write_files)
        self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' is not a valid path:")

    def test_broken_symlink_at_a_generated_start_frame_is_a_compile_error(self) -> None:
        path = "plates/ka02_start.png"

        def link_to_missing_file(film: Path) -> None:
            (film / path).symlink_to("nowhere.png")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                shots = sample_shots()
                shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
                rc, err = self._compile(None, shots, *flags, mutate=link_to_missing_file)
                self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' is a broken symlink")

    # Fix 3 destination check: a generated start frame destination passes the path safety check

    def _destination_shots(self, mode: str) -> tuple[dict, str]:
        """Return shots and the destination path. No later shot names the generated frame."""
        shots = sample_shots()
        if mode == "chain":
            shots["shots"].append(self._extra_shot("ka03", "chain", chain_from="ka02"))
            return shots, "plates/ka03_start.png"
        return shots, "plates/ka02_start.png"

    def test_generated_start_frame_destination_symlink_outside_the_film_dir_is_an_escape(self) -> None:
        for mode in ("chain", "composited_i2v"):
            shots, path = self._destination_shots(mode)
            sid = path.split("/")[1].removesuffix("_start.png")

            def link_outside(film: Path, path: str = path) -> None:
                outside = film.parent / "outside.png"
                outside.write_bytes(b"outside")
                (film / path).symlink_to(outside)

            for flags in ((), ("--check-only",)):
                with self.subTest(mode=mode, flags=flags):
                    rc, err = self._compile(None, shots, *flags, mutate=link_outside)
                    self._assert_error(
                        rc, err, f"shot '{sid}' start frame destination reference '{path}' escapes the film directory"
                    )

    def test_generated_start_frame_destination_broken_symlink_is_a_compile_error(self) -> None:
        for mode in ("chain", "composited_i2v"):
            shots, path = self._destination_shots(mode)
            sid = path.split("/")[1].removesuffix("_start.png")

            def link_to_missing_file(film: Path, path: str = path) -> None:
                (film / path).symlink_to("nowhere.png")

            for flags in ((), ("--check-only",)):
                with self.subTest(mode=mode, flags=flags):
                    rc, err = self._compile(None, shots, *flags, mutate=link_to_missing_file)
                    self._assert_error(
                        rc, err, f"shot '{sid}' start frame destination reference '{path}' is a broken symlink"
                    )

    def test_generated_start_frame_destination_missing_or_regular_file_compiles(self) -> None:
        for mode in ("chain", "composited_i2v"):
            shots, path = self._destination_shots(mode)

            def write_regular_file(film: Path, path: str = path) -> None:
                (film / path).write_bytes(b"existing frame")

            for case, mutate in (("missing", None), ("regular_file", write_regular_file)):
                for flags in ((), ("--check-only",)):
                    with self.subTest(mode=mode, case=case, flags=flags):
                        by_id: dict = {}
                        self._assert_ok(*self._compile(None, shots, *flags, mutate=mutate, capture=by_id))
                        if flags:
                            continue
                        sid = path.split("/")[1].removesuffix("_start.png")
                        source = f"request:{sid}_start" if mode == "composited_i2v" else "clip_last_frame:clips/ka02.mp4"
                        self.assertEqual(by_id[sid]["start_frame"], {"path": path, "source": source})

    def test_generated_start_frame_destination_hash_ignores_the_destination_file(self) -> None:
        for mode in ("chain", "composited_i2v"):
            shots, path = self._destination_shots(mode)
            sid = path.split("/")[1].removesuffix("_start.png")

            def write_regular_file(film: Path, path: str = path) -> None:
                (film / path).write_bytes(b"existing frame")

            with self.subTest(mode=mode):
                before: dict = {}
                after: dict = {}
                self._assert_ok(*self._compile(None, shots, capture=before))
                self._assert_ok(*self._compile(None, shots, capture=after, mutate=write_regular_file))
                self.assertEqual(before[sid]["hash"], after[sid]["hash"])

    # Fix 3 chain source check: the upstream clip of a chain shot passes the path safety check

    def _chain_shots(self) -> dict:
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "chain", chain_from="ka02"))
        return shots

    @staticmethod
    def _make_clip(film: Path, link_to: object | None = None, data: bytes | None = None) -> None:
        clip = film / "clips" / "ka02.mp4"
        clip.parent.mkdir(exist_ok=True)
        if link_to is not None:
            clip.symlink_to(link_to)
        elif data is not None:
            clip.write_bytes(data)

    def test_chain_source_clip_symlink_outside_the_film_dir_is_an_escape(self) -> None:
        def link_outside(film: Path) -> None:
            outside = film.parent / "outside.mp4"
            outside.write_bytes(b"outside clip")
            self._make_clip(film, link_to=outside)

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                rc, err = self._compile(None, self._chain_shots(), *flags, mutate=link_outside)
                self._assert_error(
                    rc, err, "shot 'ka03' chain source reference 'clips/ka02.mp4' escapes the film directory"
                )

    def test_chain_source_clip_symlink_loop_is_a_compile_error(self) -> None:
        def link_to_itself(film: Path) -> None:
            self._make_clip(film, link_to="ka02.mp4")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                rc, err = self._compile(None, self._chain_shots(), *flags, mutate=link_to_itself)
                self._assert_error(rc, err, "shot 'ka03' chain source reference 'clips/ka02.mp4' is not a valid path:")

    def test_chain_source_clip_broken_symlink_is_a_compile_error(self) -> None:
        def link_to_missing_file(film: Path) -> None:
            self._make_clip(film, link_to="nowhere.mp4")

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                rc, err = self._compile(None, self._chain_shots(), *flags, mutate=link_to_missing_file)
                self._assert_error(
                    rc, err, "shot 'ka03' chain source reference 'clips/ka02.mp4' is a broken symlink"
                )

    def test_chain_source_clip_missing_or_regular_file_compiles(self) -> None:
        def write_regular_clip(film: Path) -> None:
            self._make_clip(film, data=b"upstream clip")

        for case, mutate in (("missing", None), ("regular_file", write_regular_clip)):
            for flags in ((), ("--check-only",)):
                with self.subTest(case=case, flags=flags):
                    by_id: dict = {}
                    self._assert_ok(*self._compile(None, self._chain_shots(), *flags, mutate=mutate, capture=by_id))
                    if flags:
                        continue
                    self.assertEqual(
                        by_id["ka03"]["start_frame"],
                        {"path": "plates/ka03_start.png", "source": "clip_last_frame:clips/ka02.mp4"},
                    )
                    self.assertEqual(by_id["ka03"]["depends_on"], ["ka02"])

    def test_chain_source_clip_hash_ignores_the_clip_file(self) -> None:
        before: dict = {}
        after: dict = {}
        self._assert_ok(*self._compile(None, self._chain_shots(), capture=before))
        self._assert_ok(
            *self._compile(
                None,
                self._chain_shots(),
                capture=after,
                mutate=lambda film: self._make_clip(film, data=b"upstream clip"),
            )
        )
        self.assertEqual(before["ka03"]["hash"], after["ka03"]["hash"])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "mode 000 does not block the root user")
    def test_reference_under_an_unreadable_directory_is_a_compile_error(self) -> None:
        path = "plates/locked/frame.png"
        locked: list[Path] = []

        def lock_directory(film: Path) -> None:
            directory = film / "plates" / "locked"
            directory.mkdir()
            directory.chmod(0o000)
            locked.append(directory)

        def restore_mode() -> None:
            for directory in locked:
                with contextlib.suppress(OSError):
                    directory.chmod(0o755)

        self.addCleanup(restore_mode)
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                rc, err = self._compile(None, shots, *flags, mutate=lock_directory)
                self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' is not a valid path:")

    def test_missing_reference_in_a_missing_directory_does_not_exist(self) -> None:
        path = "plates/no_such_dir/frame.png"
        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                rc, err = self._compile(None, shots, *flags)
                self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' does not exist")

    def test_missing_reference_under_a_symlinked_directory_that_escapes_is_an_escape(self) -> None:
        path = "linked/frame.png"

        def link_directory_outside(film: Path) -> None:
            outside = film.parent / "outside_dir"
            outside.mkdir()
            (film / "linked").symlink_to(outside, target_is_directory=True)

        shots = sample_shots()
        shots["shots"].append(self._extra_shot("ka03", "i2v", initial_frame=path))
        rc, err = self._compile(None, shots, "--check-only", mutate=link_directory_outside)
        self._assert_error(rc, err, f"shot 'ka03' field initial_frame reference '{path}' escapes the film directory")

    def test_generated_reference_resolver_returns_null_hash_when_the_file_exists(self) -> None:
        path = "plates/ka02_start.png"
        generated = {path: (0, "ka02", "ka02_start")}
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp)
            (film / "plates").mkdir()
            for exists in (False, True):
                with self.subTest(exists=exists):
                    if exists:
                        (film / path).write_bytes(b"generated")
                    errors: list[str] = []
                    reference, producer = compile_film._resolve_shot_reference(
                        film, path, "shot 'ka03' field initial_frame", errors, generated, 1
                    )
                    self.assertEqual(errors, [])
                    self.assertEqual(reference, {"path": path, "sha256": None})
                    self.assertEqual(producer, "ka02_start")

    def test_runtime_error_from_path_resolution_is_a_compile_error(self) -> None:
        path = "plates/loop.png"
        real_resolve = Path.resolve

        def resolve(self: Path, *args: object, **kwargs: object) -> Path:
            if self.name == "loop.png":
                raise RuntimeError(f"Symlink loop from {self}")
            return real_resolve(self, *args, **kwargs)

        for flags in ((), ("--check-only",)):
            with self.subTest(flags=flags):
                bible = sample_bible()
                bible["cast"]["Mara"]["plate"] = path
                patcher = mock.patch.object(Path, "resolve", resolve)

                def start_patch(film: Path, patcher: object = patcher) -> None:
                    patcher.start()

                try:
                    rc, err = self._compile(bible, None, *flags, mutate=start_patch)
                finally:
                    patcher.stop()
                self._assert_error(
                    rc, err, f"shot 'ka01' cast 'Mara' field plate reference '{path}' is not a valid path: Symlink loop"
                )

    def test_unpaired_surrogate_in_json_input_is_a_compile_error(self) -> None:
        def rewrite(name: str, apply: object):
            def mutate(film: Path) -> None:
                doc = json.loads((film / name).read_text(encoding="utf-8"))
                apply(doc)
                (film / name).write_text(json.dumps(doc, indent=2), encoding="utf-8")

            return mutate

        lone = "\ud800"
        cases = (
            (
                "shots.json",
                lambda d: d["shots"][0].__setitem__("action", lone),
                "shots[0].action",
                ((), ("--check-only",)),
            ),
            (
                "bible.json",
                lambda d: [
                    d["cast"][key].__setitem__("face_prompt", d["cast"][key]["face_prompt"] + " \udfff")
                    for key in ("Mara", "Mara_coat")
                ],
                "cast['Mara'].face_prompt",
                ((), ("--check-only",), ("--bible-only",)),
            ),
            (
                "bible.json",
                lambda d: d["cast"]["Mara"].__setitem__(lone, "x"),
                "cast['Mara']['\\ud800']",
                ((), ("--check-only",), ("--bible-only",)),
            ),
        )
        for name, apply, json_path, flag_sets in cases:
            for flags in flag_sets:
                with self.subTest(file=name, path=json_path, flags=flags):
                    rc, err = self._compile(None, None, *flags, mutate=rewrite(name, apply))
                    self._assert_error(
                        rc, err, f"{name} is not valid JSON: unpaired Unicode surrogate at {json_path}"
                    )

    def test_unpaired_surrogate_in_top_level_non_object_json_names_the_root_path(self) -> None:
        def write_raw(name: str, text: str):
            def mutate(film: Path) -> None:
                (film / name).write_text(text, encoding="ascii")

            return mutate

        cases = (
            ("bible.json", '"\\ud800"', "$", ((), ("--check-only",), ("--bible-only",))),
            ("bible.json", '["\\ud800"]', "$[0]", ((), ("--check-only",), ("--bible-only",))),
            ("shots.json", '"\\ud800"', "$", ((), ("--check-only",))),
            ("shots.json", '["\\ud800"]', "$[0]", ((), ("--check-only",))),
            ("shots.json", '[{"a": "\\udfff"}]', "$[0].a", ((), ("--check-only",))),
        )
        for name, text, json_path, flag_sets in cases:
            for flags in flag_sets:
                with self.subTest(file=name, text=text, flags=flags):
                    rc, err = self._compile(None, None, *flags, mutate=write_raw(name, text))
                    self._assert_error(
                        rc, err, f"{name} is not valid JSON: unpaired Unicode surrogate at {json_path}"
                    )

    def test_top_level_non_object_json_without_surrogate_still_needs_an_object(self) -> None:
        def write_raw(film: Path) -> None:
            (film / "bible.json").write_text('["ok"]', encoding="ascii")

        rc, err = self._compile(None, None, "--check-only", mutate=write_raw)
        self._assert_error(rc, err, "bible.json must contain a JSON object")

    def test_paired_surrogate_escape_in_json_input_is_accepted(self) -> None:
        def mutate(film: Path) -> None:
            text = (film / "shots.json").read_text(encoding="utf-8")
            marker = '"action": "'
            self.assertIn(marker, text)
            (film / "shots.json").write_text(text.replace(marker, marker + "\\ud83c\\udfac ", 1), encoding="utf-8")

        rc, err = self._compile(None, None, "--check-only", mutate=mutate)
        self._assert_ok(rc, err)

    def test_reference_labels_name_the_source_field(self) -> None:
        bible = self._glyph_bible(with_ledger=True)
        shots = sample_shots()
        shots["shots"][0]["props"] = ["chronometer", "ledger"]

        def remove(rel: str):
            def mutate(film: Path) -> None:
                (film / rel).unlink()

            return mutate

        for rel, label in (
            ("plates/ledger_glyph.png", "shot 'ka01' prop 'ledger' field glyph_master"),
            ("plates/prop_ledger.png", "shot 'ka01' prop 'ledger' field sheet"),
            ("plates/cast_turnaround_01.png", "shot 'ka01' cast 'Mara' field plate"),
        ):
            with self.subTest(path=rel):
                rc, err = self._compile(bible, shots, "--check-only", mutate=remove(rel))
                self._assert_error(rc, err, f"{label} reference '{rel}' does not exist")

        rc, err = self._compile(
            bible,
            shots,
            "--check-only",
            mutate=remove("plates/prop_chronometer.png"),
        )
        self._assert_error(rc, err, "shot 'ka01' prop 'chronometer' field sheet reference 'plates/prop_chronometer.png' does not exist")
        sheet = "prop 'chronometer' field sheet reference 'plates/prop_chronometer.png' does not exist"
        self.assertEqual(
            err.splitlines(),
            [f"COMPILE ERROR: shot 'ka01' {sheet}", f"COMPILE ERROR: shot 'ka02' {sheet}"],
        )

    def test_null_camera_move_and_move_motivation_mean_locked_still(self) -> None:
        shots = sample_shots()
        shots["shots"][0]["camera_move"] = None
        shots["shots"][0]["move_motivation"] = None
        by_id: dict = {}
        rc, err = self._compile(None, shots, capture=by_id)
        self._assert_ok(rc, err)
        self.assertIn("camera fixed and completely still on a locked tripod", by_id["ka01"]["params"]["prompt"])

    def test_null_optional_list_fields_mean_empty(self) -> None:
        shots = sample_shots()
        shots["shots"][1].update(secondary_cast=None, props=None, dialogue=None)
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_ok(rc, err)

    def test_null_move_motivation_still_fails_for_a_real_move(self) -> None:
        shots = sample_shots()
        shots["shots"][1]["move_motivation"] = None
        rc, err = self._compile(None, shots, "--check-only")
        self._assert_error(rc, err, "shot 'ka02' camera_move 'slow_push_in' requires non-empty move_motivation")
        self.assertNotIn("None", err)

    def test_null_required_shot_fields_keep_the_type_error(self) -> None:
        for field in ("id", "scene_id", "setup", "mode", "lighting_state"):
            with self.subTest(field=field):
                shots = sample_shots()
                shots["shots"][0][field] = None
                rc, err = self._compile(None, shots, "--check-only")
                self.assertEqual(rc, 1, err)
                self.assertNotIn("TRACEBACK", err)
                self.assertIn(f"field {field} must be a string", err)

    # Task 3: docs

    def test_phase4_docs_state_the_shot_input_rules(self) -> None:
        phrases = (
            "`t2v` names no cast",
            "reference files must exist at compile time",
            "generated start frames",
            "`primary_subject` plate is required",
            "scene IDs are unique and required",
            "duplicate JSON keys are rejected",
            "dialogue `words` must be non-empty",
            "`silent_strip` has no dialogue",
            "`native_dialogue` speaker must be on screen",
            "glyph masters attach after the prop sheets",
            "count toward `max_reference_images`",
            "`plates/<P>_start.png` is valid only when shot `P` is earlier",
            "depends on the producer request",
            "dialogue `speaker` must be a cast key",
            "`primary_subject` or a `secondary_cast` entry by cast key or `base_character`",
        )
        for rel in ("skills/film-studio/references/cinematic-language.md", "agents/cinematographer.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for phrase in phrases:
                self.assertIn(phrase, text, f"{rel} lacks: {phrase}")


class DialogueFidelityTest(unittest.TestCase):
    """Phase 5: ordered dialogue consumption of script.md (D10), speech units (D3), voiceover lip policy (D1)."""

    LINE = "You came before the tide turned."

    def _run(
        self,
        *,
        shots: dict | None = None,
        script: str = SAMPLE_SCRIPT,
        bible: dict | None = None,
        audio_mode: str | None = None,
        mutate: object | None = None,
    ) -> list[tuple[list[str], int, str, Path | None]]:
        """Run --check-only and a writing compile. Return (flags, rc, stderr, requests by id) per run."""
        results = []
        for flags in (["--check-only"], []):
            with tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                new_args = ["--audio-mode", audio_mode] if audio_mode else []
                self.assertEqual(run_py("new_film.py", str(film), "--title", "Harbor", *new_args).returncode, 0)
                write_project_fixtures(film, bible, shots, script)
                if mutate is not None:
                    mutate(film)
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                    rc = compile_film.main([str(film), *flags])
                by_id: dict = {}
                req_path = film / "build" / "requests.json"
                if rc == 0 and flags == []:
                    self.assertTrue(req_path.is_file(), "expected build/requests.json after a writing compile")
                    by_id = {r["id"]: r for r in json.loads(req_path.read_text(encoding="utf-8"))["requests"]}
                results.append((flags, rc, err_buf.getvalue(), by_id))
        return results

    def _assert_error(self, results: list, expected: str) -> None:
        for flags, rc, err, _ in results:
            self.assertEqual(rc, 1, f"{flags}: {err}")
            self.assertIn(f"COMPILE ERROR: {expected}", err, f"{flags}: {err}")

    def _assert_ok(self, results: list) -> None:
        for flags, rc, err, _ in results:
            self.assertEqual(rc, 0, f"{flags}: {err}")

    @staticmethod
    def _row(speaker: str, words: str, delivery: str = "calm", **extra: object) -> dict:
        return {"speaker": speaker, "delivery": delivery, "words": words, **extra}

    def _shots(self, ka01: list[dict], ka02: list[dict] | None = None) -> dict:
        shots = sample_shots()
        shots["shots"][0]["dialogue"] = ka01
        shots["shots"][1]["dialogue"] = ka02 or []
        return shots

    # Task 1: script parser and ordered consumption

    def test_wrong_speaker_is_rejected(self) -> None:
        shots = self._shots([self._row("Visitor", self.LINE)])
        self._assert_error(
            self._run(shots=shots),
            f'shot \'ka01\' dialogue row 1 does not match script.md; expected Mara: "{self.LINE}"',
        )

    def test_skipped_text_is_rejected(self) -> None:
        shots = self._shots([self._row("Mara", "before the tide turned.")])
        self._assert_error(
            self._run(shots=shots),
            f'shot \'ka01\' dialogue row 1 does not match script.md; expected Mara: "{self.LINE}"',
        )

    def test_row_cannot_finish_one_line_and_start_the_next(self) -> None:
        script = SAMPLE_SCRIPT + "Visitor: Wait.\n"
        shots = self._shots([self._row("Mara", self.LINE + " Wait.")])
        self._assert_error(
            self._run(shots=shots, script=script),
            f'shot \'ka01\' dialogue row 1 does not match script.md; expected Mara: "{self.LINE}"',
        )

    def test_out_of_order_rows_are_rejected(self) -> None:
        script = SAMPLE_SCRIPT + "Visitor: The harbor closes at midnight.\n"
        shots = self._shots(
            [self._row("Visitor", "The harbor closes at midnight."), self._row("Mara", self.LINE)]
        )
        self._assert_error(
            self._run(shots=shots, script=script),
            f'shot \'ka01\' dialogue row 1 does not match script.md; expected Mara: "{self.LINE}"',
        )

    def test_extra_row_has_no_line_left(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE), self._row("Mara", "One more word.")])
        self._assert_error(
            self._run(shots=shots),
            "shot 'ka01' dialogue row 2 has no script.md dialogue line left to consume",
        )

    def test_long_line_split_across_two_shots_passes(self) -> None:
        shots = self._shots([self._row("Mara", "You came before")], [self._row("Mara", "the tide turned.")])
        self._assert_ok(self._run(shots=shots))

    def test_repeated_identical_line_is_consumed_twice_in_order(self) -> None:
        script = SAMPLE_SCRIPT + f"Mara: {self.LINE}\n"
        shots = self._shots([self._row("Mara", self.LINE)], [self._row("Mara", self.LINE)])
        self._assert_ok(self._run(shots=shots, script=script))

    def test_row_never_matches_an_earlier_consumed_line(self) -> None:
        script = SAMPLE_SCRIPT + "Mara: Mind the tide.\n"
        shots = self._shots([self._row("Mara", self.LINE)], [self._row("Mara", self.LINE)])
        self._assert_error(
            self._run(shots=shots, script=script),
            'shot \'ka02\' dialogue row 1 does not match script.md; expected Mara: "Mind the tide."',
        )

    def test_unconsumed_line_is_rejected(self) -> None:
        script = SAMPLE_SCRIPT + "Visitor: Wait.\n"
        shots = self._shots([self._row("Mara", self.LINE)])
        self._assert_error(
            self._run(shots=shots, script=script),
            'script.md line 5 is not consumed by any shot: Visitor: "Wait."',
        )

    def test_partly_consumed_line_is_rejected(self) -> None:
        shots = self._shots([self._row("Mara", "You came before")])
        self._assert_error(
            self._run(shots=shots),
            'script.md line 4 is not consumed by any shot: Mara: "the tide turned."',
        )

    def test_first_consumption_error_stops_the_cascade(self) -> None:
        script = SAMPLE_SCRIPT + "Visitor: Wait.\n"
        shots = self._shots([self._row("Visitor", "Wrong words.")], [self._row("Mara", "Also wrong.")])
        for flags, rc, err, _ in self._run(shots=shots, script=script):
            self.assertEqual(rc, 1, err)
            self.assertEqual(err.count("does not match script.md"), 1, f"{flags}: {err}")
            self.assertNotIn("is not consumed by any shot", err)

    def test_inventory_line_with_colon_is_ignored(self) -> None:
        script = SAMPLE_SCRIPT + "Props: chronometer, loupe\n"
        shots = self._shots([self._row("Mara", self.LINE)])
        self._assert_ok(self._run(shots=shots, script=script))

    def test_bracket_line_with_colon_is_parsed(self) -> None:
        script = f"# Harbor Time\nMara [VO, delivery: calm]: {self.LINE}\n"
        shots = self._shots([self._row("Mara", self.LINE)])
        self._assert_ok(self._run(shots=shots, script=script))

    def test_base_character_name_accepts_costume_cast_key(self) -> None:
        shots = self._shots([self._row("Mara_coat", self.LINE)])
        self._assert_ok(self._run(shots=shots))

    def test_costume_cast_key_name_accepts_base_speaker(self) -> None:
        script = f"# Harbor Time\nMara_coat: {self.LINE}\n"
        shots = self._shots([self._row("Mara", self.LINE)])
        self._assert_ok(self._run(shots=shots, script=script))

    def test_missing_script_with_dialogue_is_reported_once(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE)], [self._row("Mara", "Mind the tide.")])
        expected = "script.md is missing or empty, but shot 'ka01' has dialogue"
        results = self._run(shots=shots, mutate=lambda film: (film / "script.md").unlink())
        self._assert_error(results, expected)
        for _, _, err, _ in results:
            self.assertEqual(err.count("script.md is missing or empty"), 1, err)

    def test_empty_and_whitespace_script_with_dialogue_is_rejected(self) -> None:
        for script in ("", "  \n\n\t\n"):
            with self.subTest(script=script):
                self._assert_error(
                    self._run(script=script),
                    "script.md is missing or empty, but shot 'ka01' has dialogue",
                )

    def test_silent_strip_ignores_script_dialogue_lines(self) -> None:
        shots = self._shots([])
        self._assert_ok(self._run(shots=shots, audio_mode="silent_strip"))

    # Task 2: speech units and speech_units

    def test_count_speech_units(self) -> None:
        cases = (
            ("You came before the tide turned.", 6),
            ("One two three four five six seven eight nine ten eleven twelve.", 12),
            ("Don't stop, it's 3 o'clock.", 5),
            ("Don’t stop.", 2),
            ("Bạn đến trước khi thủy triều đổi.", 7),
            ("你赶在潮水转向之前来了。", 11),
            ("私は猫です。", 5),
            ("おはようOK", 5),
            ("カタカナ", 4),
            ("", 0),
            ("... --- !!!", 0),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(compile_film.count_speech_units(text), expected)

    def test_count_speech_units_is_the_same_for_nfc_and_nfd(self) -> None:
        import unicodedata

        for text in ("Bạn đến trước khi thủy triều đổi.", "Elle a dit : « c’est déjà là. »"):
            nfc = unicodedata.normalize("NFC", text)
            nfd = unicodedata.normalize("NFD", text)
            self.assertNotEqual(nfc, nfd)
            self.assertEqual(compile_film.count_speech_units(nfd), compile_film.count_speech_units(nfc))

    def test_thai_row_without_speech_units_is_rejected(self) -> None:
        script = "# Harbor Time\nMara: สวัสดีค่ะ\n"
        shots = self._shots([self._row("Mara", "สวัสดีค่ะ")])
        self._assert_error(
            self._run(shots=shots, script=script),
            "shot 'ka01' dialogue row 1 needs speech_units, "
            "because Thai, Lao, Khmer, and Myanmar text has no word spaces",
        )

    def test_lao_khmer_and_myanmar_rows_need_speech_units(self) -> None:
        for language, words in (("Lao", "ສະບາຍດີ"), ("Khmer", "សួស្តី"), ("Myanmar", "မင်္ဂလာပါ")):
            with self.subTest(language=language):
                shots = self._shots([self._row("Mara", words)])
                self._assert_error(
                    self._run(shots=shots, script=f"Mara: {words}\n"),
                    "shot 'ka01' dialogue row 1 needs speech_units, "
                    "because Thai, Lao, Khmer, and Myanmar text has no word spaces",
                )

    def test_thai_row_density_uses_speech_units(self) -> None:
        script = "# Harbor Time\nMara: สวัสดีค่ะ\n"
        shots = self._shots([self._row("Mara", "สวัสดีค่ะ", speech_units=20)])
        self._assert_ok(self._run(shots=shots, script=script))
        shots = self._shots([self._row("Mara", "สวัสดีค่ะ", speech_units=22)])
        self._assert_error(
            self._run(shots=shots, script=script),
            "shot 'ka01' dialogue density 2.75 units/s exceeds 2.5 units/s (22 speech units in 8s); "
            "split across shots without rewriting script.md",
        )

    def test_speech_units_overrides_the_automatic_count(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE, speech_units=40)])
        self._assert_error(
            self._run(shots=shots),
            "shot 'ka01' dialogue density 5.00 units/s exceeds 2.5 units/s (40 speech units in 8s); "
            "split across shots without rewriting script.md",
        )
        shots = self._shots([self._row("Mara", self.LINE, speech_units=1)])
        self._assert_ok(self._run(shots=shots))

    def test_density_sums_the_row_units_of_the_shot(self) -> None:
        line_a = "One two three four five six seven eight nine ten."
        script = f"# Harbor Time\nMara: {line_a}\nMara: {line_a}\n"
        shots = self._shots([self._row("Mara", line_a), self._row("Mara", line_a)])
        shots["shots"][0]["duration"] = 4
        self._assert_error(
            self._run(shots=shots, script=script),
            "shot 'ka01' dialogue density 5.00 units/s exceeds 2.5 units/s (20 speech units in 4s); "
            "split across shots without rewriting script.md",
        )

    def test_speech_units_must_be_a_positive_integer(self) -> None:
        for bad in ("5", 2.5, True, False, 0, -3, [3]):
            with self.subTest(value=bad):
                shots = self._shots([self._row("Mara", self.LINE, speech_units=bad)])
                self._assert_error(
                    self._run(shots=shots),
                    "shot 'ka01' dialogue row 1 field speech_units must be an integer from 1 to 1000",
                )

    def test_nfd_vietnamese_row_matches_nfc_script_line(self) -> None:
        import unicodedata

        text = "Bạn đến trước khi thủy triều đổi."
        nfc = unicodedata.normalize("NFC", text)
        nfd = unicodedata.normalize("NFD", text)
        self.assertNotEqual(nfc, nfd)
        shots = self._shots([self._row("Mara", nfd)])
        for flags, rc, err, by_id in self._run(shots=shots, script=f"# Harbor Time\nMara: {nfc}\n"):
            self.assertEqual(rc, 0, f"{flags}: {err}")
            if flags != ["--check-only"]:
                self.assertIn(f'"{nfd}"', by_id["ka01"]["params"]["prompt"])
                self.assertEqual(by_id["ka01-vo01"]["params"]["text"], nfd)

    def test_nfc_vietnamese_row_matches_nfd_script_line(self) -> None:
        import unicodedata

        text = "Bạn đến trước khi thủy triều đổi."
        shots = self._shots([self._row("Mara", unicodedata.normalize("NFC", text))])
        script = "# Harbor Time\nMara: " + unicodedata.normalize("NFD", text) + "\n"
        self._assert_ok(self._run(shots=shots, script=script))

    # Fix 1

    def test_null_speech_units_means_absent(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE, speech_units=None)])
        self._assert_ok(self._run(shots=shots))

    def test_null_speech_units_uses_the_automatic_count(self) -> None:
        line = "One two three four five six seven eight nine ten."
        script = f"# Harbor Time\nMara: {line}\nMara: {line}\n"
        shots = self._shots([self._row("Mara", line, speech_units=None), self._row("Mara", line)])
        shots["shots"][0]["duration"] = 4
        self._assert_error(
            self._run(shots=shots, script=script),
            "shot 'ka01' dialogue density 5.00 units/s exceeds 2.5 units/s (20 speech units in 4s); "
            "split across shots without rewriting script.md",
        )

    def test_thai_row_with_null_speech_units_needs_speech_units(self) -> None:
        shots = self._shots([self._row("Mara", "สวัสดีค่ะ", speech_units=None)])
        self._assert_error(
            self._run(shots=shots, script="# Harbor Time\nMara: สวัสดีค่ะ\n"),
            "shot 'ka01' dialogue row 1 needs speech_units, "
            "because Thai, Lao, Khmer, and Myanmar text has no word spaces",
        )

    def test_speech_units_upper_bound_is_1000(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE, speech_units=1000)])
        results = self._run(shots=shots, mutate=lambda film: self._set_duration(film, 400))
        for flags, _, err, _ in results:
            self.assertNotIn("must be an integer from 1 to 1000", err, flags)
        for bad in (1001, 9 * 10**4299):
            with self.subTest(value=bad):
                shots = self._shots([self._row("Mara", self.LINE, speech_units=bad)])
                self._assert_error(
                    self._run(shots=shots),
                    "shot 'ka01' dialogue row 1 field speech_units must be an integer from 1 to 1000",
                )

    @staticmethod
    def _set_duration(film: Path, duration: object) -> None:
        shots_path = film / "shots.json"
        doc = json.loads(shots_path.read_text(encoding="utf-8"))
        doc["shots"][0]["duration"] = duration
        shots_path.write_text(json.dumps(doc), encoding="utf-8")

    def test_huge_integer_duration_is_reported_without_overflow(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE)])
        shots["shots"][0]["duration"] = 10**400
        self._assert_error(
            self._run(shots=shots),
            "shot 'ka01' duration " + str(10**400) + "s not in allowed durations for model",
        )

    def test_density_error_with_a_large_duration_does_not_use_float(self) -> None:
        shots = self._shots([self._row("Mara", self.LINE, speech_units=1000)])
        shots["shots"][0]["duration"] = 10**20
        for _, _, err, _ in self._run(shots=shots):
            self.assertNotIn("dialogue density", err)

    def test_density_boundary_is_exact(self) -> None:
        self._assert_ok(self._run(shots=self._shots([self._row("Mara", self.LINE, speech_units=20)])))
        self._assert_error(
            self._run(shots=self._shots([self._row("Mara", self.LINE, speech_units=21)])),
            "shot 'ka01' dialogue density 2.62 units/s exceeds 2.5 units/s (21 speech units in 8s); "
            "split across shots without rewriting script.md",
        )

    def test_non_dialogue_line_with_long_whitespace_parses_quickly(self) -> None:
        cast = sample_bible()["cast"]
        start = time.monotonic()
        parsed = compile_film._parse_script_dialogue("Mara" + " " * 20000 + "!", cast)
        self.assertEqual(parsed, [])
        self.assertLess(time.monotonic() - start, 2)

    def test_padded_base_character_does_not_replace_the_cast_key_name(self) -> None:
        cast = sample_bible()["cast"]
        cast["Mara_coat"]["base_character"] = "Mara "
        self.assertEqual(compile_film._parse_script_dialogue("Mara : Wait.", cast), [(1, "Mara", "Wait.")])
        bible = sample_bible()
        bible["cast"]["Mara_coat"]["base_character"] = "Mara "
        shots = self._shots([self._row("Mara", self.LINE)])
        self._assert_ok(self._run(shots=shots, bible=bible))

    def test_padded_base_character_alone_is_not_a_script_name(self) -> None:
        cast = sample_bible()["cast"]
        cast["Mara_coat"]["base_character"] = "Harbor "
        self.assertEqual(compile_film._parse_script_dialogue("Harbor : Wait.", cast), [])

    def test_script_name_must_end_at_the_name_boundary(self) -> None:
        cast = sample_bible()["cast"]
        self.assertEqual(compile_film._parse_script_dialogue("Marat: hi", cast), [])
        self.assertEqual(compile_film._parse_script_dialogue("Mara : hi", cast), [(1, "Mara", "hi")])
        self.assertEqual(compile_film._parse_script_dialogue("Mara:", cast), [])

    def test_bracket_in_a_base_character_name_is_part_of_the_name(self) -> None:
        cast = sample_bible()["cast"]
        cast["Mara_coat"]["base_character"] = "Mara [Retired]"
        self.assertEqual(
            compile_film._parse_script_dialogue("Mara [Retired]: Wait.", cast), [(1, "Mara [Retired]", "Wait.")]
        )
        self.assertEqual(
            compile_film._parse_script_dialogue("Mara [VO, delivery: calm]: words", cast), [(1, "Mara", "words")]
        )

    def test_bracket_base_character_name_accepts_the_costume_cast_key(self) -> None:
        bible = sample_bible()
        bible["cast"]["Mara_coat"]["base_character"] = "Mara [Retired]"
        shots = self._shots([self._row("Mara_coat", "Wait.")])
        shots["shots"][0]["primary_subject"] = "Mara_coat"
        self._assert_ok(self._run(shots=shots, script="# Harbor Time\nMara [Retired]: Wait.\n", bible=bible))

    def test_blank_words_row_still_reports_the_missing_script(self) -> None:
        shots = self._shots([self._row("Mara", "   ")])
        results = self._run(shots=shots, mutate=lambda film: (film / "script.md").unlink())
        for flags, rc, err, _ in results:
            self.assertEqual(rc, 1, f"{flags}: {err}")
            self.assertIn("COMPILE ERROR: script.md is missing or empty, but shot 'ka01' has dialogue", err)
            self.assertIn("COMPILE ERROR: shot 'ka01' dialogue row 1 field words is empty", err)

    def test_utf8_bom_does_not_hide_the_first_dialogue_line(self) -> None:
        self._assert_ok(self._run(script=f"\ufeffMara: {self.LINE}\n"))

    def test_invalid_utf8_script_keeps_the_error(self) -> None:
        def corrupt(film: Path) -> None:
            (film / "script.md").write_bytes(b"Mara: \xff\xfe\n")

        for flags, rc, err, _ in self._run(mutate=corrupt):
            self.assertEqual(rc, 1, f"{flags}: {err}")
            self.assertIn("COMPILE ERROR: script.md is not valid UTF-8:", err)

    def test_run_helper_requires_requests_json_after_a_writing_compile(self) -> None:
        with mock.patch.object(compile_film, "main", return_value=0):
            with self.assertRaises(AssertionError):
                self._run()

    # Task 3: voiceover lip policy and docs

    def test_voiceover_post_video_prompt_keeps_the_spoken_line_and_audio_stays_off(self) -> None:
        for flags, rc, err, by_id in self._run(audio_mode="voiceover_post"):
            self.assertEqual(rc, 0, f"{flags}: {err}")
            if flags == ["--check-only"]:
                continue
            self.assertIn('Mara says, quiet, measured: "You came before the tide turned."', by_id["ka01"]["params"]["prompt"])
            self.assertIs(by_id["ka01"]["params"]["audio"], False)
            self.assertEqual(by_id["ka01-vo01"]["params"]["text"], self.LINE)

    VOICEOVER_DOCS = (
        "skills/film-studio/references/directorial-vision.md",
        "agents/script-breakdown.md",
        "agents/qa-reviewer.md",
        "skills/film-studio/references/assembly-and-review.md",
        "skills/film-studio/SKILL.md",
    )

    def test_docs_state_voiceover_on_camera_lip_movement(self) -> None:
        for rel in self.VOICEOVER_DOCS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("characters speak on camera and move their lips", text, rel)
        for rel, phrases in (
            ("skills/film-studio/references/directorial-vision.md", ("Stage 6 aligns it to the shot", "Sync is approximate")),
            ("skills/film-studio/SKILL.md", ("Sync is approximate",)),
            ("agents/qa-reviewer.md", ("visibly speaks during the line", "gross mismatch")),
            ("skills/film-studio/references/assembly-and-review.md", ("visibly speaks during the line", "gross mismatch")),
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for phrase in phrases:
                self.assertIn(phrase, text, f"{rel} lacks: {phrase}")

    def test_no_doc_says_voiceover_post_has_no_lip_sync(self) -> None:
        stale = re.compile(r"without on-camera lip[- ]?sync|no on-camera lip|without (?:any )?lip movement", re.IGNORECASE)
        for folder in ("skills", "agents", "commands"):
            for path in sorted((ROOT / folder).rglob("*.md")):
                self.assertIsNone(stale.search(path.read_text(encoding="utf-8")), str(path.relative_to(ROOT)))

    def test_speech_unit_docs_cite_the_basis_and_state_the_rules(self) -> None:
        cinematic = (ROOT / "skills/film-studio/references/cinematic-language.md").read_text(encoding="utf-8")
        for phrase in (
            "Pellegrino, Coupé, and Marsico",
            "A cross-language perspective on speech information rate",
            "*Language* 87(3), 2011",
            "Table 1",
            "https://www.livinglanguage.com/fulltext/pellegrino/Pellegrino_to%20appear_Language.pdf",
            "5.22 syllables per second for Vietnamese",
            "5.18 for Mandarin",
            "6.19 for English",
            "7.84 for Japanese",
            "read speech",
            "Prompt-facing prose stays English",
            "age and format checks are English-only",
        ):
            self.assertIn(phrase, cinematic, f"cinematic-language.md lacks: {phrase}")
        for rel in ("skills/film-studio/references/cinematic-language.md", "agents/cinematographer.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for phrase in (
                "speech units",
                "`speech_units`",
                "2.5 speech units per second",
                "Thai, Lao, Khmer, and Myanmar",
                "`Name: words`",
                "`Name [ ... ]: words`",
                "ordered consumption",
                "split across consecutive shots",
            ):
                self.assertIn(phrase, text, f"{rel} lacks: {phrase}")

    def test_stage_zero_requires_a_voice_model_for_the_dialogue_language(self) -> None:
        for rel in ("skills/film-studio/SKILL.md", "commands/new.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("support the dialogue language", text, rel)


if __name__ == "__main__":
    unittest.main()
