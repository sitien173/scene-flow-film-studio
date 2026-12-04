#!/usr/bin/env python3
"""Generate review/index.html pairing assembled cut, shots, prompts, metrics, and 1fps strips."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path


def load_optional_json(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def render_review_html(film_dir: Path) -> Path:
    prod = load_optional_json(film_dir / "production.json")
    shots_doc = load_optional_json(film_dir / "shots.json")
    motion = load_optional_json(film_dir / "clips" / "motion.json")
    face = load_optional_json(film_dir / "clips" / "motion_face.json")
    verdicts = load_optional_json(film_dir / "qa" / "verdicts.json")

    title = html.escape(str(prod.get("title", film_dir.name)))
    slug = str(prod.get("slug", film_dir.name))
    aspect = html.escape(str(prod.get("aspect", "16:9")))
    lane = html.escape(str(prod.get("lane", "unknown")))
    spent = prod.get("credits_spent", 0)
    ceiling = prod.get("credit_ceiling")
    budget_str = f"{spent} / {ceiling}" if ceiling is not None else f"{spent} (gated)"

    final_mp4 = film_dir / "final" / f"{slug}.mp4"
    final_block = ""
    if final_mp4.is_file():
        final_block = (
            '<section class="final-cut">'
            "<h2>Assembled Final Cut</h2>"
            f'<video controls preload="metadata" src="../final/{html.escape(slug)}.mp4"></video>'
            "</section>"
        )

    cards: list[str] = []
    for shot in shots_doc.get("shots") or []:
        sid = str(shot.get("id", ""))
        sid_esc = html.escape(sid)
        prompt_path = film_dir / "build" / "prompts" / f"{sid}.txt"
        prompt_txt = html.escape(prompt_path.read_text(encoding="utf-8").strip()) if prompt_path.is_file() else ""

        lines_txt = " ".join(
            f'{d.get("speaker", "")} ({d.get("delivery", "")}): "{d.get("words", "")}"'
            for d in (shot.get("dialogue") or [])
        ) or "No spoken dialogue"

        clip_file = film_dir / "clips" / f"{sid}.mp4"
        strip_file = film_dir / "clips" / f"{sid}_1fps.png"
        m_row = motion.get(sid, {})
        f_row = face.get(sid, {})
        v_row = verdicts.get(sid, {})

        status_badge = html.escape(str(v_row.get("status", "PENDING")))
        transcript = html.escape(str(v_row.get("transcript", "")))
        defects = v_row.get("defects") or []
        defect_items = "".join(
            f"<li>s={html.escape(str(d.get('second', '?')))}: "
            f"{html.escape(str(d.get('kind', '')))} - {html.escape(str(d.get('detail', '')))}</li>"
            for d in defects
        )

        video_tag = (
            f'<video controls preload="metadata" src="../clips/{sid_esc}.mp4"></video>'
            if clip_file.is_file()
            else '<div class="missing">Clip not rendered yet</div>'
        )
        strip_tag = (
            f'<img src="../clips/{sid_esc}_1fps.png" alt="1fps strip for {sid_esc}">'
            if strip_file.is_file()
            else '<div class="missing">1 fps temporal strip not generated yet</div>'
        )

        metrics_line = (
            f"frame_median={html.escape(str(m_row.get('median', 'n/a')))} | "
            f"onset={html.escape(str(f_row.get('speech_onset_s', 'n/a')))}s | "
            f"face_p10={html.escape(str(f_row.get('face_motion_p10', 'n/a')))} | "
            f"sync_lag={html.escape(str(f_row.get('sync_lag_s', 'n/a')))}s "
            f"(r={html.escape(str(f_row.get('sync_r', 'n/a')))}) | "
            f"av_delta={html.escape(str(f_row.get('av_duration_delta_s', 'n/a')))}s"
        )

        cards.append(
            f'<article class="shot-card" id="shot-{sid_esc}">'
            f"<header><h3>{sid_esc}</h3>"
            f"<span>Setup: {html.escape(str(shot.get('setup', '')))} | "
            f"Mode: {html.escape(str(shot.get('mode', '')))} | "
            f"Duration: {html.escape(str(shot.get('duration', '')))}s | "
            f"QA: <strong>{status_badge}</strong></span></header>"
            f'<div class="media-row">{video_tag}</div>'
            f'<div class="strip-row"><h4>1 fps Temporal Strip (cell k = second k)</h4>{strip_tag}</div>'
            f'<p class="metrics"><strong>Metrics:</strong> <code>{metrics_line}</code></p>'
            f"<p><strong>Scripted Dialogue:</strong> {html.escape(lines_txt)}</p>"
            + (f"<p><strong>ASR Transcript:</strong> {transcript}</p>" if transcript else "")
            + (f"<ul class=\"defects\">{defect_items}</ul>" if defect_items else "")
            + f"<details><summary>Compiled 8-Slot Prompt</summary><pre>{prompt_txt}</pre></details>"
            "</article>"
        )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{title} - Studio Review Board</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 2rem auto; max-width: 1120px; padding: 0 1rem; background: #0f1115; color: #e6e8ee; }}
    header.top {{ border-bottom: 1px solid #282d37; padding-bottom: 1rem; margin-bottom: 2rem; }}
    .meta {{ color: #9aa3b2; font-size: 0.95rem; }}
    .shot-card {{ border: 1px solid #282d37; border-radius: 8px; padding: 1.25rem; margin-bottom: 1.5rem; background: #161920; }}
    .shot-card header {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid #232832; margin-bottom: 1rem; }}
    video {{ max-width: 100%; max-height: 420px; border-radius: 4px; background: #000; }}
    img {{ max-width: 100%; border-radius: 4px; border: 1px solid #2c3240; }}
    pre {{ white-space: pre-wrap; background: #0d0f14; padding: 0.75rem; border-radius: 4px; font-size: 0.85rem; }}
    code {{ color: #8ab4f8; }}
    .missing {{ padding: 0.75rem; background: #20242e; color: #9aa3b2; border-radius: 4px; }}
    .defects {{ color: #ff8a80; }}
  </style>
</head>
<body>
  <header class="top">
    <h1>{title}</h1>
    <p class="meta">Aspect: {aspect} | Host Lane: {lane} | Credits: {html.escape(budget_str)}</p>
  </header>
  {final_block}
  <section class="shots">
    <h2>Shot Continuity and QA Board</h2>
    {"".join(cards)}
  </section>
</body>
</html>
"""
    out_path = film_dir / "review" / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Build HTML review board for a film-studio project.")
    p.add_argument("film_dir", type=Path)
    p.add_argument("--json", action="store_true", dest="as_json")
    args = p.parse_args(argv)

    out_path = render_review_html(args.film_dir.resolve())
    if args.as_json:
        print(json.dumps({"review_html": str(out_path)}, indent=2))
    else:
        print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
