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
import shutil
import stat
import subprocess
import sys
import tempfile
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
                    "corner, tall rain-streaked window on screen-right wall, Mara seated screen-left"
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
                "framing": "wide two-shot across the oak workbench",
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


def write_project_fixtures(
    film_dir: Path,
    bible: dict | None = None,
    shots: dict | None = None,
    script: str = SAMPLE_SCRIPT,
    models_doc: dict | None = None,
) -> None:
    (film_dir / "script.md").write_text(script, encoding="utf-8")
    (film_dir / "treatment.md").write_text("# Treatment\nQuiet nocturnal chamber drama.\n", encoding="utf-8")
    (film_dir / "bible.json").write_text(json.dumps(bible or sample_bible(), indent=2), encoding="utf-8")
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

            # shots gate requires models.json and tracks its sha256
            models_backup = (film / "models.json").read_text(encoding="utf-8")
            (film / "models.json").unlink()
            missing_models = run_py("gate_state.py", "approve", str(film), "--gate", "shots")
            self.assertNotEqual(missing_models.returncode, 0)
            self.assertIn("models.json", missing_models.stderr)

            (film / "models.json").write_text(models_backup, encoding="utf-8")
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

            # canary gate also includes models.json
            req_hash = "a" * 64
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
            s["shots"][1]["initial_frame"] = "plates/ka02_start.png"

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
                ("wps_over_2_5", "wps", bad_wps),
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
                    script += "\nMara: One two three four five six seven eight nine ten eleven twelve.\n"
                write_project_fixtures(film, b, s, script, models_doc=m)
                res = run_py("compile_film.py", str(film))
                self.assertNotEqual(res.returncode, 0, f"expected {label} to fail compilation")
                self.assertIn(
                    expected_substr,
                    res.stderr.lower(),
                    f"case {label} failed for wrong reason: {res.stderr}",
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
            self.assertTrue(all(rf["sha256"] is None for rf in r1["reference_files"]))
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
            self.assertEqual(r2["params"]["prompt"], r2s["params"]["prompt"])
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
            write_project_fixtures(film)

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
            write_project_fixtures(film, shots=shots)

            # Before file exists -> source "file" with sha256 None
            res1 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res1.returncode, 0, res1.stderr)
            req1 = json.loads((film / "build" / "requests.json").read_text(encoding="utf-8"))["requests"][0]
            self.assertEqual(
                req1["start_frame"],
                {"path": "plates/workshop_wide.png", "source": "file", "sha256": None},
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


if __name__ == "__main__":
    unittest.main()
