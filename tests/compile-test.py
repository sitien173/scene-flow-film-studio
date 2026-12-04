#!/usr/bin/env python3
"""Offline unit and integration tests for film-studio Python scripts."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "film-studio" / "scripts"
CLIP_QA = ROOT / "skills" / "video-production" / "clip_qa.py"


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
                "voice": "Kore",
                "rung": 1,
                "entity_id": "ent-mara-01",
                "plate": "plates/cast_turnaround_01.png",
                "rung_blocker": "",
            },
            "Mara_coat": {
                "base_character": "Mara",
                "gender_noun": "a woman",
                "face_prompt": "a woman with silver-streaked dark hair in a low knot, dark eyes, plain background",
                "body_prompt": "heavy navy wool coat, collar turned up, no print",
                "wardrobe_token": "the heavy navy wool coat",
                "voice": "Kore",
                "rung": 1,
                "entity_id": "ent-mara-02",
                "plate": "plates/cast_turnaround_02.png",
                "rung_blocker": "",
            },
            "Visitor": {
                "base_character": "Visitor",
                "gender_noun": "a man",
                "face_prompt": "a man with short grey beard, weathered cheekbones, plain background",
                "body_prompt": "plain dark oilskin jacket",
                "wardrobe_token": "the plain dark oilskin jacket",
                "voice": "Charon",
                "rung": 1,
                "entity_id": "ent-vis-01",
                "plate": "plates/cast_turnaround_03.png",
                "rung_blocker": "",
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


def write_project_fixtures(film_dir: Path, bible: dict | None = None, shots: dict | None = None, script: str = SAMPLE_SCRIPT) -> None:
    (film_dir / "script.md").write_text(script, encoding="utf-8")
    (film_dir / "treatment.md").write_text("# Treatment\nQuiet nocturnal chamber drama.\n", encoding="utf-8")
    (film_dir / "bible.json").write_text(json.dumps(bible or sample_bible(), indent=2), encoding="utf-8")
    (film_dir / "shots.json").write_text(json.dumps(shots or sample_shots(), indent=2), encoding="utf-8")


class FilmStudioScriptsTest(unittest.TestCase):
    def test_new_film_and_autonomous_credit_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            bad = run_py("new_film.py", str(film), "--title", "Harbor", "--mode", "autonomous")
            self.assertEqual(bad.returncode, 2, bad.stderr)
            self.assertIn("--max-credits", bad.stderr)

            ok = run_py(
                "new_film.py",
                str(film),
                "--title",
                "Harbor",
                "--aspect",
                "16:9",
                "--lane",
                "A",
                "--project-id",
                "proj-123",
                "--mode",
                "autonomous",
                "--max-credits",
                "40",
                "--json",
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(prod["credit_ceiling"], 40)
            self.assertEqual(prod["lane"], "A")
            self.assertTrue((film / "plates").is_dir())
            self.assertTrue((film / "build" / "prompts").is_dir())

    def test_gate_state_hash_invalidation_and_budget_caps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            self.assertEqual(
                run_py("new_film.py", str(film), "--title", "Harbor", "--mode", "autonomous", "--max-credits", "25").returncode,
                0,
            )
            write_project_fixtures(film)

            self.assertEqual(run_py("gate_state.py", "approve", str(film), "--gate", "script").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "check", str(film), "--gate", "script").returncode, 0)

            # Mutate script.md -> gate reopens
            (film / "script.md").write_text(SAMPLE_SCRIPT + "\nVisitor: It never waits.\n", encoding="utf-8")
            stale = run_py("gate_state.py", "check", str(film), "--gate", "script")
            self.assertNotEqual(stale.returncode, 0)

            # Budget ceiling enforcement (exit 45) and 2-reroll cap
            s1 = run_py("gate_state.py", "log-submit", str(film), "--shot", "ka01", "--command", "gflow video r2v ...", "--quoted-credits", "15")
            self.assertEqual(s1.returncode, 0, s1.stderr)
            self.assertEqual(
                run_py("gate_state.py", "record-result", str(film), "--shot", "ka01", "--state", "succeeded", "--charged-credits", "15", "--qa-status", "fail").returncode,
                0,
            )
            over = run_py("gate_state.py", "log-submit", str(film), "--shot", "ka01", "--command", "gflow video r2v ...", "--quoted-credits", "15")
            self.assertEqual(over.returncode, 45)

            # Raise ceiling via production.json to test 2-reroll cap
            prod = json.loads((film / "production.json").read_text(encoding="utf-8"))
            prod["credit_ceiling"] = 100
            (film / "production.json").write_text(json.dumps(prod), encoding="utf-8")
            self.assertEqual(run_py("gate_state.py", "log-submit", str(film), "--shot", "ka01", "--command", "c2", "--quoted-credits", "10").returncode, 0)
            self.assertEqual(run_py("gate_state.py", "record-result", str(film), "--shot", "ka01", "--state", "failed", "--charged-credits", "0", "--qa-status", "fail").returncode, 0)
            third = run_py("gate_state.py", "log-submit", str(film), "--shot", "ka01", "--command", "c3", "--quoted-credits", "10")
            self.assertEqual(third.returncode, 2)
            self.assertIn("reroll", third.stderr.lower())

    def test_compile_film_valid_lane_a_and_rebill_diff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor", "--lane", "A", "--project-id", "proj-1")
            write_project_fixtures(film)

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["rebill_count"], 2)

            p1 = (film / "build" / "prompts" / "ka01.txt").read_text(encoding="utf-8")
            self.assertTrue(p1.startswith("full-frame 16:9 image filling the entire frame edge to edge, no bars, no border."))
            self.assertIn("oak workbench spanning center-left to center-right", p1)
            self.assertIn('Mara says, quiet, measured: "You came before the tide turned."', p1)
            self.assertLessEqual(len(p1), 1400)
            self.assertTrue((film / "build" / "run.sh").is_file())
            self.assertTrue((film / "build" / "movie.toml").is_file())

            # Re-compile with zero edits -> 0 rebill shots
            res2 = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(json.loads(res2.stdout)["rebill_count"], 0)

            # Edit only ka02 action -> 1 rebill shot
            shots = sample_shots()
            shots["shots"][1]["action"] = "Mara closes the brass lid firmly with her thumb"
            (film / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")
            res3 = run_py("compile_film.py", str(film), "--json")
            p3 = json.loads(res3.stdout)
            self.assertEqual(p3["rebill_count"], 1)
            self.assertEqual(p3["rebill_shots"], ["ka02"])

    def test_compile_film_rejects_cinematography_and_engine_violations(self) -> None:
        cases: list[tuple[str, callable]] = []

        def bad_format(b: dict, s: dict) -> None:
            b["style_tokens"] = "cinematic 35mm film grain look"

        def bad_light_journey(b: dict, s: dict) -> None:
            b["locations"]["workshop"]["lighting_states"]["lamp_warm"] = "sunlight strikes the top and travels down the wall"

        def bad_age(b: dict, s: dict) -> None:
            b["cast"]["Mara"]["face_prompt"] = "a 32-year-old woman with dark hair"

        def bad_wps(b: dict, s: dict) -> None:
            s["shots"][0]["duration"] = 4
            s["shots"][0]["dialogue"] = [
                {"speaker": "Mara", "delivery": "calm", "words": "One two three four five six seven eight nine ten eleven twelve."}
            ]

        def bad_axis(b: dict, s: dict) -> None:
            b["setups"]["A_WIDE"]["axis_owner"] = "Visitor"

        def bad_shot_id(b: dict, s: dict) -> None:
            s["shots"][0]["id"] = "shot_01"

        def bad_overlength(b: dict, s: dict) -> None:
            s["shots"][0]["action"] = " Mara adjusts the brass bezel carefully." * 35

        def bad_chain_omni(b: dict, s: dict) -> None:
            s["shots"][1]["mode"] = "chain"
            s["shots"][1]["model"] = "omni-1.2"

        def bad_retired_model(b: dict, s: dict) -> None:
            s["shots"][0]["model"] = "veo-quality"

        def bad_costume_face_mismatch(b: dict, s: dict) -> None:
            b["cast"]["Mara_coat"]["face_prompt"] = "a woman with blonde hair"

        cases.extend(
            [
                ("film_format", bad_format),
                ("light_journey", bad_light_journey),
                ("age_word", bad_age),
                ("wps_over_2_5", bad_wps),
                ("axis_break", bad_axis),
                ("shot_id_regex", bad_shot_id),
                ("over_1400_chars", bad_overlength),
                ("chain_omni", bad_chain_omni),
                ("retired_model", bad_retired_model),
                ("costume_face_mismatch", bad_costume_face_mismatch),
            ]
        )

        for label, mutator in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                film = Path(tmp) / "harbor"
                run_py("new_film.py", str(film), "--title", "Harbor", "--lane", "A", "--project-id", "proj-1")
                b = copy.deepcopy(sample_bible())
                s = copy.deepcopy(sample_shots())
                script = SAMPLE_SCRIPT
                mutator(b, s)
                if label == "wps_over_2_5":
                    script += "\nMara: One two three four five six seven eight nine ten eleven twelve.\n"
                write_project_fixtures(film, b, s, script)
                res = run_py("compile_film.py", str(film))
                self.assertNotEqual(res.returncode, 0, f"expected {label} to fail compilation")

    def test_lane_b_degradation_and_review_board_with_clip_qa(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "harbor"
            run_py("new_film.py", str(film), "--title", "Harbor <Night>", "--lane", "B", "--project-id", "proj-b")
            b = sample_bible()
            for member in b["cast"].values():
                member["rung"] = 2
                member["entity_id"] = ""
                member["rung_blocker"] = "flow.google.com character create exits 7"
            write_project_fixtures(film, b, sample_shots())

            res = run_py("compile_film.py", str(film), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((film / "build" / "run.sh").is_file())
            self.assertFalse((film / "build" / "movie.toml").exists())

            # Synthesize a tiny 2-second clip matching ka01.mp4 and run clip_qa.py + build_review.py
            clip_path = film / "clips" / "ka01.mp4"
            ff = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=size=320x180:rate=24:duration=2",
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
                    str(clip_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(ff.returncode, 0, ff.stderr)

            qa = subprocess.run(
                [sys.executable, str(CLIP_QA), str(film / "clips")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(qa.returncode, 0, qa.stderr)
            self.assertTrue((film / "clips" / "ka01_1fps.png").is_file())
            self.assertTrue((film / "clips" / "motion.json").is_file())
            self.assertTrue((film / "clips" / "motion_face.json").is_file())

            (film / "qa" / "verdicts.json").write_text(
                json.dumps({"ka01": {"status": "PASS", "defects": [], "transcript": "You came before the tide turned."}}),
                encoding="utf-8",
            )
            rev = run_py("build_review.py", str(film), "--json")
            self.assertEqual(rev.returncode, 0, rev.stderr)
            html_text = (film / "review" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Harbor &lt;Night&gt;", html_text)
            self.assertIn("../clips/ka01_1fps.png", html_text)
            self.assertIn("ka01", html_text)


if __name__ == "__main__":
    unittest.main()
