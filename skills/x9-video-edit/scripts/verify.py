#!/usr/bin/env python3
"""Verify rendered outputs and preview color correction before showing the video to the user.

Subcommands:
  check <video.mp4> [--manifest PATH] [--skip-asr] [--engine auto|gigaam|whisper] [--lang ru]
      - Renders a visual contact sheet around every segment join and internal speech cut (before/after frames).
      - Measures EBU R128 loudness (LUFS & true peak) globally and separately per speech vs broll zone.
      - Re-transcribes a short 4 s window across each internal speech cut so clipped words are caught.
  color-preview <folder> [--plan PATH] [--out PATH]
      - Builds a side-by-side Before | After JPEG preview for every color-corrected clip in plan.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402
import render as rmod  # noqa: E402


def build_joins_sheet(video_path: Path, timestamps: list[float], out_jpg: Path) -> bool:
    """Create a horizontal pairs sheet: for each join timestamp, grab frame -0.15s (left) and +0.15s (right)."""
    if not timestamps:
        return False
    ff = c.require_cmd("ffmpeg")
    dur = c.probe_media(video_path)["duration"]
    capped = timestamps[:12]  # cap to keep contact sheet legible and context lean
    with tempfile.TemporaryDirectory(prefix="x9-vedit-joins-") as tmp_s:
        tmp = Path(tmp_s)
        frames: list[Path] = []
        for idx, t in enumerate(capped):
            for suffix, offset in (("a", -0.15), ("b", 0.15)):
                ts = min(max(0.05, t + offset), max(0.05, dur - 0.05))
                fp = tmp / f"j_{idx:02d}_{suffix}.jpg"
                c.run_cmd([
                    ff, "-hide_banner", "-v", "error", "-y",
                    "-ss", f"{ts:.3f}", "-i", str(video_path),
                    "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", str(fp),
                ], check=False, timeout=30)
                if fp.exists():
                    frames.append(fp)
        if not frames:
            return False
        cols = 2
        rows = (len(frames) + 1) // 2
        inputs: list[str] = []
        for fp in frames:
            inputs += ["-i", str(fp)]
        stack = "".join(f"[{i}:v]" for i in range(len(frames)))
        fc = f"{stack}concat=n={len(frames)}:v=1:a=0,tile={cols}x{rows}:padding=6:margin=6:color=black[out]"
        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        r = c.run_cmd([
            ff, "-hide_banner", "-v", "error", "-y",
            *inputs, "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", "-q:v", "4", str(out_jpg),
        ], check=False, timeout=60)
        return r.returncode == 0 and out_jpg.exists()


def verify_render(
    video_path: Path,
    *,
    manifest_path: Path | None = None,
    skip_asr: bool = False,
    engine: str = "auto",
    lang: str = "ru",
) -> dict[str, Any]:
    video_path = video_path.expanduser().resolve()
    if not video_path.is_file():
        raise FileNotFoundError(f"Video not found: {video_path}")
    mpath = manifest_path.expanduser().resolve() if manifest_path else video_path.with_suffix(".manifest.json")
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.is_file() else {}
    timeline = manifest.get("timeline") or []

    info = c.probe_media(video_path)
    overall_audio = c.measure_loudness(video_path) if info["has_audio"] else {}

    warnings: list[str] = []
    if overall_audio.get("true_peak_dbtp") is not None and overall_audio["true_peak_dbtp"] > -0.8:
        warnings.append(f"True peak is hot ({overall_audio['true_peak_dbtp']} dBTP > -0.8 dBTP)")

    # Per-zone loudness checks (speech vs event/broll).
    zones: list[dict[str, Any]] = []
    speech_lufs: list[float] = []
    broll_lufs: list[float] = []
    for seg in timeline:
        st, en = float(seg["start"]), float(seg["end"])
        dur = en - st
        if dur < 0.8:
            continue
        # Trim 0.25s off edges so ramp transitions don't skew zone measurements.
        m_st = st + min(0.25, dur * 0.15)
        m_dur = max(0.4, dur - min(0.5, dur * 0.3))
        lm = c.measure_loudness(video_path, start_s=m_st, duration_s=m_dur)
        zones.append({
            "index": seg["index"],
            "kind": seg["kind"],
            "range": [round(st, 2), round(en, 2)],
            "integrated_lufs": lm["integrated_lufs"],
            "true_peak_dbtp": lm["true_peak_dbtp"],
        })
        if lm["integrated_lufs"] is not None:
            if seg["kind"] == "speech":
                speech_lufs.append(lm["integrated_lufs"])
            elif seg["kind"] == "broll":
                broll_lufs.append(lm["integrated_lufs"])

    if speech_lufs and broll_lufs:
        avg_sp = sum(speech_lufs) / len(speech_lufs)
        avg_br = sum(broll_lufs) / len(broll_lufs)
        if avg_br < avg_sp - 8.0:
            warnings.append(f"B-roll music ({avg_br:.1f} LUFS) is much quieter than speech ({avg_sp:.1f} LUFS)")
        elif avg_br > avg_sp + 4.0:
            warnings.append(f"B-roll music ({avg_br:.1f} LUFS) is noticeably louder than speech ({avg_sp:.1f} LUFS)")

    # Collect segment joins + internal speech cut timestamps.
    join_times: list[float] = []
    speech_cut_times: list[float] = []
    for seg in timeline:
        if seg["index"] > 0:
            join_times.append(float(seg["start"]))
        for ct in seg.get("output_cuts") or []:
            join_times.append(float(ct))
            speech_cut_times.append(float(ct))
    join_times = sorted({round(t, 2) for t in join_times})

    joins_jpg = video_path.with_name(f"{video_path.stem}_joins.jpg")
    has_sheet = build_joins_sheet(video_path, join_times, joins_jpg)

    # Re-transcribe +/- 2.0 s around each internal speech cut so clipped words surface.
    cut_checks: list[dict[str, Any]] = []
    if not skip_asr and speech_cut_times:
        ff = c.require_cmd("ffmpeg")
        with tempfile.TemporaryDirectory(prefix="x9-vedit-cutchk-") as tmp_s:
            tmp = Path(tmp_s)
            for idx, ct in enumerate(speech_cut_times[:15]):
                w_st = max(0.0, ct - 2.0)
                w_dur = min(4.0, info["duration"] - w_st)
                wav = tmp / f"cut_{idx:02d}.wav"
                c.run_cmd([
                    ff, "-hide_banner", "-v", "error", "-y",
                    "-ss", f"{w_st:.3f}", "-t", f"{w_dur:.3f}", "-i", str(video_path),
                    "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav),
                ], check=False, timeout=60)
                if wav.exists():
                    try:
                        res = c.transcribe_wav_words(wav, engine=engine, lang=lang, timeout=90)
                        text = " ".join(w["text"] for w in res.get("words") or [])
                        cut_checks.append({"cut_at": round(ct, 2), "window": [round(w_st, 2), round(w_st + w_dur, 2)], "heard": text})
                    except Exception as exc:
                        cut_checks.append({"cut_at": round(ct, 2), "error": str(exc)})

    return {
        "status": "ok" if not warnings else "warn",
        "video": str(video_path),
        "resolution": f"{info['width']}x{info['height']}",
        "fps": info["fps"],
        "duration": info["duration"],
        "overall_audio": overall_audio,
        "zones": zones,
        "joins_sheet": str(joins_jpg) if has_sheet else None,
        "join_timestamps": join_times,
        "speech_cut_recheck": cut_checks,
        "warnings": warnings,
    }


def color_preview(folder: Path, *, plan_path: Path | None = None, out_path: Path | None = None) -> dict[str, Any]:
    """Generate a side-by-side Before | After JPEG sheet for every clip with color correction in plan.json."""
    folder = folder.expanduser().resolve()
    edit_dir = folder / "_edit"
    pfile = plan_path.expanduser().resolve() if plan_path else (edit_dir / "plan.json")
    plan = json.loads(pfile.read_text(encoding="utf-8"))
    errors = rmod.validate_plan(plan, folder)
    if errors:
        raise ValueError("Invalid plan.json:\n- " + "\n- ".join(errors))

    ff = c.require_cmd("ffmpeg")
    out_jpg = out_path.expanduser().resolve() if out_path else (edit_dir / "color_preview.jpg")
    pairs: list[Path] = []
    details: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="x9-vedit-col-") as tmp_s:
        tmp = Path(tmp_s)
        seen: set[str] = set()
        for idx, seg in enumerate(plan["segments"]):
            col_cfg = rmod._effective_color(plan, seg)
            if not col_cfg or col_cfg == "none":
                continue
            src = rmod.resolve_media_path(folder, str(seg["source"]))
            key = f"{src.name}:{json.dumps(col_cfg, sort_keys=True)}"
            if key in seen:
                continue
            seen.add(key)

            info = c.probe_media(src)
            if seg["kind"] == "speech" and seg.get("keep"):
                st, en = float(seg["keep"][0][0]), float(seg["keep"][0][1])
            else:
                st = float(seg.get("start") or 0.0)
                en = float(seg["end"]) if seg.get("end") is not None else info["duration"]
            mid = min(max(st, (st + en) / 2.0), max(0.0, info["duration"] - 0.1))

            cfilters, cmeta = c.resolve_color_spec(
                col_cfg, video_path=src, start_s=st, duration_s=max(0.5, en - st), is_hdr=info["is_hdr"],
            )
            if not cfilters:
                continue
            hdr = c.hdr_to_sdr_filters() if info["is_hdr"] else []
            base_chain = ",".join(hdr + ["scale=640:-2:force_original_aspect_ratio=decrease", "format=yuv420p"])
            after_chain = ",".join(hdr + cfilters + ["scale=640:-2:force_original_aspect_ratio=decrease", "format=yuv420p"])
            pair_jpg = tmp / f"pair_{idx:02d}.jpg"
            fc = f"[0:v]split=2[b0][a0];[b0]{base_chain}[b1];[a0]{after_chain}[a1];[b1][a1]hstack=inputs=2[out]"
            r = c.run_cmd([
                ff, "-hide_banner", "-v", "error", "-y",
                "-ss", f"{mid:.3f}", "-i", str(src),
                "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", "-q:v", "4", str(pair_jpg),
            ], check=False, timeout=60)
            if r.returncode == 0 and pair_jpg.exists():
                pairs.append(pair_jpg)
                details.append({"source": src.name, "sample_at": round(mid, 2), "applied": cmeta})

        if not pairs:
            return {"status": "none", "preview": None, "clips": [], "note": "No color correction configured in plan.json"}

        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        if len(pairs) == 1:
            out_jpg.write_bytes(pairs[0].read_bytes())
        else:
            inputs: list[str] = []
            for p in pairs:
                inputs += ["-i", str(p)]
            # Normalize widths before vstack so mixed aspect ratios stack cleanly.
            chains = [f"[{i}:v]scale=1280:-2[s{i}]" for i in range(len(pairs))]
            stack = "".join(f"[s{i}]" for i in range(len(pairs)))
            fc = ";".join(chains) + f";{stack}vstack=inputs={len(pairs)}[out]"
            c.run_cmd([
                ff, "-hide_banner", "-v", "error", "-y",
                *inputs, "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", "-q:v", "4", str(out_jpg),
            ], timeout=60)

    return {"status": "ok", "preview": str(out_jpg), "clips": details}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Verify a rendered MP4 (joins sheet, loudness by zone, ASR cut recheck)")
    p_chk.add_argument("video", type=Path)
    p_chk.add_argument("--manifest", type=Path, default=None)
    p_chk.add_argument("--skip-asr", action="store_true")
    p_chk.add_argument("--engine", choices=("auto", "gigaam", "whisper"), default="auto")
    p_chk.add_argument("--lang", default="ru")

    p_col = sub.add_parser("color-preview", help="Side-by-side Before|After preview of color correction in plan.json")
    p_col.add_argument("folder", type=Path)
    p_col.add_argument("--plan", type=Path, default=None)
    p_col.add_argument("--out", type=Path, default=None)

    args = ap.parse_args()
    if args.cmd == "check":
        rep = verify_render(
            args.video, manifest_path=args.manifest, skip_asr=args.skip_asr, engine=args.engine, lang=args.lang,
        )
    else:
        rep = color_preview(args.folder, plan_path=args.plan, out_path=args.out)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
