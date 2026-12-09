#!/usr/bin/env python3
"""Synthetic ffmpeg-based tests for skills/film-studio/scripts/clip_check.py."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "film-studio" / "scripts"
CLIP_CHECK = SCRIPTS / "clip_check.py"

EXPECTED_KEYS = {
    "has_video",
    "has_audio",
    "duration_s",
    "width",
    "height",
    "aspect_ok",
    "av_duration_delta_s",
    "black_segments",
    "freeze_segments",
    "strip_path",
    "pass",
}


def run_clip_check(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLIP_CHECK), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )


def run_ffmpeg(*args: str) -> None:
    res = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr}")


def probe_image_size(path: Path) -> tuple[int, int]:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=30,
    )
    stream = json.loads(res.stdout)["streams"][0]
    return int(stream["width"]), int(stream["height"])


def make_normal_clip(out_path: Path, *, duration: float = 4.0, width: int = 320, height: int = 180, with_audio: bool = True) -> None:
    cmd = [
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size={width}x{height}:rate=24:duration={duration}",
    ]
    if with_audio:
        cmd.extend(["-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}"])
    cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p"])
    if with_audio:
        cmd.extend(["-c:a", "aac"])
    cmd.append(str(out_path))
    run_ffmpeg(*cmd)


def make_black_middle_clip(out_path: Path) -> None:
    run_ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=320x180:rate=24:duration=1",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:size=320x180:rate=24:duration=2",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=320x180:rate=24:duration=1",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=4",
        "-filter_complex",
        "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
        "-map",
        "[v]",
        "-map",
        "3:a",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(out_path),
    )


def make_frozen_clip(out_path: Path) -> None:
    # 2 s moving video + 2 s cloned last frame (freezes to EOF with no freeze_end marker)
    run_ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=320x180:rate=24:duration=2",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=4",
        "-vf",
        "tpad=stop_mode=clone:stop_duration=2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(out_path),
    )


def make_mismatched_av_clip(out_path: Path) -> None:
    # 4.0 s video with 3.5 s audio (0.5 s shorter)
    run_ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=320x180:rate=24:duration=4",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=3.5",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        str(out_path),
    )


class ClipCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            raise unittest.SkipTest("ffmpeg not found")

    def test_directory_pass_normal_and_strip_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clips = Path(tmp) / "clips"
            clips.mkdir()
            make_normal_clip(clips / "ka01.mp4", duration=4.0, width=320, height=180, with_audio=True)
            make_normal_clip(clips / "ka02.mp4", duration=5.0, width=320, height=180, with_audio=False)

            res = run_clip_check(str(clips), "--aspect", "16:9", "--json")
            self.assertEqual(res.returncode, 0, res.stderr)

            stdout_doc = json.loads(res.stdout)
            report_path = clips / "clip_check.json"
            self.assertTrue(report_path.is_file(), "expected clip_check.json to be written")
            file_doc = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(stdout_doc, file_doc)
            self.assertEqual(set(file_doc.keys()), {"clips"})
            self.assertEqual(set(file_doc["clips"].keys()), {"ka01", "ka02"})

            ka01 = file_doc["clips"]["ka01"]
            self.assertEqual(set(ka01.keys()), EXPECTED_KEYS)
            self.assertIs(ka01["has_video"], True)
            self.assertIs(ka01["has_audio"], True)
            self.assertIsInstance(ka01["duration_s"], float)
            self.assertAlmostEqual(ka01["duration_s"], 4.0, delta=0.2)
            self.assertEqual(ka01["width"], 320)
            self.assertEqual(ka01["height"], 180)
            self.assertIs(ka01["aspect_ok"], True)
            self.assertIsInstance(ka01["av_duration_delta_s"], float)
            self.assertLessEqual(ka01["av_duration_delta_s"], 0.1)
            self.assertEqual(ka01["black_segments"], [])
            self.assertEqual(ka01["freeze_segments"], [])
            self.assertEqual(ka01["strip_path"], "ka01_1fps.png")
            self.assertIs(ka01["pass"], True)

            strip1 = clips / "ka01_1fps.png"
            self.assertTrue(strip1.is_file())
            self.assertGreater(strip1.stat().st_size, 0)
            self.assertEqual(probe_image_size(strip1), (1280, 180))

            # Silent 5 s clip: has_audio False, av_duration_delta_s None, 2 rows (ceil(5/4)=2 -> 1280x360)
            ka02 = file_doc["clips"]["ka02"]
            self.assertEqual(set(ka02.keys()), EXPECTED_KEYS)
            self.assertIs(ka02["has_video"], True)
            self.assertIs(ka02["has_audio"], False)
            self.assertIsNone(ka02["av_duration_delta_s"])
            self.assertIs(ka02["aspect_ok"], True)
            self.assertEqual(ka02["strip_path"], "ka02_1fps.png")
            self.assertIs(ka02["pass"], True)

            strip2 = clips / "ka02_1fps.png"
            self.assertTrue(strip2.is_file())
            self.assertEqual(probe_image_size(strip2), (1280, 360))

    def test_directory_detects_black_freeze_aspect_and_exits_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clips = Path(tmp) / "clips"
            clips.mkdir()
            make_normal_clip(clips / "ok01.mp4", duration=4.0, width=320, height=180)
            make_black_middle_clip(clips / "bl01.mp4")
            make_frozen_clip(clips / "fr01.mp4")
            make_normal_clip(clips / "ar01.mp4", duration=4.0, width=180, height=320)
            make_mismatched_av_clip(clips / "mm01.mp4")

            res = run_clip_check(str(clips), "--aspect", "16:9")
            self.assertEqual(res.returncode, 1, f"expected exit 1 with failing clips; stderr={res.stderr}")

            report = json.loads((clips / "clip_check.json").read_text(encoding="utf-8"))
            rows = report["clips"]
            self.assertEqual(set(rows.keys()), {"ok01", "bl01", "fr01", "ar01", "mm01"})
            for stem, row in rows.items():
                self.assertEqual(set(row.keys()), EXPECTED_KEYS, f"wrong keys for {stem}")
                self.assertEqual(row["strip_path"], f"{stem}_1fps.png")
                self.assertTrue((clips / f"{stem}_1fps.png").is_file(), f"missing strip for {stem}")

            self.assertIs(rows["ok01"]["pass"], True)

            # Black segment in middle -> black_segments non-empty, pass False
            bl = rows["bl01"]
            self.assertIs(bl["pass"], False)
            self.assertGreaterEqual(len(bl["black_segments"]), 1)
            seg_b = bl["black_segments"][0]
            self.assertEqual(set(seg_b.keys()), {"start_s", "end_s"})
            self.assertAlmostEqual(seg_b["start_s"], 1.0, delta=0.2)
            self.assertAlmostEqual(seg_b["end_s"], 3.0, delta=0.2)

            # Frozen segment running to EOF -> freeze_segments non-empty, ends at duration_s, pass False
            fr = rows["fr01"]
            self.assertIs(fr["pass"], False)
            self.assertEqual(fr["black_segments"], [])
            self.assertGreaterEqual(len(fr["freeze_segments"]), 1)
            seg_f = fr["freeze_segments"][-1]
            self.assertEqual(set(seg_f.keys()), {"start_s", "end_s"})
            self.assertAlmostEqual(seg_f["start_s"], 2.0, delta=0.2)
            self.assertAlmostEqual(seg_f["end_s"], fr["duration_s"], delta=0.05)

            # 9:16 clip checked against 16:9 -> aspect_ok False, pass False
            ar = rows["ar01"]
            self.assertEqual(ar["width"], 180)
            self.assertEqual(ar["height"], 320)
            self.assertIs(ar["aspect_ok"], False)
            self.assertEqual(ar["black_segments"], [])
            self.assertEqual(ar["freeze_segments"], [])
            self.assertIs(ar["pass"], False)

            # 0.5 s AV mismatch: clip pass does not enforce final parity gate, but delta is measured
            mm = rows["mm01"]
            self.assertIs(mm["has_audio"], True)
            self.assertIsInstance(mm["av_duration_delta_s"], float)
            self.assertAlmostEqual(mm["av_duration_delta_s"], 0.5, delta=0.15)
            self.assertIs(mm["pass"], True)

    def test_final_mode_av_parity_gate_and_no_strip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            final_dir = Path(tmp) / "final"
            final_dir.mkdir()
            ok_cut = final_dir / "ok_cut.mp4"
            bad_cut = final_dir / "bad_cut.mp4"
            silent_cut = final_dir / "silent_cut.mp4"
            make_normal_clip(ok_cut, duration=4.0, width=320, height=180, with_audio=True)
            make_mismatched_av_clip(bad_cut)
            make_normal_clip(silent_cut, duration=4.0, width=320, height=180, with_audio=False)

            # Passing final cut -> exit 0, JSON printed, strip_path null, no strip file written
            r_ok = run_clip_check(str(ok_cut), "--final", "--aspect", "16:9")
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
            d_ok = json.loads(r_ok.stdout)
            self.assertEqual(set(d_ok.keys()), EXPECTED_KEYS)
            self.assertIsNone(d_ok["strip_path"])
            self.assertIs(d_ok["pass"], True)
            self.assertFalse((final_dir / "ok_cut_1fps.png").exists())

            # Mismatched final cut -> exit 1, av_duration_delta_s > 0.1, pass False, no strip
            r_bad = run_clip_check(str(bad_cut), "--final", "--aspect", "16:9", "--json")
            self.assertEqual(r_bad.returncode, 1, r_bad.stderr)
            d_bad = json.loads(r_bad.stdout)
            self.assertEqual(set(d_bad.keys()), EXPECTED_KEYS)
            self.assertIsNone(d_bad["strip_path"])
            self.assertGreater(d_bad["av_duration_delta_s"], 0.1)
            self.assertIs(d_bad["pass"], False)
            self.assertFalse((final_dir / "bad_cut_1fps.png").exists())

            # Silent final cut -> audio parity skipped when has_audio is False
            r_silent = run_clip_check(str(silent_cut), "--final", "--aspect", "16:9")
            self.assertEqual(r_silent.returncode, 0, r_silent.stderr)
            d_silent = json.loads(r_silent.stdout)
            self.assertIs(d_silent["has_audio"], False)
            self.assertIsNone(d_silent["av_duration_delta_s"])
            self.assertIs(d_silent["pass"], True)

    def test_strip_only_mode_single_file_and_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clips = Path(tmp) / "clips"
            clips.mkdir()
            c1 = clips / "ka01.mp4"
            c2 = clips / "ka02.mp4"
            make_normal_clip(c1, duration=4.0, width=320, height=180)
            make_normal_clip(c2, duration=2.0, width=320, height=180)

            r_one = run_clip_check("--strip", str(c1))
            self.assertEqual(r_one.returncode, 0, r_one.stderr)
            self.assertTrue((clips / "ka01_1fps.png").is_file())
            self.assertFalse((clips / "ka02_1fps.png").exists())
            self.assertFalse((clips / "clip_check.json").exists())

            (clips / "ka01_1fps.png").unlink()
            r_dir = run_clip_check("--strip", str(clips))
            self.assertEqual(r_dir.returncode, 0, r_dir.stderr)
            self.assertTrue((clips / "ka01_1fps.png").is_file())
            self.assertTrue((clips / "ka02_1fps.png").is_file())
            self.assertFalse((clips / "clip_check.json").exists())

    def test_aspect_default_from_schema2_production_json_or_null(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Schema 2 project with aspect 16:9 -> 9:16 clip fails both dir and --final without --aspect
            film2 = Path(tmp) / "film_v2"
            (film2 / "clips").mkdir(parents=True)
            (film2 / "final").mkdir(parents=True)
            (film2 / "production.json").write_text(
                json.dumps({"schema_version": 2, "aspect": "16:9"}),
                encoding="utf-8",
            )
            make_normal_clip(film2 / "clips" / "ka01.mp4", duration=2.0, width=180, height=320)
            make_normal_clip(film2 / "final" / "cut.mp4", duration=2.0, width=180, height=320)

            r_dir = run_clip_check(str(film2 / "clips"), "--json")
            self.assertEqual(r_dir.returncode, 1, r_dir.stderr)
            self.assertIs(json.loads(r_dir.stdout)["clips"]["ka01"]["aspect_ok"], False)

            r_fin = run_clip_check(str(film2 / "final" / "cut.mp4"), "--final")
            self.assertEqual(r_fin.returncode, 1, r_fin.stderr)
            self.assertIs(json.loads(r_fin.stdout)["aspect_ok"], False)

            # Schema 1 project (ignored) -> aspect_ok is None and does not fail the 9:16 clip
            film1 = Path(tmp) / "film_v1"
            (film1 / "clips").mkdir(parents=True)
            (film1 / "production.json").write_text(
                json.dumps({"schema_version": 1, "aspect": "16:9"}),
                encoding="utf-8",
            )
            make_normal_clip(film1 / "clips" / "ka01.mp4", duration=2.0, width=180, height=320)
            r_v1 = run_clip_check(str(film1 / "clips"), "--json")
            self.assertEqual(r_v1.returncode, 0, r_v1.stderr)
            d_v1 = json.loads(r_v1.stdout)["clips"]["ka01"]
            self.assertIsNone(d_v1["aspect_ok"])
            self.assertIs(d_v1["pass"], True)

            # No production.json -> aspect_ok is None and passes
            standalone = Path(tmp) / "standalone"
            standalone.mkdir()
            make_normal_clip(standalone / "ka01.mp4", duration=2.0, width=180, height=320)
            r_none = run_clip_check(str(standalone), "--json")
            self.assertEqual(r_none.returncode, 0, r_none.stderr)
            d_none = json.loads(r_none.stdout)["clips"]["ka01"]
            self.assertIsNone(d_none["aspect_ok"])
            self.assertIs(d_none["pass"], True)

    def test_usage_and_missing_tool_exit_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_dir = Path(tmp) / "does_not_exist"
            r_missing = run_clip_check(str(missing_dir))
            self.assertEqual(r_missing.returncode, 2)

            clip = Path(tmp) / "ka01.mp4"
            make_normal_clip(clip, duration=2.0, width=320, height=180)
            r_conflict = run_clip_check(str(clip), "--final", "--strip")
            self.assertEqual(r_conflict.returncode, 2)

            # Missing ffmpeg/ffprobe in PATH -> exit 2 with a one-line error
            env_empty_path = dict(os.environ)
            env_empty_path["PATH"] = str(Path(tmp) / "empty_bin")
            (Path(tmp) / "empty_bin").mkdir()
            r_notool = run_clip_check(str(clip), "--final", env=env_empty_path)
            self.assertEqual(r_notool.returncode, 2)
            lines = [ln for ln in r_notool.stderr.strip().splitlines() if ln.strip()]
            self.assertEqual(len(lines), 1, f"expected one-line error, got: {r_notool.stderr!r}")

    def test_empty_clips_directory_exits_two_without_writing_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_dir = Path(tmp) / "empty_clips"
            empty_dir.mkdir()
            r_empty = run_clip_check(str(empty_dir))
            self.assertEqual(r_empty.returncode, 2, f"expected exit 2, got {r_empty.returncode}: {r_empty.stderr}")
            self.assertEqual(r_empty.stdout.strip(), "")
            empty_lines = [ln for ln in r_empty.stderr.strip().splitlines() if ln.strip()]
            self.assertEqual(len(empty_lines), 1, f"expected one-line error, got: {r_empty.stderr!r}")
            self.assertFalse((empty_dir / "clip_check.json").exists())

            non_mp4_dir = Path(tmp) / "non_mp4_clips"
            non_mp4_dir.mkdir()
            (non_mp4_dir / "notes.txt").write_text("no clips here\n", encoding="utf-8")
            (non_mp4_dir / "subdir.mp4").mkdir()
            r_non_mp4 = run_clip_check(str(non_mp4_dir), "--json")
            self.assertEqual(r_non_mp4.returncode, 2, f"expected exit 2, got {r_non_mp4.returncode}: {r_non_mp4.stderr}")
            self.assertEqual(r_non_mp4.stdout.strip(), "")
            non_mp4_lines = [ln for ln in r_non_mp4.stderr.strip().splitlines() if ln.strip()]
            self.assertEqual(len(non_mp4_lines), 1, f"expected one-line error, got: {r_non_mp4.stderr!r}")
            self.assertFalse((non_mp4_dir / "clip_check.json").exists())

            r_strip = run_clip_check("--strip", str(empty_dir))
            self.assertEqual(r_strip.returncode, 2, f"expected exit 2, got {r_strip.returncode}: {r_strip.stderr}")
            self.assertEqual(r_strip.stdout.strip(), "")
            strip_lines = [ln for ln in r_strip.stderr.strip().splitlines() if ln.strip()]
            self.assertEqual(len(strip_lines), 1, f"expected one-line error, got: {r_strip.stderr!r}")
            self.assertFalse((empty_dir / "clip_check.json").exists())

    def test_stream_duration_packet_fallback(self) -> None:
        if str(SCRIPTS) not in sys.path:
            sys.path.insert(0, str(SCRIPTS))
        import clip_check  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp) / "mm.mp4"
            make_mismatched_av_clip(clip)
            # Pass stream dicts with duration stripped so clip_check must fall back to packet timestamps
            v_dur = clip_check.resolve_stream_duration(clip, {"index": 0, "codec_type": "video"})
            a_dur = clip_check.resolve_stream_duration(clip, {"index": 1, "codec_type": "audio"})
            self.assertIsNotNone(v_dur)
            self.assertIsNotNone(a_dur)
            self.assertAlmostEqual(v_dur, 4.0, delta=0.15)
            self.assertAlmostEqual(a_dur, 3.5, delta=0.15)

    def test_ffmpeg_timeout_scales_with_duration(self) -> None:
        if str(SCRIPTS) not in sys.path:
            sys.path.insert(0, str(SCRIPTS))
        import clip_check  # noqa: E402

        self.assertEqual(clip_check.ffmpeg_timeout_s(0.0), 120.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(4.0), 120.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(15.0), 120.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(16.0), 124.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(60.0), 300.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(180.5), 782.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(-5.0), 120.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(float("nan")), 120.0)
        self.assertEqual(clip_check.ffmpeg_timeout_s(float("inf")), 120.0)

        # Verify both detect_black_and_freeze and write_contact_strip pass scaled timeout to _run_tool
        seen_timeouts: list[int | float] = []

        def fake_run_tool_detect(cmd: list[str], *, timeout: int | float) -> subprocess.CompletedProcess[str]:
            seen_timeouts.append(timeout)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with mock.patch.object(clip_check, "_run_tool", side_effect=fake_run_tool_detect):
            clip_check.detect_black_and_freeze(Path("long.mp4"), 60.0)
        self.assertEqual(seen_timeouts, [300.0])

        with tempfile.TemporaryDirectory() as tmp:
            fake_clip = Path(tmp) / "long.mp4"
            fake_clip.write_bytes(b"")
            strip_timeouts: list[int | float] = []

            def fake_run_tool_strip(cmd: list[str], *, timeout: int | float) -> subprocess.CompletedProcess[str]:
                strip_timeouts.append(timeout)
                # First call writes nothing so the fallback branch is also exercised
                if len(strip_timeouts) == 2:
                    Path(cmd[-1]).write_bytes(b"\x89PNG\r\n\x1a\n")
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            with mock.patch.object(clip_check, "_run_tool", side_effect=fake_run_tool_strip):
                out = clip_check.write_contact_strip(fake_clip, 60.0)
            self.assertEqual(out, Path(tmp) / "long_1fps.png")
            self.assertEqual(strip_timeouts, [300.0, 300.0])

    def test_video_rotation_swaps_dimensions_before_aspect_check(self) -> None:
        if str(SCRIPTS) not in sys.path:
            sys.path.insert(0, str(SCRIPTS))
        import clip_check  # noqa: E402

        # side_data_list rotation of 90, -90, 270, -270 swaps width and height
        for rot in (90, -90, 270, -270, "90", "-90"):
            stream = {
                "codec_type": "video",
                "width": 1920,
                "height": 1080,
                "side_data_list": [{"side_data_type": "Display Matrix", "rotation": rot}],
            }
            self.assertEqual(
                clip_check.resolve_video_dimensions(stream),
                (1080, 1920),
                f"expected swap for side_data_list rotation={rot!r}",
            )

        # tags.rotate of 90, -90, 270 swaps width and height
        for rot in ("90", "270", "-90", 90, 270):
            stream = {
                "codec_type": "video",
                "width": 1920,
                "height": 1080,
                "tags": {"rotate": rot},
            }
            self.assertEqual(
                clip_check.resolve_video_dimensions(stream),
                (1080, 1920),
                f"expected swap for tags.rotate={rot!r}",
            )

        # Non-quarter-turn rotations (0, 180, -180, invalid, absent) keep original dimensions
        for stream in (
            {"codec_type": "video", "width": 1920, "height": 1080},
            {"codec_type": "video", "width": 1920, "height": 1080, "side_data_list": [{"rotation": 0}]},
            {"codec_type": "video", "width": 1920, "height": 1080, "side_data_list": [{"rotation": 180}]},
            {"codec_type": "video", "width": 1920, "height": 1080, "side_data_list": [{"rotation": -180}]},
            {"codec_type": "video", "width": 1920, "height": 1080, "tags": {"rotate": "180"}},
            {"codec_type": "video", "width": 1920, "height": 1080, "tags": {"rotate": "0"}},
            {"codec_type": "video", "width": 1920, "height": 1080, "tags": {"rotate": "invalid"}},
            # side_data_list rotation 0 takes precedence over stale tags.rotate
            {
                "codec_type": "video",
                "width": 1920,
                "height": 1080,
                "side_data_list": [{"side_data_type": "Display Matrix", "rotation": 0}],
                "tags": {"rotate": "90"},
            },
        ):
            self.assertEqual(clip_check.resolve_video_dimensions(stream), (1920, 1080), f"unexpected swap for {stream}")

        self.assertEqual(clip_check.resolve_video_dimensions(None), (0, 0))

        # Verify check_clip applies swapped dimensions before computing aspect_ok
        synthetic_probe = {
            "format": {"duration": "4.0"},
            "streams": [
                {
                    "index": 0,
                    "codec_type": "video",
                    "width": 1920,
                    "height": 1080,
                    "duration": "4.0",
                    "side_data_list": [{"side_data_type": "Display Matrix", "rotation": -90}],
                }
            ],
        }
        with mock.patch.object(clip_check, "probe_media", return_value=synthetic_probe), mock.patch.object(
            clip_check, "detect_black_and_freeze", return_value=([], [])
        ):
            rep_portrait = clip_check.check_clip(Path("rot.mp4"), aspect="9:16", is_final=False, write_strip=False)
            rep_landscape = clip_check.check_clip(Path("rot.mp4"), aspect="16:9", is_final=False, write_strip=False)

        self.assertEqual(rep_portrait["width"], 1080)
        self.assertEqual(rep_portrait["height"], 1920)
        self.assertIs(rep_portrait["aspect_ok"], True)
        self.assertIs(rep_portrait["pass"], True)

        self.assertEqual(rep_landscape["width"], 1080)
        self.assertEqual(rep_landscape["height"], 1920)
        self.assertIs(rep_landscape["aspect_ok"], False)
        self.assertIs(rep_landscape["pass"], False)

    def test_audio_only_clip_and_middle_freeze(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clips = Path(tmp) / "clips"
            clips.mkdir()
            # Audio-only mp4 -> has_video False, strip_path None, pass False
            run_ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "aac", str(clips / "au01.mp4"))
            # Middle freeze: 1 s moving + 2 s cloned + 1 s moving -> freeze_end marker present
            run_ffmpeg(
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=24:duration=1",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=24:duration=1",
                "-filter_complex",
                "[0:v]tpad=stop_mode=clone:stop_duration=2[a];[a][1:v]concat=n=2:v=1:a=0[v]",
                "-map",
                "[v]",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(clips / "fm01.mp4"),
            )

            res = run_clip_check(str(clips), "--aspect", "16:9", "--json")
            self.assertEqual(res.returncode, 1, res.stderr)
            rows = json.loads(res.stdout)["clips"]

            au = rows["au01"]
            self.assertEqual(set(au.keys()), EXPECTED_KEYS)
            self.assertIs(au["has_video"], False)
            self.assertIs(au["has_audio"], True)
            self.assertEqual(au["width"], 0)
            self.assertEqual(au["height"], 0)
            self.assertIsNone(au["aspect_ok"])
            self.assertIsNone(au["av_duration_delta_s"])
            self.assertEqual(au["black_segments"], [])
            self.assertEqual(au["freeze_segments"], [])
            self.assertIsNone(au["strip_path"])
            self.assertIs(au["pass"], False)
            self.assertFalse((clips / "au01_1fps.png").exists())

            fm = rows["fm01"]
            self.assertIs(fm["pass"], False)
            self.assertGreaterEqual(len(fm["freeze_segments"]), 1)
            self.assertAlmostEqual(fm["freeze_segments"][0]["start_s"], 1.0, delta=0.2)
            self.assertAlmostEqual(fm["freeze_segments"][0]["end_s"], 3.0, delta=0.2)


if __name__ == "__main__":
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        print("SKIP: ffmpeg not found")
        sys.exit(0)
    unittest.main()
