#!/usr/bin/env python3
"""Render a horizontal 16:9 video from `<folder>/_edit/plan.json` using FFmpeg.

Usage:
  python3 render.py <folder> [--plan PATH] [--out PATH] [--draft] [--audio-only]

Features:
  - Normalizes mixed Telegram/phone clips to uniform 16:9 (1920x1080 or 1280x720 --draft), 30fps, SDR bt709.
  - Fits vertical 9:16 clips cleanly with blur-pillarbox (default) or center crop (`"fit": "crop"`).
  - Applies optional white balance (`"white_balance": "auto"` / Kelvin / tint) and color correction per clip or globally.
  - Refines speech cut boundaries against the 20 ms loudness envelope and applies 25 ms audio fades on every cut.
  - Supports covering speech jump-cuts with B-roll video (`cover_broll`) while keeping the voice seamless.
  - Mixes background music with smooth two-level ducking: loud on `broll` events, smoothly ducked (-18..-20 dB) under `speech`.
  - Never modifies original footage; outputs versioned MP4s (`_edit/v1.mp4`, `_edit/v2.mp4`, ...).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


VALID_KINDS = {"intro", "broll", "speech", "outro"}
VALID_FITS = {"blur", "crop", "bars"}
VALID_MUSIC_MODES = {"none", "full", "duck"}


def _validate_color_cfg(cfg: Any, ctx: str, errors: list[str]) -> None:
    if cfg is None or cfg == "none":
        return
    if isinstance(cfg, str):
        if cfg not in c.COLOR_PRESETS:
            errors.append(f"{ctx}: unknown color preset {cfg!r}")
        return
    if not isinstance(cfg, dict):
        errors.append(f"{ctx}: color must be a preset string or object")
        return
    preset = cfg.get("preset")
    if preset is not None and preset not in c.COLOR_PRESETS:
        errors.append(f"{ctx}.preset: unknown color preset {preset!r}")
    wb = cfg.get("white_balance")
    if wb is not None and wb != "auto":
        if not (isinstance(wb, (list, tuple)) and len(wb) == 3 and all(isinstance(v, (int, float)) for v in wb)):
            errors.append(f"{ctx}.white_balance must be 'auto' or [r, g, b]")


def speech_ranges(seg: dict[str, Any], duration: float) -> list[tuple[float, float]]:
    keep = seg.get("keep")
    if keep is None:
        keep = [[seg.get("start", 0), seg.get("end", duration)]]
    elif "start" in seg or "end" in seg:
        raise ValueError("choose keep or start/end, not both")
    if not isinstance(keep, list) or not keep:
        raise ValueError("keep must be a non-empty list of [start, end] ranges")
    ranges = []
    for j, pair in enumerate(keep):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"keep[{j}] must be [start, end]")
        a, b = map(float, pair)
        if not 0 <= a < b or not math.isfinite(b) or b > duration + 0.05 or a >= duration:
            raise ValueError(f"keep[{j}] is outside the source or has invalid bounds")
        if ranges and a < ranges[-1][1]:
            raise ValueError(f"keep[{j}] is out of order or overlaps its neighbor")
        ranges.append((a, min(duration, b)))
    return ranges


def validate_plan(plan: dict[str, Any], folder: Path) -> list[str]:
    """Validate plan.json structure and check that every referenced media file exists."""
    errors: list[str] = []
    if not isinstance(plan, dict):
        return ["plan must be a JSON object"]
    if type(plan.get("fps", 30)) is not int or plan.get("fps", 30) <= 0:
        return ["fps must be a positive integer"]
    _validate_color_cfg(plan.get("color"), "plan.color", errors)
    segments = plan.get("segments")
    if not isinstance(segments, list) or not segments:
        errors.append("plan.segments must be a non-empty list")
        return errors

    if not isinstance(plan.get("preserve_audio", False), bool):
        errors.append("preserve_audio must be a boolean")
    if plan.get("preserve_audio") and (len(segments) != 1 or plan.get("music")):
        errors.append("preserve_audio requires one full clip without music")

    durations = {}

    def duration(raw: str) -> float:
        if raw not in durations:
            info = c.probe_media(resolve_media_path(folder, raw))
            durations[raw] = info.get("video_duration") or info["duration"]
        return durations[raw]

    for i, seg in enumerate(segments):
        if not isinstance(seg, dict):
            errors.append(f"segments[{i}] must be an object")
            continue
        kind = seg.get("kind")
        if kind not in VALID_KINDS:
            errors.append(f"segments[{i}].kind must be one of {sorted(VALID_KINDS)}, got {kind!r}")
        src = seg.get("source")
        if not isinstance(src, str) or not src:
            errors.append(f"segments[{i}].source is required")
        else:
            p = resolve_media_path(folder, src)
            if not p.is_file():
                errors.append(f"segments[{i}].source does not exist: {src}")
        fit = seg.get("fit")
        if fit is not None and fit not in VALID_FITS:
            errors.append(f"segments[{i}].fit must be one of {sorted(VALID_FITS)}")
        mmode = seg.get("music")
        if mmode is not None and mmode not in VALID_MUSIC_MODES:
            errors.append(f"segments[{i}].music must be one of {sorted(VALID_MUSIC_MODES)}")
        _validate_color_cfg(seg.get("color"), f"segments[{i}].color", errors)
        if plan.get("preserve_audio") and any(k in seg for k in ("keep", "start", "end", "mute", "ambient_db")):
            errors.append(f"segments[{i}]: preserve_audio requires an untrimmed clip without audio overrides")
        if kind == "speech":
            ranges = []
            try:
                if isinstance(src, str) and resolve_media_path(folder, src).is_file():
                    ranges = speech_ranges(seg, duration(src))
            except (TypeError, ValueError, RuntimeError, OSError) as exc:
                errors.append(f"segments[{i}]: {exc}")
            fps = int(plan.get("fps", 30))
            segment_duration = sum(_frame_aligned_counts(b - a, fps)[1] for a, b in ranges)
            for k, cov in enumerate(seg.get("cover_broll") or []):
                if not isinstance(cov, dict):
                    errors.append(f"segments[{i}].cover_broll[{k}] must be an object")
                    continue
                csrc = cov.get("source")
                if not isinstance(csrc, str) or not resolve_media_path(folder, csrc).is_file():
                    errors.append(f"segments[{i}].cover_broll[{k}].source not found: {csrc!r}")
                ctx = f"segments[{i}].cover_broll[{k}]"
                try:
                    length = float(cov.get("duration", 0))
                    if not 0 < length < math.inf:
                        errors.append(f"{ctx}.duration must be positive")
                    at, cut = cov.get("at"), cov.get("at_cut")
                    if (at is None) == (cut is None):
                        errors.append(f"{ctx} requires 'at' or 'at_cut' exclusively")
                    elif cut is not None and (type(cut) is not int or not 1 <= cut < len(ranges)):
                        errors.append(f"{ctx}.at_cut must name an internal cut (1..{len(ranges)-1})")
                    elif at is not None and not 0 <= float(at) <= segment_duration - 1 / fps + 1e-6:
                        errors.append(f"{ctx}.at is outside the assembled speech segment")
                    if isinstance(csrc, str) and resolve_media_path(folder, csrc).is_file():
                        if not 0 <= float(cov.get("source_start", 0)) < duration(csrc):
                            errors.append(f"{ctx}.source_start is outside the cover clip")
                except (TypeError, ValueError, RuntimeError, OSError) as exc:
                    errors.append(f"{ctx}: {exc}")
                _validate_color_cfg(cov.get("color"), f"segments[{i}].cover_broll[{k}].color", errors)
        else:
            if "keep" in seg or "cover_broll" in seg:
                errors.append(f"segments[{i}]: keep and cover_broll require speech")
            st = seg.get("start")
            en = seg.get("end")
            if st is not None and en is not None and float(en) <= float(st):
                errors.append(f"segments[{i}]: end must be > start")

    music = plan.get("music")
    if isinstance(music, dict) and music.get("source"):
        mp = resolve_media_path(folder, str(music["source"]))
        if not mp.is_file():
            errors.append(f"music.source does not exist: {music['source']}")
        elif float(music.get("start", 0.0)) < 0:
            errors.append("music.start must be >= 0")
    return errors


def resolve_media_path(folder: Path, raw: str) -> Path:
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (folder / p)


def _frame_aligned_counts(dur_s: float, fps: int, sample_rate: int = 48000) -> tuple[int, float, int]:
    """Return (n_frames, exact_dur_s, n_samples) locked to an integer video frame boundary."""
    n_frames = max(1, int(round(max(dur_s, 1.0 / fps) * fps)))
    exact_dur = n_frames / float(fps)
    n_samples = int(round(exact_dur * sample_rate))
    return n_frames, exact_dur, n_samples


def check_destinations(plan: dict[str, Any], folder: Path, paths: list[Path]) -> None:
    media = [item for seg in plan["segments"] for item in [seg, *(seg.get("cover_broll") or [])]]
    if isinstance(plan.get("music"), dict):
        media.append(plan["music"])
    sources = {resolve_media_path(folder, item["source"]).resolve() for item in media if item.get("source")}
    if sources.intersection(paths) or len(set(paths)) != len(paths):
        raise ValueError("Output, manifest and cache must be distinct from all sources")


def video_hash(path: Path) -> str:
    """Hash compressed video packets only, so a remix can reuse earlier join checks."""
    return c.run_cmd([c.require_cmd("ffmpeg"), "-v", "error", "-i", str(path), "-map", "0:v:0",
                      "-c:v", "copy", "-f", "hash", "-hash", "sha256", "-"], timeout=180).stdout.strip()


def compute_picture_fingerprint(
    plan: dict[str, Any],
    folder: Path,
    *,
    width: int,
    height: int,
    fps: int,
    draft: bool,
) -> str:
    """Compute a deterministic hash of every plan & source attribute that affects picture/foreground audio."""
    seg_sigs: list[dict[str, Any]] = []
    for seg in plan["segments"]:
        clean_seg = {k: v for k, v in seg.items() if k != "music"}
        src_path = resolve_media_path(folder, str(seg["source"]))
        cov_sigs = []
        for cov in seg.get("cover_broll") or []:
            cpath = resolve_media_path(folder, str(cov["source"]))
            cov_sigs.append({"cfg": cov, "file": c.source_key(cpath)})
        seg_sigs.append({
            "cfg": clean_seg,
            "file": c.source_key(src_path),
            "cover_broll_files": cov_sigs,
        })
    payload = {
        "schema": 3,
        "preserve_audio": plan.get("preserve_audio", False),
        "filters": sorted(c.ffmpeg_filters()),
        "draft": draft,
        "width": width,
        "height": height,
        "fps": fps,
        "vertical_fit": plan.get("vertical_fit", "blur"),
        "color": plan.get("color"),
        "voice_clean": plan.get("voice_clean", True),
        "segments": seg_sigs,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def next_version_path(edit_dir: Path, draft: bool) -> Path:
    prefix = "draft_v" if draft else "v"
    n = 1
    while any(os.path.lexists(edit_dir / f"{prefix}{n}{ext}") for ext in (".mp4", ".manifest.json")):
        n += 1
    return edit_dir / f"{prefix}{n}.mp4"


def build_fit_filter(
    in_label: str,
    out_label: str,
    info: dict[str, Any],
    width: int,
    height: int,
    fit: str,
    pre_filters: list[str],
    post_filters: list[str],
) -> list[str]:
    """Build FFmpeg filtergraph lines scaling any aspect ratio into target WxH."""
    pre = ",".join(pre_filters)
    post = ",".join(post_filters)
    pre_chain = f"{pre}," if pre else ""
    post_chain = f",{post}" if post else ""

    src_w = info.get("width") or width
    src_h = info.get("height") or height
    src_ar = src_w / max(src_h, 1)
    dst_ar = width / max(height, 1)
    same_aspect = abs(src_ar - dst_ar) < 0.08

    if same_aspect or fit == "crop":
        chain = (
            f"{in_label}{pre_chain}"
            f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={width}:{height},setsar=1{post_chain}{out_label}"
        )
        return [chain]

    if fit == "bars":
        chain = (
            f"{in_label}{pre_chain}"
            f"scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1{post_chain}{out_label}"
        )
        return [chain]

    # Default 'blur': blurred zoomed background + full foreground centered (great for 9:16 in 16:9).
    blur_sigma = max(18, width // 60)
    bg_l = f"{out_label.strip('[]')}_bg"
    fg_l = f"{out_label.strip('[]')}_fg"
    pre_l = f"{out_label.strip('[]')}_pre"
    lines = [
        f"{in_label}{pre_chain}split=2[{pre_l}1][{pre_l}2]",
        f"[{pre_l}1]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},gblur=sigma={blur_sigma},eq=brightness=-0.12:saturation=0.85,setsar=1[{bg_l}]",
        f"[{pre_l}2]scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,setsar=1[{fg_l}]",
        f"[{bg_l}][{fg_l}]overlay=(W-w)/2:(H-h)/2,setsar=1{post_chain}{out_label}",
    ]
    return lines


def _effective_color(plan: dict[str, Any], seg: dict[str, Any]) -> dict[str, Any] | str | None:
    """Resolve color config: per-segment overrides global; intro/outro skip global color unless explicitly set."""
    if "color" in seg:
        return seg["color"]
    if seg.get("kind") in ("intro", "outro"):
        return None
    return plan.get("color")


def _extract_full_audio_wav(src_path: Path, wav_out: Path) -> None:
    ff = c.require_cmd("ffmpeg")
    c.run_cmd([
        ff, "-hide_banner", "-v", "error", "-y", "-i", str(src_path),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav_out),
    ], timeout=180)


def _render_simple_segment(
    src_path: Path,
    info: dict[str, Any],
    seg: dict[str, Any],
    plan: dict[str, Any],
    out_mkv: Path,
    *,
    width: int,
    height: int,
    fps: int,
    draft: bool,
) -> dict[str, Any]:
    """Render an intro, outro, or broll segment into a frame- and sample-exact MKV (H.264 + 48kHz stereo PCM)."""
    ff = c.require_cmd("ffmpeg")
    max_dur = info.get("video_duration") or info["duration"]
    start_s = max(0.0, float(seg.get("start") or 0.0))
    end_s = float(seg["end"]) if seg.get("end") is not None else max_dur
    dur = max(1.0 / fps, min(end_s, max_dur) - start_s)
    n_frames, exact_dur, n_samples = _frame_aligned_counts(dur, fps)
    fit = seg.get("fit") or plan.get("vertical_fit", "blur")
    kind = seg["kind"]

    pre_v: list[str] = [f"fps={fps}", "setpts=PTS-STARTPTS"]
    if info["is_hdr"]:
        pre_v.extend(c.hdr_to_sdr_filters())
    color_filters, color_meta = c.resolve_color_spec(
        _effective_color(plan, seg), video_path=src_path, start_s=start_s, duration_s=exact_dur, is_hdr=info["is_hdr"],
    )
    post_v = color_filters + [
        f"tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame={n_frames},setpts=PTS-STARTPTS,format=yuv420p"
    ]

    fc_lines = build_fit_filter("[0:v]", "[vout]", info, width, height, fit, pre_v, post_v)
    inputs = ["-ss", f"{start_s:.3f}", "-t", f"{exact_dur + 0.5:.3f}", "-i", str(src_path)]

    # Audio handling:
    # - broll: mute by default unless seg["ambient_db"] is explicitly set.
    # - intro/outro: keep original audio (if present) normalized gently, else silence.
    ambient_db = seg.get("ambient_db")
    keep_audio = False
    if plan.get("preserve_audio"):
        keep_audio = info["has_audio"]
    elif kind in ("intro", "outro") and info["has_audio"] and seg.get("mute") is not True:
        lm = c.measure_loudness(src_path, start_s=start_s, duration_s=exact_dur)
        keep_audio = lm.get("status") != "silence"
    elif kind == "broll" and info["has_audio"] and ambient_db is not None:
        keep_audio = True

    fade_d = min(0.025, exact_dur / 4.0)
    if keep_audio and not plan.get("preserve_audio"):
        achain = ["[0:a]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS"]
        if kind == "broll" and ambient_db is not None:
            achain.append(f"volume={float(ambient_db):.1f}dB")
        elif kind in ("intro", "outro"):
            achain.append("loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo")
        achain.append(f"apad=whole_len={n_samples},atrim=end_sample={n_samples},asetnsamples=n=1600:p=0,asetpts=N/SR/TB")
        achain.append(f"afade=t=in:st=0:d={fade_d:.3f}")
        achain.append(f"afade=t=out:st={max(0.0, exact_dur - fade_d):.3f}:d={fade_d:.3f}")
        fc_lines.append(",".join(achain) + "[aout]")
    else:
        fc_lines.append(
            f"anullsrc=r=48000:cl=stereo,atrim=end_sample={n_samples},asetnsamples=n=1600:p=0,asetpts=N/SR/TB[aout]"
        )

    crf = "23" if draft else "18"
    preset = "veryfast" if draft else "medium"
    cmd = [
        ff, "-hide_banner", "-v", "error", "-y",
        *inputs,
        "-filter_complex", ";".join(fc_lines),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-crf", crf, "-preset", preset,
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-r", str(fps), "-g", str(fps), "-video_track_timescale", "90000",
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
        str(out_mkv),
    ]
    c.run_cmd(cmd, timeout=max(120.0, exact_dur * 8.0))
    actual = c.probe_media(out_mkv)
    return {
        "kind": kind,
        "source": src_path.name,
        "duration": round(exact_dur, 6),
        "frames": n_frames,
        "video_duration": actual["video_duration"],
        "audio_duration": actual["audio_duration"],
        "has_foreground_audio": keep_audio,
        "kept_ranges": [[start_s, start_s + exact_dur]],
        "music_mode": seg.get("music") or ("none" if (kind in ("intro", "outro") and keep_audio) else "full"),
        "color": color_meta,
        "cuts": [],
        "cover_broll": [],
    }


def _render_speech_segment(
    src_path: Path,
    info: dict[str, Any],
    seg: dict[str, Any],
    plan: dict[str, Any],
    folder: Path,
    out_mkv: Path,
    tmp_dir: Path,
    *,
    width: int,
    height: int,
    fps: int,
    draft: bool,
) -> dict[str, Any]:
    """Render a speech segment: snap keep ranges to quiet edges, 25ms audio fades, optional B-roll cut cover."""
    ff = c.require_cmd("ffmpeg")
    max_src_dur = info.get("video_duration") or info["duration"]
    raw_keep = speech_ranges(seg, max_src_dur)
    snap_cuts = seg.get("snap_cuts", True)
    pad_s = float(seg.get("cut_pad_s", 0.06))
    fit = seg.get("fit") or plan.get("vertical_fit", "blur")
    voice_clean = seg.get("voice_clean", plan.get("voice_clean", True))

    snapped_ranges = raw_keep.copy()
    needs_snap = any(a > 0.05 or b < max_src_dur - 0.05 for a, b in raw_keep)
    if snap_cuts and info["has_audio"] and needs_snap:
        wav_16k = tmp_dir / f"{out_mkv.stem}_src.wav"
        _extract_full_audio_wav(src_path, wav_16k)
        frame_s, env = c.wav_rms_envelope(wav_16k, frame_ms=20)
        for idx, (a, b) in enumerate(raw_keep):
            prev = raw_keep[idx - 1][1] if idx else None
            nxt = raw_keep[idx + 1][0] if idx + 1 < len(raw_keep) else None
            sa = c.snap_cut_boundary(env, frame_s, a, side="start", pad_s=pad_s, neighbor=prev) if a > 0.05 else a
            sb = c.snap_cut_boundary(env, frame_s, b, side="end", pad_s=pad_s, neighbor=nxt) if b < max_src_dur - 0.05 else b
            if sb > sa + 0.05:
                snapped_ranges[idx] = (sa, min(sb, max_src_dur))

    # Compute sample window for auto WB across the first kept range.
    first_a, first_b = snapped_ranges[0]
    color_filters, color_meta = c.resolve_color_spec(
        _effective_color(plan, seg), video_path=src_path, start_s=first_a, duration_s=first_b - first_a,
        is_hdr=info["is_hdr"],
    )

    pre_v: list[str] = []
    if info["is_hdr"]:
        pre_v.extend(c.hdr_to_sdr_filters())
    post_v = color_filters + ["format=yuv420p"]

    n = len(snapped_ranges)
    fc: list[str] = []
    inputs: list[str] = []

    # Fast-seek each kept chunk as its own input and lock video frames + audio samples to identical boundaries.
    internal_joins: list[float] = []
    total_frames = 0
    for i, (a, b) in enumerate(snapped_ranges):
        c_frames, c_dur, c_samples = _frame_aligned_counts(b - a, fps)
        if i > 0:
            internal_joins.append(round(total_frames / float(fps), 3))
        total_frames += c_frames
        inputs += ["-ss", f"{a:.3f}", "-t", f"{c_dur + 0.5:.3f}", "-i", str(src_path)]
        fc.append(
            f"[{i}:v]fps={fps},setsar=1,setpts=PTS-STARTPTS,"
            f"tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame={c_frames},setpts=PTS-STARTPTS[cv{i}]"
        )
        fade_d = min(0.025, c_dur / 4.0)
        if info["has_audio"]:
            fc.append(
                f"[{i}:a]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                f"apad=whole_len={c_samples},atrim=end_sample={c_samples},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fade_d:.3f},"
                f"afade=t=out:st={max(0.0, c_dur - fade_d):.3f}:d={fade_d:.3f}[ca{i}]"
            )
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=end_sample={c_samples},asetpts=PTS-STARTPTS[ca{i}]")

    acc_t = total_frames / float(fps)
    total_samples = int(round(acc_t * 48000))

    if n > 1:
        fc.append("".join(f"[cv{i}][ca{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vraw][acat]")
    else:
        fc.append("[cv0]null[vraw]")
        fc.append("[ca0]anull[acat]")

    # Apply HDR->SDR, aspect fit, and color correction once across only the kept frames.
    fc.extend(build_fit_filter("[vraw]", "[vcat]", info, width, height, fit, pre_v, post_v))

    # Optional B-roll cover over jump-cuts (keeps speech audio uninterrupted).
    last_v = "vcat"
    cover_list = seg.get("cover_broll") or []
    applied_covers: list[dict[str, Any]] = []
    for k, cov in enumerate(cover_list, 1):
        cpath = resolve_media_path(folder, str(cov["source"]))
        cinfo = c.probe_media(cpath)
        cov_dur_req = float(cov["duration"])
        if cov.get("at_cut") is not None:
            cut_idx = int(cov["at_cut"]) - 1
            cov_at = max(0.0, internal_joins[cut_idx] - cov_dur_req * 0.4)
        else:
            cov_at = float(cov["at"])
        cov_src_start = float(cov.get("source_start", 0.0))
        cov_max_dur = cinfo.get("video_duration") or cinfo["duration"]
        cov_dur = min(cov_dur_req, acc_t - cov_at, cov_max_dur - cov_src_start)
        if cov_dur <= 0 or cov_at > acc_t - 1.0 / fps + 1e-6:
            raise ValueError(f"cover_broll[{k-1}] starts beyond the last rendered frame")
        cov_fit = cov.get("fit") or plan.get("vertical_fit", "blur")

        in_idx = inputs.count("-i")
        inputs += ["-ss", f"{cov_src_start:.3f}", "-t", f"{cov_dur + 0.5:.3f}", "-i", str(cpath)]
        c_pre = [f"fps={fps}", "setpts=PTS-STARTPTS"] + (c.hdr_to_sdr_filters() if cinfo["is_hdr"] else [])
        c_col, cov_color = c.resolve_color_spec(
            cov.get("color", plan.get("color")), video_path=cpath, start_s=cov_src_start, duration_s=cov_dur,
            is_hdr=cinfo["is_hdr"],
        )
        fc.extend(
            build_fit_filter(
                f"[{in_idx}:v]", f"[cov{k}]", cinfo, width, height, cov_fit,
                c_pre, c_col + ["format=yuv420p", f"setpts=PTS-STARTPTS+{cov_at:.3f}/TB"],
            )
        )
        fc.append(
            f"[{last_v}][cov{k}]overlay=0:0:eof_action=pass:enable='between(t,{cov_at:.3f},{cov_at + cov_dur:.3f})'[ov{k}]"
        )
        applied_covers.append({
            "source": cpath.name,
            "color": cov_color,
            "start": round(cov_at, 3),
            "end": round(cov_at + cov_dur, 3),
            "at_cut": cov.get("at_cut"),
        })
        last_v = f"ov{k}"

    fc.append(f"[{last_v}]trim=end_frame={total_frames},setpts=PTS-STARTPTS[vout]")

    # Voice leveling: gentle rumble cut + EBU R128 loudness normalization, then resample back to 48 kHz
    # (loudnorm upsamples internally to 192 kHz!) and split into uniform packets with exact sample count.
    if info["has_audio"] and not plan.get("preserve_audio"):
        v_audio = ["[acat]"]
        if voice_clean:
            v_audio.append("highpass=f=80,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo,")
        else:
            v_audio.append("loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo,")
        v_audio.append(
            f"apad=whole_len={total_samples},atrim=end_sample={total_samples},asetnsamples=n=1600:p=0,asetpts=N/SR/TB"
        )
        fc.append("".join(v_audio) + "[aout]")
    else:
        fc.append(
            f"[acat]apad=whole_len={total_samples},atrim=end_sample={total_samples},"
            f"asetnsamples=n=1600:p=0,asetpts=N/SR/TB[aout]"
        )

    fc_file = tmp_dir / f"{out_mkv.stem}_fc.txt"
    fc_file.write_text(";\n".join(fc), encoding="utf-8")

    crf = "23" if draft else "18"
    preset = "veryfast" if draft else "medium"
    cmd = [
        ff, "-hide_banner", "-v", "error", "-y",
        *inputs,
        c.filter_complex_script_flag(), str(fc_file),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-crf", crf, "-preset", preset,
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-r", str(fps), "-g", str(fps), "-video_track_timescale", "90000",
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
        str(out_mkv),
    ]
    c.run_cmd(cmd, timeout=max(180.0, acc_t * 10.0))
    actual = c.probe_media(out_mkv)
    return {
        "kind": "speech",
        "source": src_path.name,
        "duration": round(acc_t, 6),
        "frames": total_frames,
        "video_duration": actual["video_duration"],
        "audio_duration": actual["audio_duration"],
        "has_foreground_audio": info["has_audio"],
        "music_mode": seg.get("music") or "duck",
        "color": color_meta,
        "kept_ranges": snapped_ranges,
        "cuts": internal_joins,
        "cover_broll": applied_covers,
    }


def build_music_volume_expr(
    timeline: list[dict[str, Any]],
    *,
    event_db: float = 0.0,
    speech_db: float = -18.0,
    ramp_s: float = 0.6,
    lead_s: float = 0.35,
) -> str:
    """Build a piecewise-linear FFmpeg volume expression (in linear amplitude) for two-level music.

    - `music_mode == 'none'`: 0.0 (silent, e.g., intro/outro with its own audio).
    - `music_mode == 'duck'`: smooth ramp down to `speech_db` during speech.
    - `music_mode == 'full'`: loud `event_db` during events/B-roll.
    """
    amp_full = 10.0 ** (event_db / 20.0)
    amp_duck = 10.0 ** (speech_db / 20.0)

    def target_amp(mode: str) -> float:
        if mode == "none":
            return 0.0
        if mode == "duck":
            return amp_duck
        return amp_full

    if not timeline:
        return f"{amp_full:.5f}"

    # Build (t0, t1, target_level) spans merging adjacent equal levels.
    spans: list[list[Any]] = []
    for item in timeline:
        a = target_amp(item["music_mode"])
        t0, t1 = float(item["start"]), float(item["end"])
        if spans and abs(spans[-1][2] - a) < 1e-6:
            spans[-1][1] = t1
        else:
            spans.append([t0, t1, a])

    if len(spans) == 1:
        return f"{spans[0][2]:.5f}"

    # Convert spans into smooth piecewise-linear segments (start_t, end_t, start_amp, end_amp).
    pieces: list[tuple[float, float, float, float]] = []
    cur_t = spans[0][0]
    for i, (t0, t1, amp) in enumerate(spans):
        if i + 1 < len(spans):
            nxt_amp = spans[i + 1][2]
            nxt_end = spans[i + 1][1]
            # Never bleed music into 'none' spans (e.g., intro/outro with its own jingle).
            if amp == 0.0:
                r_start = t1
                r_end = min(nxt_end, t1 + ramp_s)
            elif nxt_amp == 0.0:
                r_start = max(cur_t, t1 - ramp_s)
                r_end = t1
            elif nxt_amp < amp:
                # Start ducking slightly BEFORE speech begins.
                r_start = max(cur_t, t1 - (lead_s + ramp_s * 0.5))
                r_end = min(nxt_end, r_start + ramp_s)
            else:
                # Ramp back up cleanly after speech finishes.
                r_start = max(cur_t, t1 - ramp_s * 0.2)
                r_end = min(nxt_end, r_start + ramp_s)
            if r_start > cur_t + 1e-4:
                pieces.append((cur_t, r_start, amp, amp))
            if r_end > r_start + 1e-4:
                pieces.append((r_start, r_end, amp, nxt_amp))
            cur_t = r_end
        else:
            if t1 > cur_t + 1e-4:
                pieces.append((cur_t, t1, amp, amp))

    expr = f"{pieces[-1][3]:.5f}"
    for p0, p1, a0, a1 in reversed(pieces):
        if abs(a1 - a0) < 1e-6:
            seg_expr = f"{a0:.5f}"
        else:
            slope = (a1 - a0) / max(p1 - p0, 1e-4)
            seg_expr = f"({a0:.5f}+{slope:.5f}*(t-{p0:.3f}))"
        expr = f"if(between(t,{p0:.3f},{p1:.3f}),{seg_expr},{expr})"
    return expr


def mix_audio_and_mux(
    picture_mkv: Path,
    timeline: list[dict[str, Any]],
    total_dur: float,
    plan: dict[str, Any],
    folder: Path,
    out_mp4: Path,
    tmp_dir: Path,
) -> dict[str, Any]:
    """Mix assembled voice/foreground audio with two-level ducked background music and mux into MP4."""
    ff = c.require_cmd("ffmpeg")
    music_cfg = plan.get("music")
    has_music = isinstance(music_cfg, dict) and bool(music_cfg.get("source")) and any(
        item["music_mode"] != "none" for item in timeline
    )

    total_samples = max(1, int(round(total_dur * 48000)))
    # Leave ~1.4 dB headroom before AAC encoding so post-AAC true peak stays <= -1.0 dBTP.
    limiter = "alimiter=limit=0.85:level=false"

    if plan.get("preserve_audio"):
        src = resolve_media_path(folder, plan["segments"][0]["source"])
        cmd = [ff, "-hide_banner", "-v", "error", "-y", "-i", str(picture_mkv), "-i", str(src),
               "-map", "0:v:0", "-map", "1:a?", "-c:v", "copy", "-movflags", "+faststart"]
        mode = "copy" if timeline[0]["has_foreground_audio"] else "no source audio"
        if c.run_cmd([*cmd, "-c:a", "copy", str(out_mp4)], check=False, timeout=180).returncode:
            c.run_cmd([*cmd, "-c:a", "aac", "-b:a", "192k", str(out_mp4)], timeout=180)
            mode = "aac re-encode"
        return {"music_applied": False, "preserve_audio": mode}

    if not has_music:
        c.run_cmd([
            ff, "-hide_banner", "-v", "error", "-y", "-i", str(picture_mkv),
            "-c:v", "copy",
            "-af", (
                f"aresample=48000:async=1:first_pts=0,apad=whole_len={total_samples},"
                f"atrim=end_sample={total_samples},asetpts=PTS-STARTPTS,{limiter}"
            ),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(out_mp4),
        ], timeout=180)
        return {"music_applied": False}

    mpath = resolve_media_path(folder, str(music_cfg["source"]))
    minfo = c.probe_media(mpath)
    music_start = max(0.0, float(music_cfg.get("start", 0.0)))
    if minfo["duration"] <= 0.1:
        raise ValueError(f"Music file has no playable audio duration: {mpath.name}")
    if music_start >= minfo["duration"] - 0.1:
        raise ValueError(f"music.start ({music_start}s) exceeds music duration ({minfo['duration']}s)")
    event_db = float(music_cfg.get("event_db", 0.0))
    speech_db = float(music_cfg.get("speech_db", -18.0))
    ramp_s = float(music_cfg.get("ramp_s", 0.6))
    fade_in = float(music_cfg.get("fade_in_s", 0.8))
    fade_out = float(music_cfg.get("fade_out_s", 1.8))
    music_lufs = float(music_cfg.get("target_lufs", -16.0))
    use_sidechain = bool(music_cfg.get("sidechain", True))

    # Prepare normalized looped music bed of exact total_samples.
    bed_wav = tmp_dir / "music_bed.wav"
    avail_dur = max(0.5, minfo["duration"] - music_start)
    loops_needed = max(0, math.ceil((total_dur + 2.0) / avail_dur) - 1)
    mcmd = [ff, "-hide_banner", "-v", "error", "-y"]
    if loops_needed > 0:
        mcmd += ["-stream_loop", str(loops_needed)]
    if music_start > 0:
        mcmd += ["-ss", f"{music_start:.3f}"]
    mcmd += [
        "-i", str(mpath), "-vn", "-t", f"{total_dur + 0.5:.3f}",
        "-af", (
            f"aresample=48000,aformat=channel_layouts=stereo,loudnorm=I={music_lufs:.1f}:TP=-1.5:LRA=11,"
            f"aresample=48000,aformat=channel_layouts=stereo,"
            f"apad=whole_len={total_samples},atrim=end_sample={total_samples},asetpts=PTS-STARTPTS"
        ),
        "-c:a", "pcm_s16le", str(bed_wav),
    ]
    c.run_cmd(mcmd, timeout=180)

    vol_expr = build_music_volume_expr(
        timeline, event_db=event_db, speech_db=speech_db, ramp_s=ramp_s,
    )
    # Find where music first becomes active and last ends for clean fades.
    active = [it for it in timeline if it["music_mode"] != "none"]
    m_first = active[0]["start"]
    m_last = active[-1]["end"]
    fi_d = min(fade_in, max(0.1, (m_last - m_first) * 0.25))
    fo_d = min(fade_out, max(0.1, (m_last - m_first) * 0.3))
    fo_st = max(m_first, m_last - fo_d)

    fc: list[str] = [
        f"[0:a]aresample=48000:async=1:first_pts=0,apad=whole_len={total_samples},"
        f"atrim=end_sample={total_samples},asetpts=PTS-STARTPTS[fg0]",
        f"[1:a]volume='{vol_expr}':eval=frame,"
        f"afade=t=in:st={m_first:.3f}:d={fi_d:.3f},"
        f"afade=t=out:st={fo_st:.3f}:d={fo_d:.3f}[mshaped]",
    ]
    has_speech = any(it["kind"] == "speech" and it["has_foreground_audio"] for it in timeline)
    sidechain = use_sidechain and has_speech and "sidechaincompress" in c.ffmpeg_filters()
    if sidechain:
        fc.append("[fg0]asplit=2[fg][fgsc]")
        fc.append("[mshaped][fgsc]sidechaincompress=threshold=0.03:ratio=2.5:attack=100:release=500:makeup=1[mfinal]")
        fc.append(f"[fg][mfinal]amix=inputs=2:normalize=0:duration=first,{limiter}[aout]")
    else:
        fc.append(f"[fg0][mshaped]amix=inputs=2:normalize=0:duration=first,{limiter}[aout]")

    mix_fc = tmp_dir / "mix_fc.txt"
    mix_fc.write_text(";\n".join(fc), encoding="utf-8")

    c.run_cmd([
        ff, "-hide_banner", "-v", "error", "-y",
        "-i", str(picture_mkv), "-i", str(bed_wav),
        c.filter_complex_script_flag(), str(mix_fc),
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(out_mp4),
    ], timeout=180)
    return {
        "music_applied": True,
        "music_source": mpath.name,
        "event_db": event_db,
        "speech_db": speech_db,
        "sidechain": sidechain,
    }


def render_project(
    folder: Path,
    *,
    plan_path: Path | None = None,
    out_path: Path | None = None,
    draft: bool = False,
    audio_only: bool = False,
) -> dict[str, Any]:
    folder = folder.expanduser().resolve()
    edit_dir = c.workspace(folder)
    plan_file = plan_path.expanduser().resolve() if plan_path else (edit_dir / "plan.json")
    if not plan_file.is_file():
        raise FileNotFoundError(f"Plan file not found: {plan_file}")

    plan = json.loads(plan_file.read_text(encoding="utf-8"))
    errors = validate_plan(plan, folder)
    if errors:
        raise ValueError("Invalid plan.json:\n- " + "\n- ".join(errors))

    width = 1280 if draft else int(plan.get("width", 1920))
    height = 720 if draft else int(plan.get("height", 1080))
    fps = int(plan.get("fps", 30))
    out_mp4 = c.check_output(out_path or next_version_path(edit_dir, draft))
    manifest_path = c.check_output(out_mp4.with_suffix(".manifest.json"))
    if out_mp4.suffix.lower() != ".mp4":
        raise ValueError("--out must be a new .mp4 path")

    cache_dir = edit_dir / "cache"
    if cache_dir.is_symlink():
        raise ValueError("Refusing symlinked cache")
    cache_dir.mkdir(parents=True, exist_ok=True)
    picture_mkv = cache_dir / ("picture_draft.mov" if draft else "picture_full.mov")
    timeline_file = cache_dir / ("timeline_draft.json" if draft else "timeline_full.json")

    for target in (picture_mkv, timeline_file):
        c.check_output(target, refresh=True)
    check_destinations(plan, folder, [out_mp4, manifest_path, picture_mkv, timeline_file])
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    picture_fp = compute_picture_fingerprint(plan, folder, width=width, height=height, fps=fps, draft=draft)

    with tempfile.TemporaryDirectory(prefix=".x9-vedit-render-", dir=out_mp4.parent) as tmp_s:
        tmp_dir = Path(tmp_s)

        can_reuse_picture = False
        cache_invalidation_reason: str | None = None
        if not (picture_mkv.is_file() and timeline_file.is_file()):
            cache_invalidation_reason = "no cached picture render found"
        else:
            try:
                meta = json.loads(timeline_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                meta = {}
            cached_tl = meta.get("timeline") or []
            cached_fp = meta.get("picture_fingerprint")
            if (cached_fp == picture_fp and len(cached_tl) == len(plan["segments"])
                    and meta.get("cache_key") == c.source_key(picture_mkv)):
                timeline = cached_tl
                for i, seg in enumerate(plan["segments"]):
                    if "music" in seg and seg["music"] is not None:
                        timeline[i]["music_mode"] = seg["music"]
                    elif seg["kind"] == "speech":
                        timeline[i]["music_mode"] = "duck"
                    elif seg["kind"] in ("intro", "outro") and timeline[i].get("has_foreground_audio"):
                        timeline[i]["music_mode"] = "none"
                    else:
                        timeline[i]["music_mode"] = "full"
                total_dur = float(meta["total_duration"])
                can_reuse_picture = True
            else:
                cache_invalidation_reason = "picture parameters or source files changed; rebuilt picture"
        if not can_reuse_picture:
            seg_files: list[Path] = []
            timeline = []
            cursor_frames = 0
            for idx, seg in enumerate(plan["segments"]):
                src_path = resolve_media_path(folder, str(seg["source"]))
                info = c.probe_media(src_path)
                seg_mkv = tmp_dir / f"seg_{idx:03d}.mov"
                if seg["kind"] == "speech":
                    smeta = _render_speech_segment(
                        src_path, info, seg, plan, folder, seg_mkv, tmp_dir,
                        width=width, height=height, fps=fps, draft=draft,
                    )
                else:
                    smeta = _render_simple_segment(
                        src_path, info, seg, plan, seg_mkv,
                        width=width, height=height, fps=fps, draft=draft,
                    )
                seg_files.append(seg_mkv)
                seg_frames = int(smeta["frames"])
                cursor_s = cursor_frames / float(fps)
                end_s = (cursor_frames + seg_frames) / float(fps)
                entry = {
                    "index": idx,
                    "source_key": c.source_key(src_path),
                    "start": round(cursor_s, 3),
                    "end": round(end_s, 3),
                    **smeta,
                }
                entry["output_cuts"] = [round(cursor_s + t, 3) for t in smeta.get("cuts", [])]
                entry["output_cover_broll"] = [
                    {
                        "source": cb["source"],
                        "start": round(cursor_s + float(cb["start"]), 3),
                        "end": round(cursor_s + float(cb["end"]), 3),
                        "at_cut": cb.get("at_cut"),
                    }
                    for cb in smeta.get("cover_broll", [])
                ]
                timeline.append(entry)
                cursor_frames += seg_frames

            if len(seg_files) == 1:
                shutil.copy2(seg_files[0], picture_mkv)
            else:
                concat_txt = tmp_dir / "concat.txt"
                lines = ["file '" + str(p).replace("'", "'\\''") + "'" for p in seg_files]
                concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
                c.run_cmd([
                    c.require_cmd("ffmpeg"), "-hide_banner", "-v", "error", "-y",
                    "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                    "-c", "copy", str(picture_mkv),
                ], timeout=180)

            total_dur = cursor_frames / float(fps)
            timeline_file.write_text(
                json.dumps(
                    {
                        "picture_fingerprint": picture_fp,
                        "cache_key": c.source_key(picture_mkv),
                        "timeline": timeline,
                        "total_duration": round(total_dur, 6),
                        "total_frames": cursor_frames,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

        staged = tmp_dir / "output.mp4"
        mix_meta = mix_audio_and_mux(picture_mkv, timeline, total_dur, plan, folder, staged, tmp_dir)
        final_info = c.probe_media(staged)
        video_digest = video_hash(staged)
        c.publish_exclusive(staged, out_mp4)

    report = {
        "status": "ok",
        "output": str(out_mp4),
        "folder": str(folder),
        "edit_dir": str(edit_dir),
        "picture_fingerprint": picture_fp,
        "video_hash": video_digest,
        "streams": final_info["streams"],
        "draft": draft,
        "audio_only": audio_only,
        "cache_reused": can_reuse_picture,
        "cache_invalidation_reason": cache_invalidation_reason,
        "resolution": f"{width}x{height}",
        "fps": fps,
        "duration": final_info["duration"],
        "video_duration": final_info["video_duration"],
        "audio_duration": final_info["audio_duration"],
        "av_duration_diff": final_info["av_duration_diff"],
        "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "mix": mix_meta,
        "timeline": timeline,
    }
    with manifest_path.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    report["manifest"] = str(manifest_path)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", help="Project folder containing source clips and _edit/plan.json")
    ap.add_argument("--plan", type=Path, default=None, help="Explicit plan.json path (default: <folder>/_edit/plan.json)")
    ap.add_argument("--out", type=Path, default=None, help="Explicit output MP4 path")
    ap.add_argument("--draft", action="store_true", help="Fast 720p preview render")
    ap.add_argument("--audio-only", action="store_true", help="Remix audio/music onto the last rendered picture without re-encoding video")
    args = ap.parse_args()

    rep = render_project(
        Path(args.folder),
        plan_path=args.plan,
        out_path=args.out,
        draft=args.draft,
        audio_only=args.audio_only,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
