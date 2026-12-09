#!/usr/bin/env python3
"""Mechanical clip QA and 1 fps contact strip generator using ffprobe and ffmpeg."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

VALID_ASPECTS = ("16:9", "9:16", "1:1", "4:3", "3:4")
ASPECT_TOLERANCE = 0.02
FINAL_AV_DELTA_MAX_S = 0.1
BLACKDETECT_FILTER = "blackdetect=d=0.5:pic_th=0.98"
FREEZEDETECT_FILTER = "freezedetect=n=0.003:d=1.0"
FFPROBE_TIMEOUT_S = 60
FFMPEG_TIMEOUT_S = 120

BLACK_LINE_RE = re.compile(r"black_start:\s*([0-9.eE+-]+)\s+black_end:\s*([0-9.eE+-]+)")
BLACK_START_RE = re.compile(r"black_start:\s*([0-9.eE+-]+)")
BLACK_END_RE = re.compile(r"black_end:\s*([0-9.eE+-]+)")
FREEZE_START_RE = re.compile(r"(?:lavfi\.freezedetect\.)?freeze_start:\s*([0-9.eE+-]+)")
FREEZE_END_RE = re.compile(r"(?:lavfi\.freezedetect\.)?freeze_end:\s*([0-9.eE+-]+)")


class UsageError(ValueError):
    """CLI usage error mapped to exit code 2."""


class ToolError(RuntimeError):
    """External ffprobe/ffmpeg invocation error mapped to exit code 2."""


def _one_line(text: str) -> str:
    return " ".join(text.strip().splitlines())


def _parse_finite_float(raw: object) -> float | None:
    if isinstance(raw, bool) or raw is None:
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val):
        return None
    return val


def _parse_nonneg_float(raw: object) -> float | None:
    val = _parse_finite_float(raw)
    if val is None or val < 0.0:
        return None
    return val


def parse_aspect_ratio(aspect: str) -> float:
    parts = aspect.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"invalid aspect ratio: {aspect!r}")
    w = int(parts[0])
    h = int(parts[1])
    if w <= 0 or h <= 0:
        raise ValueError(f"aspect ratio dimensions must be positive: {aspect!r}")
    return w / h


def resolve_default_aspect(target: Path, *, is_final: bool) -> str | None:
    resolved = target.resolve()
    film_dir = resolved.parent.parent if is_final else resolved.parent
    prod_path = film_dir / "production.json"
    if not prod_path.is_file():
        return None
    try:
        prod = json.loads(prod_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(prod, dict):
        return None
    schema_version = prod.get("schema_version")
    if type(schema_version) is not int or schema_version != 2:
        return None
    aspect = prod.get("aspect")
    if not isinstance(aspect, str):
        return None
    try:
        parse_aspect_ratio(aspect)
    except ValueError:
        return None
    return aspect.strip()


def require_tools() -> None:
    missing = [tool for tool in ("ffprobe", "ffmpeg") if shutil.which(tool) is None]
    if missing:
        raise ToolError(f"required tool not found in PATH: {', '.join(missing)}")


def ffmpeg_timeout_s(duration_s: float) -> float:
    """Compute per-clip ffmpeg timeout: max(120, 4 * duration_s + 60) seconds."""
    if isinstance(duration_s, bool) or not math.isfinite(duration_s) or duration_s < 0.0:
        return float(FFMPEG_TIMEOUT_S)
    return max(float(FFMPEG_TIMEOUT_S), 4.0 * duration_s + 60.0)


def _run_tool(cmd: list[str], *, timeout: int | float) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"{cmd[0]} timed out after {timeout}s") from exc
    except OSError as exc:
        raise ToolError(f"failed to execute {cmd[0]}: {_one_line(str(exc))}") from exc


def _target_file_mode(path: Path) -> int:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        umask = os.umask(0o077)
        os.umask(umask)
        return 0o644 & ~umask


def write_json_atomic(path: Path, payload: dict) -> None:
    mode = _target_file_mode(path)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = Path(fh.name)
            fh.write(json.dumps(payload, indent=2) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def probe_media(clip_path: Path) -> dict:
    res = _run_tool(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(clip_path),
        ],
        timeout=FFPROBE_TIMEOUT_S,
    )
    if res.returncode != 0:
        detail = _one_line(res.stderr) or f"exit {res.returncode}"
        raise ToolError(f"ffprobe failed on {clip_path.name}: {detail}")
    try:
        doc = json.loads(res.stdout)
    except ValueError as exc:
        raise ToolError(f"ffprobe returned invalid JSON for {clip_path.name}: {_one_line(str(exc))}") from exc
    if not isinstance(doc, dict):
        raise ToolError(f"ffprobe returned unexpected JSON structure for {clip_path.name}")
    return doc


def _select_streams(streams: list[dict]) -> tuple[dict | None, dict | None]:
    video: dict | None = None
    audio: dict | None = None
    for st in streams:
        if not isinstance(st, dict):
            continue
        ctype = st.get("codec_type")
        if ctype == "video" and video is None:
            disp = st.get("disposition") if isinstance(st.get("disposition"), dict) else {}
            if disp.get("attached_pic") == 1:
                continue
            video = st
        elif ctype == "audio" and audio is None:
            audio = st
    return video, audio


def _stream_rotation_degrees(stream: dict) -> float | None:
    side_data = stream.get("side_data_list")
    if isinstance(side_data, list):
        for item in side_data:
            if not isinstance(item, dict):
                continue
            rot = _parse_finite_float(item.get("rotation"))
            if rot is not None:
                return rot
    tags = stream.get("tags")
    if isinstance(tags, dict):
        for key, val in tags.items():
            if isinstance(key, str) and key.lower() == "rotate":
                rot = _parse_finite_float(val)
                if rot is not None:
                    return rot
    return None


def resolve_video_dimensions(video_stream: dict | None) -> tuple[int, int]:
    if video_stream is None:
        return 0, 0
    width = int(video_stream.get("width", 0) or 0)
    height = int(video_stream.get("height", 0) or 0)
    rot = _stream_rotation_degrees(video_stream)
    if rot is not None and abs((rot % 180.0) - 90.0) < 1e-6:
        return height, width
    return width, height


def resolve_stream_duration(clip_path: Path, stream: dict) -> float | None:
    direct = _parse_nonneg_float(stream.get("duration"))
    if direct is not None:
        return round(direct, 6)

    if isinstance(stream.get("index"), int):
        selector = str(stream["index"])
    elif stream.get("codec_type") == "video":
        selector = "v:0"
    elif stream.get("codec_type") == "audio":
        selector = "a:0"
    else:
        return None

    res = _run_tool(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            selector,
            "-show_entries",
            "packet=pts_time,dts_time,duration_time",
            "-print_format",
            "json",
            str(clip_path),
        ],
        timeout=FFPROBE_TIMEOUT_S,
    )
    if res.returncode != 0:
        detail = _one_line(res.stderr) or f"exit {res.returncode}"
        raise ToolError(f"ffprobe packet probe failed on {clip_path.name}: {detail}")
    try:
        doc = json.loads(res.stdout)
    except ValueError as exc:
        raise ToolError(f"ffprobe packet JSON invalid for {clip_path.name}: {_one_line(str(exc))}") from exc

    packets = doc.get("packets") if isinstance(doc, dict) else None
    if not isinstance(packets, list) or not packets:
        return None

    min_t: float | None = None
    max_end: float | None = None
    for pkt in packets:
        if not isinstance(pkt, dict):
            continue
        ts = _parse_finite_float(pkt.get("pts_time"))
        if ts is None:
            ts = _parse_finite_float(pkt.get("dts_time"))
        if ts is None:
            continue
        dur = _parse_nonneg_float(pkt.get("duration_time")) or 0.0
        if min_t is None or ts < min_t:
            min_t = ts
        end_t = ts + dur
        if max_end is None or end_t > max_end:
            max_end = end_t

    if min_t is None or max_end is None:
        return None
    return round(max(0.0, max_end - min_t), 6)


def parse_detect_stderr(stderr: str, duration_s: float) -> tuple[list[dict[str, float]], list[dict[str, float]]]:
    black_segments: list[dict[str, float]] = []
    freeze_segments: list[dict[str, float]] = []
    open_black_start: float | None = None
    open_freeze_start: float | None = None

    for line in stderr.splitlines():
        m_black = BLACK_LINE_RE.search(line)
        if m_black:
            start_val = _parse_nonneg_float(m_black.group(1))
            end_val = _parse_nonneg_float(m_black.group(2))
            if start_val is not None and end_val is not None:
                black_segments.append({"start_s": round(start_val, 6), "end_s": round(end_val, 6)})
            open_black_start = None
            continue

        if "blackdetect" in line:
            m_bstart = BLACK_START_RE.search(line)
            if m_bstart:
                open_black_start = _parse_nonneg_float(m_bstart.group(1))
                continue
            m_bend = BLACK_END_RE.search(line)
            if m_bend and open_black_start is not None:
                end_val = _parse_nonneg_float(m_bend.group(1))
                if end_val is not None:
                    black_segments.append({"start_s": round(open_black_start, 6), "end_s": round(end_val, 6)})
                open_black_start = None
                continue

        m_fstart = FREEZE_START_RE.search(line)
        if m_fstart:
            open_freeze_start = _parse_nonneg_float(m_fstart.group(1))
            continue

        m_fend = FREEZE_END_RE.search(line)
        if m_fend and open_freeze_start is not None:
            end_val = _parse_nonneg_float(m_fend.group(1))
            if end_val is not None:
                freeze_segments.append({"start_s": round(open_freeze_start, 6), "end_s": round(end_val, 6)})
            open_freeze_start = None

    if open_black_start is not None:
        black_segments.append(
            {"start_s": round(open_black_start, 6), "end_s": round(max(duration_s, open_black_start), 6)}
        )
    if open_freeze_start is not None:
        freeze_segments.append(
            {"start_s": round(open_freeze_start, 6), "end_s": round(max(duration_s, open_freeze_start), 6)}
        )

    return black_segments, freeze_segments


def detect_black_and_freeze(clip_path: Path, duration_s: float) -> tuple[list[dict[str, float]], list[dict[str, float]]]:
    res = _run_tool(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-loglevel",
            "info",
            "-i",
            str(clip_path),
            "-vf",
            f"{BLACKDETECT_FILTER},{FREEZEDETECT_FILTER}",
            "-an",
            "-f",
            "null",
            "-",
        ],
        timeout=ffmpeg_timeout_s(duration_s),
    )
    if res.returncode != 0:
        detail = _one_line(res.stderr) or f"exit {res.returncode}"
        raise ToolError(f"ffmpeg analysis failed on {clip_path.name}: {detail}")
    return parse_detect_stderr(res.stderr, duration_s)


def write_contact_strip(clip_path: Path, duration_s: float) -> Path:
    out_path = clip_path.parent / f"{clip_path.stem}_1fps.png"
    rows = max(1, math.ceil(duration_s / 4.0)) if duration_s > 0 else 1
    timeout = ffmpeg_timeout_s(duration_s)
    mode = _target_file_mode(out_path)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=out_path.parent,
            prefix=f".{out_path.name}.",
            suffix=".png",
            delete=False,
        ) as fh:
            tmp_path = Path(fh.name)

        res = _run_tool(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(clip_path),
                "-vf",
                f"fps=1,scale=320:-2,tile=4x{rows}",
                "-frames:v",
                "1",
                str(tmp_path),
            ],
            timeout=timeout,
        )
        if res.returncode != 0:
            detail = _one_line(res.stderr) or f"exit {res.returncode}"
            raise ToolError(f"ffmpeg strip failed on {clip_path.name}: {detail}")

        # Clips shorter than 0.5 s yield zero frames under fps=1; capture first frame into 4x1 cell 0.
        if not tmp_path.is_file() or tmp_path.stat().st_size == 0:
            res_fb = _run_tool(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(clip_path),
                    "-vf",
                    "scale=320:-2,tile=4x1",
                    "-frames:v",
                    "1",
                    str(tmp_path),
                ],
                timeout=timeout,
            )
            if res_fb.returncode != 0 or not tmp_path.is_file() or tmp_path.stat().st_size == 0:
                detail = _one_line(res_fb.stderr) or "no frame produced"
                raise ToolError(f"ffmpeg strip failed on {clip_path.name}: {detail}")

        os.chmod(tmp_path, mode)
        os.replace(tmp_path, out_path)
        return out_path
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _resolve_container_duration(probe: dict, v_dur: float | None, a_dur: float | None) -> float:
    fmt = probe.get("format") if isinstance(probe.get("format"), dict) else {}
    dur = _parse_nonneg_float(fmt.get("duration"))
    if dur is not None:
        return round(dur, 6)
    candidates = [d for d in (v_dur, a_dur) if d is not None]
    return round(max(candidates), 6) if candidates else 0.0


def check_clip(clip_path: Path, *, aspect: str | None, is_final: bool, write_strip: bool) -> dict:
    probe = probe_media(clip_path)
    streams = probe.get("streams") if isinstance(probe.get("streams"), list) else []
    video_stream, audio_stream = _select_streams(streams)

    has_video = video_stream is not None
    has_audio = audio_stream is not None
    width, height = resolve_video_dimensions(video_stream)

    v_dur = resolve_stream_duration(clip_path, video_stream) if video_stream is not None else None
    a_dur = resolve_stream_duration(clip_path, audio_stream) if audio_stream is not None else None
    duration_s = _resolve_container_duration(probe, v_dur, a_dur)

    aspect_ok: bool | None = None
    if aspect is not None and has_video and width > 0 and height > 0:
        target_ratio = parse_aspect_ratio(aspect)
        aspect_ok = abs((width / height) - target_ratio) / target_ratio <= ASPECT_TOLERANCE

    av_duration_delta_s: float | None = None
    if has_video and has_audio and v_dur is not None and a_dur is not None:
        av_duration_delta_s = round(abs(v_dur - a_dur), 6)

    if has_video:
        black_segments, freeze_segments = detect_black_and_freeze(clip_path, duration_s)
    else:
        black_segments, freeze_segments = [], []

    strip_path: str | None = None
    if write_strip and has_video:
        out_strip = write_contact_strip(clip_path, duration_s)
        strip_path = out_strip.name

    passed = (
        has_video
        and aspect_ok is not False
        and not black_segments
        and not freeze_segments
    )
    if is_final and has_audio:
        passed = passed and (av_duration_delta_s is not None and av_duration_delta_s <= FINAL_AV_DELTA_MAX_S)

    return {
        "has_video": has_video,
        "has_audio": has_audio,
        "duration_s": duration_s,
        "width": width,
        "height": height,
        "aspect_ok": aspect_ok,
        "av_duration_delta_s": av_duration_delta_s,
        "black_segments": black_segments,
        "freeze_segments": freeze_segments,
        "strip_path": strip_path,
        "pass": passed,
    }


def _strip_one(clip_path: Path) -> Path | None:
    probe = probe_media(clip_path)
    streams = probe.get("streams") if isinstance(probe.get("streams"), list) else []
    video_stream, audio_stream = _select_streams(streams)
    if video_stream is None:
        return None
    v_dur = resolve_stream_duration(clip_path, video_stream)
    a_dur = resolve_stream_duration(clip_path, audio_stream) if audio_stream is not None else None
    duration_s = _resolve_container_duration(probe, v_dur, a_dur)
    return write_contact_strip(clip_path, duration_s)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Run mechanical ffprobe/ffmpeg QA and generate 1 fps contact strips.",
    )
    p.add_argument("target", type=Path, help="Clips directory, or single .mp4 file with --final or --strip.")
    p.add_argument("--aspect", choices=VALID_ASPECTS, default=None, help="Target aspect ratio.")
    p.add_argument("--final", action="store_true", help="Check a single assembled final cut with AV parity gate.")
    p.add_argument("--strip", action="store_true", help="Generate 1 fps contact strips only.")
    p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")
    return p


def run_cli(args: argparse.Namespace) -> int:
    if args.final and args.strip:
        raise UsageError("--final and --strip cannot be used together")

    require_tools()
    target = args.target.resolve()

    if args.strip:
        if target.is_file():
            clip_paths = [target]
        elif target.is_dir():
            clip_paths = sorted(p for p in target.glob("*.mp4") if p.is_file())
            if not clip_paths:
                raise UsageError(f"no .mp4 clips found in directory: {args.target}")
        else:
            raise UsageError(f"target does not exist: {args.target}")

        written: list[str] = []
        for clip_path in clip_paths:
            out_strip = _strip_one(clip_path)
            if out_strip is not None:
                written.append(str(out_strip))
        if args.as_json:
            print(json.dumps({"strips": written}, indent=2))
        else:
            for item in written:
                print(f"wrote {item}")
        return 0

    if args.final:
        if not target.is_file():
            raise UsageError(f"--final requires an existing video file: {args.target}")
        aspect = args.aspect or resolve_default_aspect(target, is_final=True)
        report = check_clip(target, aspect=aspect, is_final=True, write_strip=False)
        print(json.dumps(report, indent=2))
        return 0 if report["pass"] else 1

    if not target.is_dir():
        raise UsageError(f"expected clips directory (or pass --final / --strip for a file): {args.target}")

    clip_paths = sorted(p for p in target.glob("*.mp4") if p.is_file())
    if not clip_paths:
        raise UsageError(f"no .mp4 clips found in directory: {args.target}")

    aspect = args.aspect or resolve_default_aspect(target, is_final=False)
    clips_map: dict[str, dict] = {}
    for clip_path in clip_paths:
        clips_map[clip_path.stem] = check_clip(clip_path, aspect=aspect, is_final=False, write_strip=True)

    payload = {"clips": clips_map}
    out_path = target / "clip_check.json"
    write_json_atomic(out_path, payload)

    if args.as_json:
        print(json.dumps(payload, indent=2))
    else:
        for stem, row in clips_map.items():
            verdict = "PASS" if row["pass"] else "FAIL"
            print(
                f"{verdict} {stem}: {row['width']}x{row['height']} {row['duration_s']:.2f}s "
                f"aspect_ok={row['aspect_ok']} av_delta={row['av_duration_delta_s']} "
                f"black={len(row['black_segments'])} freeze={len(row['freeze_segments'])}"
            )
        print(f"wrote {out_path}")

    return 0 if all(row["pass"] for row in clips_map.values()) else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run_cli(args)
    except (UsageError, ToolError) as exc:
        print(f"error: {_one_line(str(exc))}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
