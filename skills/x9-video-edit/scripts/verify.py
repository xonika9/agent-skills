#!/usr/bin/env python3
"""Verify rendered outputs and preview color correction before showing the video to the user.

Subcommands:
  check <video.mp4> [--manifest PATH] [--skip-asr] [--skip-joins] [--max-asr-checks N] [--engine auto|gigaam|whisper] [--lang ru]
      - Checks video vs audio stream duration alignment.
      - Renders visual contact sheets around every segment join, internal speech cut, and cover_broll edge.
      - Measures EBU R128 loudness (LUFS & true peak <= -1.0 dBTP) globally and per speech/broll zone.
      - Re-transcribes speech segment boundaries and internal speech cuts, comparing against source transcripts.
      - Detects localized volume dips inside speech segments relative to source audio (ignoring natural pauses).
      - Distinguishes ok / incomplete / warn / fail and separates automated checks from manual review.
  color-preview <folder> [--plan PATH] [--out PATH]
      - Builds a side-by-side Before | After JPEG preview for every color-corrected clip in plan.json.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import json
import math
import re
import statistics
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402
import render as rmod  # noqa: E402


TOKEN_RE = re.compile(r"[a-zа-яё0-9]+", re.I)


def _format_ts(sec: float) -> str:
    m, s = divmod(max(0.0, sec), 60.0)
    return f"{int(m):02d}:{s:05.2f}"


def _escape_drawtext(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _make_missing_tile(ff: str, out_jpg: Path, label: str, has_drawtext: bool) -> None:
    vf = "scale=480:270"
    if has_drawtext:
        vf += f",drawtext=text='{_escape_drawtext(label)}':x=12:y=120:fontsize=20:fontcolor=white"
    c.run_cmd([
        ff, "-hide_banner", "-v", "error", "-y",
        "-f", "lavfi", "-i", "color=c=0x550000:s=480x270:d=0.1",
        "-vf", vf, "-frames:v", "1", "-q:v", "4", str(out_jpg),
    ], check=False, timeout=20)


def _collect_join_events(timeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    raw: list[dict[str, Any]] = []
    for idx, seg in enumerate(timeline):
        if seg.get("index", idx) > 0:
            prev_kind = timeline[idx - 1].get("kind", "seg") if idx > 0 else "seg"
            raw.append({
                "timestamp": round(float(seg["start"]), 3),
                "kind": "segment_join",
                "label": f"{prev_kind}->{seg.get('kind', 'seg')}",
            })
        for ct in seg.get("output_cuts") or []:
            raw.append({
                "timestamp": round(float(ct), 3),
                "kind": "speech_cut",
                "label": f"seg{seg.get('index', idx)}_cut",
            })
        for cb in seg.get("output_cover_broll") or []:
            raw.append({
                "timestamp": round(float(cb["start"]), 3),
                "kind": "cover_broll_in",
                "label": f"seg{seg.get('index', idx)}_broll_in",
            })
            raw.append({
                "timestamp": round(float(cb["end"]), 3),
                "kind": "cover_broll_out",
                "label": f"seg{seg.get('index', idx)}_broll_out",
            })

    raw.sort(key=lambda e: e["timestamp"])
    merged: list[dict[str, Any]] = []
    for ev in raw:
        if merged and abs(ev["timestamp"] - merged[-1]["timestamp"]) <= 0.03:
            if ev["kind"] not in merged[-1]["kind"].split("+"):
                merged[-1]["kind"] += "+" + ev["kind"]
            if ev["label"] not in merged[-1]["label"].split(" | "):
                merged[-1]["label"] += " | " + ev["label"]
        else:
            merged.append(dict(ev))
    return merged


def build_joins_sheets(
    video_path: Path,
    join_events: list[dict[str, Any]],
    base_jpg: Path,
    *,
    per_sheet: int = 12,
    duration_s: float | None = None,
) -> dict[str, Any]:
    """Render before/after (-0.15s / +0.15s) visual sheets covering every join event without shifting pairs."""
    if not join_events:
        return {"sheets": [], "entries": [], "planned": 0, "rendered": 0, "missing_frames": []}

    ff = c.require_cmd("ffmpeg")
    dur = duration_s if duration_s is not None else c.probe_media(video_path)["duration"]
    has_drawtext = "drawtext" in c.ffmpeg_filters()
    chunks = [join_events[i:i + per_sheet] for i in range(0, len(join_events), per_sheet)]

    sheets: list[str] = []
    entries: list[dict[str, Any]] = []
    missing_frames: list[dict[str, Any]] = []
    rendered_pairs = 0

    base_jpg.parent.mkdir(parents=True, exist_ok=True)
    for page_idx, chunk in enumerate(chunks, 1):
        sheet_path = base_jpg if len(chunks) == 1 else base_jpg.with_name(f"{base_jpg.stem}_{page_idx:02d}{base_jpg.suffix}")
        c.check_output(sheet_path, refresh=sheet_path.parent.name == "_edit")
        with tempfile.TemporaryDirectory(prefix="x9-vedit-joins-") as tmp_s:
            tmp = Path(tmp_s)
            frames: list[Path] = []
            page_entries: list[dict[str, Any]] = []
            for row_idx, ev in enumerate(chunk, 1):
                t = float(ev["timestamp"])
                side_ok: dict[str, bool] = {}
                for side, offset in (("before", -0.15), ("after", 0.15)):
                    ts = min(max(0.02, t + offset), max(0.02, dur - 0.04))
                    fp = tmp / f"j_{row_idx:02d}_{side}.jpg"
                    vf = "scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2:black"
                    if has_drawtext:
                        tag = f"{_format_ts(t)} {side} ({ev['kind']})"
                        vf += f",drawtext=text='{_escape_drawtext(tag)}':x=8:y=8:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.65"
                    c.run_cmd([
                        ff, "-hide_banner", "-v", "error", "-y",
                        "-ss", f"{ts:.3f}", "-i", str(video_path),
                        "-frames:v", "1", "-vf", vf, "-q:v", "4", str(fp),
                    ], check=False, timeout=30)
                    ok = fp.exists() and fp.stat().st_size > 0
                    side_ok[side] = ok
                    if not ok:
                        missing_frames.append({"timestamp": round(t, 3), "kind": ev["kind"], "side": side})
                        _make_missing_tile(ff, fp, f"MISSING {_format_ts(t)} {side}", has_drawtext)
                    frames.append(fp)
                page_entries.append({
                    "sheet": str(sheet_path),
                    "row": row_idx,
                    "timestamp": round(t, 3),
                    "timecode": _format_ts(t),
                    "kind": ev["kind"],
                    "label": ev["label"],
                    "before_ok": side_ok["before"],
                    "after_ok": side_ok["after"],
                })
                if side_ok["before"] and side_ok["after"]:
                    rendered_pairs += 1

            cols = 2
            rows = len(chunk)
            inputs: list[str] = []
            for fp in frames:
                inputs += ["-i", str(fp)]
            stack = "".join(f"[{i}:v]" for i in range(len(frames)))
            fc = f"{stack}concat=n={len(frames)}:v=1:a=0,tile={cols}x{rows}:padding=6:margin=6:color=black[out]"
            r = c.run_cmd([
                ff, "-hide_banner", "-v", "error", "-y",
                *inputs, "-filter_complex", fc, "-map", "[out]",
                "-frames:v", "1", "-q:v", "4", str(sheet_path),
            ], check=False, timeout=60)
            if r.returncode == 0 and sheet_path.exists() and sheet_path.stat().st_size > 0:
                sheets.append(str(sheet_path))
                entries.extend(page_entries)
            else:
                for pe in page_entries:
                    missing_frames.append({
                        "timestamp": pe["timestamp"],
                        "kind": pe["kind"],
                        "side": "sheet_render_failed",
                    })

    return {
        "sheets": sheets,
        "entries": entries,
        "planned": len(join_events),
        "rendered": rendered_pairs,
        "missing_frames": missing_frames,
    }


def build_joins_sheet(video_path: Path, timestamps: list[float], out_jpg: Path) -> bool:
    """Backward-compatible helper building joins sheet(s) from raw timestamps."""
    events = [{"timestamp": round(float(t), 3), "kind": "join", "label": "join"} for t in timestamps]
    res = build_joins_sheets(video_path, events, out_jpg)
    return bool(res["sheets"])


def _load_transcript_index(edit_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Use the latest scan only. A skipped or failed scan must not revive old words."""
    index = {}
    inv_path = edit_dir / "inventory.json"
    try:
        inv = json.loads(inv_path.read_text(encoding="utf-8")) if inv_path.is_file() else None
        folder = edit_dir.parent
        if inv is None:
            paths = [(p, None) for p in (edit_dir / "transcripts").glob("*.json")]
        else:
            paths = [(folder / item["transcript"], item) for item in inv["files"] if item.get("transcript")]
    except (OSError, ValueError, KeyError):
        return {}
    for path, item in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            src = folder / data["source"]
            if data.get("source_key") != c.source_key(src):
                continue
            if item and (item["source_key"] != data["source_key"] or item["asr_key"] != data["asr_key"]):
                continue
            index[str(src.resolve())] = data["words"]
            index[src.name] = data["words"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return index


def _expected_words(
    words: list[dict[str, Any]],
    t0: float,
    t1: float,
    *,
    from_end: bool = False,
    limit: int = 3,
) -> list[str]:
    selected = [
        str(w["text"]).strip()
        for w in words
        if t0 <= (float(w["start"]) + float(w["end"])) / 2 <= t1 and str(w.get("text", "")).strip()
    ]
    return selected[-limit:] if from_end else selected[:limit]


def _collect_speech_targets(
    timeline: list[dict[str, Any]],
    transcripts: dict[str, list[dict[str, Any]]],
    duration: float,
) -> list[dict[str, Any]]:
    """Build ASR check windows for every speech segment start/end, speech-to-speech join, and internal cut."""
    targets: list[dict[str, Any]] = []
    n = len(timeline)
    for i, seg in enumerate(timeline):
        if seg.get("kind") != "speech" or not seg.get("has_foreground_audio"):
            continue
        st = float(seg["start"])
        en = float(seg["end"])
        src = seg.get("source_key", {}).get("path", seg.get("source"))
        words = transcripts.get(src) or []
        kept = seg.get("kept_ranges") or [[0.0, en - st]]

        prev_is_speech = (
            i > 0
            and timeline[i - 1].get("kind") == "speech"
            and timeline[i - 1].get("has_foreground_audio")
            and abs(float(timeline[i - 1]["end"]) - st) < 0.15
        )
        next_is_speech = (
            i + 1 < n
            and timeline[i + 1].get("kind") == "speech"
            and timeline[i + 1].get("has_foreground_audio")
            and abs(float(timeline[i + 1]["start"]) - en) < 0.15
        )

        # Segment start (skip if already covered as the right side of a merged speech_boundary)
        if not prev_is_speech:
            first_a, first_b = float(kept[0][0]), float(kept[0][1])
            exp_after = _expected_words(words, first_a, min(first_b, first_a + 2.2), from_end=False)
            w_st = max(0.0, st - 0.5)
            w_en = min(duration, st + 2.5)
            targets.append({
                "kind": "speech_start",
                "cut_at": round(st, 3),
                "window": [round(w_st, 3), round(w_en, 3)],
                "segment_index": seg.get("index", i),
                "expected_before": [],
                "expected_after": exp_after,
            })

        # Internal speech cuts
        for c_idx, ct in enumerate(seg.get("output_cuts") or []):
            ct_f = float(ct)
            exp_before: list[str] = []
            exp_after = []
            if c_idx < len(kept):
                ka, kb = float(kept[c_idx][0]), float(kept[c_idx][1])
                exp_before = _expected_words(words, max(ka, kb - 2.0), kb, from_end=True)
            if c_idx + 1 < len(kept):
                na, nb = float(kept[c_idx + 1][0]), float(kept[c_idx + 1][1])
                exp_after = _expected_words(words, na, min(nb, na + 2.0), from_end=False)
            w_st = max(0.0, ct_f - 2.0)
            w_en = min(duration, ct_f + 2.0)
            targets.append({
                "kind": "speech_cut",
                "cut_at": round(ct_f, 3),
                "window": [round(w_st, 3), round(w_en, 3)],
                "segment_index": seg.get("index", i),
                "expected_before": exp_before,
                "expected_after": exp_after,
            })

        # Segment end (or merged speech->speech boundary)
        last_a, last_b = float(kept[-1][0]), float(kept[-1][1])
        exp_before = _expected_words(words, max(last_a, last_b - 2.2), last_b, from_end=True)
        if next_is_speech:
            nxt = timeline[i + 1]
            nxt_words = transcripts.get(nxt.get("source_key", {}).get("path", nxt.get("source"))) or []
            nxt_kept = nxt.get("kept_ranges") or [[0.0, float(nxt["end"]) - float(nxt["start"])]]
            na, nb = float(nxt_kept[0][0]), float(nxt_kept[0][1])
            exp_after = _expected_words(nxt_words, na, min(nb, na + 2.2), from_end=False)
            w_st = max(0.0, en - 2.0)
            w_en = min(duration, en + 2.0)
            targets.append({
                "kind": "speech_boundary",
                "cut_at": round(en, 3),
                "window": [round(w_st, 3), round(w_en, 3)],
                "segment_index": seg.get("index", i),
                "next_segment_index": nxt.get("index", i + 1),
                "expected_before": exp_before,
                "expected_after": exp_after,
            })
        else:
            w_st = max(0.0, en - 2.5)
            w_en = min(duration, en + 0.5)
            targets.append({
                "kind": "speech_end",
                "cut_at": round(en, 3),
                "window": [round(w_st, 3), round(w_en, 3)],
                "segment_index": seg.get("index", i),
                "expected_before": exp_before,
                "expected_after": [],
            })

    return targets


def _boundary_missing_words(expected_before: list[str], expected_after: list[str], heard: str) -> list[str]:
    """Check whether key boundary words (last expected before / first expected after) appear in heard text."""
    heard_tokens = [m.group(0).lower() for m in TOKEN_RE.finditer(heard)]
    candidates: list[str] = []
    for w in reversed(expected_before):
        toks = [m.group(0).lower() for m in TOKEN_RE.finditer(w)]
        if toks and len(toks[-1]) >= 3:
            candidates.append(toks[-1])
            break
    for w in expected_after:
        toks = [m.group(0).lower() for m in TOKEN_RE.finditer(w)]
        if toks and len(toks[0]) >= 3:
            candidates.append(toks[0])
            break
    missing: list[str] = []
    for cand in candidates:
        matched = next((ht for ht in heard_tokens if ht == cand or (
            len(cand) >= 5 and len(ht) >= 5 and ht[:4] == cand[:4])), None)
        if matched:
            heard_tokens.remove(matched)
        else:
            missing.append(cand)
    return missing


def _window_rms_db(env_100ms: list[float], win_frames: int = 8, step_frames: int = 4) -> list[tuple[float, float, float]]:
    """Aggregate 100ms dB envelope into overlapping (t0, t1, rms_db) windows."""
    out: list[tuple[float, float, float]] = []
    if len(env_100ms) < win_frames:
        return out
    for i in range(0, len(env_100ms) - win_frames + 1, step_frames):
        chunk = env_100ms[i:i + win_frames]
        # Convert dBFS back to linear power, average, then back to dBFS.
        lin = sum(10.0 ** (db / 10.0) for db in chunk) / len(chunk)
        db = 10.0 * math.log10(lin) if lin > 1e-12 else -120.0
        out.append((i * 0.1, (i + win_frames) * 0.1, round(db, 1)))
    return out


def detect_volume_dips(
    video_path: Path,
    timeline: list[dict[str, Any]],
    source_folder: Path,
) -> dict[str, Any]:
    """Compare short-window rendered speech loudness against source kept_ranges to catch localized dips without flagging pauses."""
    ff = c.require_cmd("ffmpeg")
    dips: list[dict[str, Any]] = []
    checked = 0
    skipped: list[str] = []
    lost: list[int] = []

    with tempfile.TemporaryDirectory(prefix="x9-vedit-dips-") as tmp_s:
        tmp = Path(tmp_s)
        for seg in timeline:
            if not seg.get("has_foreground_audio"):
                continue
            st, en = float(seg["start"]), float(seg["end"])
            dur = en - st
            src_name = seg.get("source_key", {}).get("path") or str(seg.get("source") or "")
            src_path = rmod.resolve_media_path(source_folder, src_name) if src_name else None
            kept = seg.get("kept_ranges")
            if not src_path or not src_path.is_file() or not kept:
                skipped.append(f"seg{seg.get('index', '?')} ({src_name or 'unknown'}): source or kept_ranges unavailable")
                continue

            if seg.get("source_key") and c.source_key(src_path) != seg["source_key"]:
                skipped.append(f"seg{seg['index']}: source changed since render")
                continue
            ren_wav = tmp / f"ren_{seg['index']}.wav"
            r1 = c.run_cmd([
                ff, "-hide_banner", "-v", "error", "-y",
                "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", str(video_path),
                "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(ren_wav),
            ], check=False, timeout=60)
            if r1.returncode != 0 or not ren_wav.is_file():
                skipped.append(f"seg{seg['index']}: failed to extract rendered audio")
                continue

            # Build matching concatenated source WAV across kept_ranges.
            src_wav = tmp / f"src_{seg['index']}.wav"
            inputs: list[str] = []
            fc_parts: list[str] = []
            for k, pair in enumerate(kept):
                ka, kb = float(pair[0]), float(pair[1])
                if kb <= ka:
                    continue
                inputs += ["-ss", f"{ka:.3f}", "-t", f"{kb - ka:.3f}", "-i", str(src_path)]
                fc_parts.append(f"[{len(fc_parts)}:a]aresample=16000,aformat=channel_layouts=mono,asetpts=PTS-STARTPTS[sa{len(fc_parts)}]")
            if not fc_parts:
                skipped.append(f"seg{seg['index']}: empty kept_ranges")
                continue
            if len(fc_parts) > 1:
                fc_parts.append("".join(f"[sa{k}]" for k in range(len(fc_parts))) + f"concat=n={len(fc_parts)}:v=0:a=1[sout]")
            else:
                fc_parts.append("[sa0]anull[sout]")
            r2 = c.run_cmd([
                ff, "-hide_banner", "-v", "error", "-y",
                *inputs, "-filter_complex", ";".join(fc_parts),
                "-map", "[sout]", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(src_wav),
            ], check=False, timeout=90)
            if r2.returncode != 0 or not src_wav.is_file():
                skipped.append(f"seg{seg['index']}: failed to extract source audio")
                continue

            _, ren_env = c.wav_rms_envelope(ren_wav, frame_ms=100)
            _, src_env = c.wav_rms_envelope(src_wav, frame_ms=100)
            if not src_env or not ren_env:
                skipped.append(f"seg{seg['index']}: empty audio extraction")
                continue
            if max(src_env) > -55 and max(ren_env) < -85:
                lost.append(seg["index"])
                continue
            if seg["kind"] != "speech" or dur < 2.2:
                continue
            ren_wins = _window_rms_db(ren_env, win_frames=8, step_frames=4)
            src_wins = _window_rms_db(src_env, win_frames=8, step_frames=4)
            n_win = min(len(ren_wins), len(src_wins))
            if n_win < 3:
                continue

            src_active = [w[2] for w in src_wins[:n_win] if w[2] > -42.0]
            ren_active = [w[2] for w in ren_wins[:n_win] if w[2] > -42.0]
            if not src_active:
                continue
            if not ren_active:
                skipped.append(f"seg{seg['index']}: no comparable active rendered speech")
                continue
            checked += 1
            src_med = statistics.median(src_active)
            ren_med = statistics.median(ren_active)

            flagged: list[tuple[float, float, float]] = []
            for idx in range(n_win):
                w0, w1, r_db = ren_wins[idx]
                _, _, s_db = src_wins[idx]
                # Skip fade margins at very start/end of segment.
                if w0 < 0.35 or w1 > dur - 0.35:
                    continue
                # Only compare when source genuinely has active speech (ignores natural pauses).
                if s_db <= -38.0 or s_db < src_med - 10.0:
                    continue
                drop_db = (s_db - src_med) - (r_db - ren_med)
                if drop_db >= 8.5:
                    flagged.append((w0, w1, drop_db))

            # Merge adjacent/overlapping flagged windows into spans.
            spans: list[list[float]] = []
            for w0, w1, drop_db in flagged:
                if spans and w0 <= spans[-1][1] + 0.05:
                    spans[-1][1] = max(spans[-1][1], w1)
                    spans[-1][2] = max(spans[-1][2], drop_db)
                else:
                    spans.append([w0, w1, drop_db])
            for s0, s1, max_drop in spans:
                span_dur = s1 - s0
                if (span_dur >= 1.15 and max_drop >= 8.5) or (span_dur >= 0.75 and max_drop >= 11.0):
                    dips.append({
                        "segment_index": seg["index"],
                        "range": [round(st + s0, 2), round(st + s1, 2)],
                        "duration_s": round(span_dur, 2),
                        "drop_db": round(max_drop, 1),
                    })

    return {"segments_checked": checked, "skipped": skipped, "dips": dips, "lost": lost}


def _check_manifest(video: Path, info: dict, manifest: dict) -> list[str]:
    errors = []
    expected_streams = manifest.get("streams", ["video", "audio"])
    if not info["has_video"] or info["streams"] != expected_streams:
        errors.append(f"Stream mismatch: {info['streams']} vs {expected_streams}")
    if manifest.get("resolution") != f"{info['width']}x{info['height']}":
        errors.append("Resolution differs from manifest")
    fps = float(manifest.get("fps") or 0)
    if not fps or abs(info["fps"] - fps) > 0.01:
        errors.append("Frame rate differs from manifest")
    tolerance = max(0.05, 1.5 / max(fps, 1))
    for key in ("duration", "video_duration", "audio_duration"):
        expected = manifest.get(key)
        if expected is not None and (info[key] is None or abs(info[key] - expected) > tolerance):
            errors.append(f"{key} differs from manifest")
    if abs((info["video_duration"] or info["duration"]) - manifest["timeline"][-1]["end"]) > tolerance:
        errors.append("Video duration differs from timeline")
    if info["has_video"] and manifest.get("video_hash") and rmod.video_hash(video) != manifest["video_hash"]:
        errors.append("Video packets differ from manifest")
    return errors


def _join_evidence(video: Path, events: list[dict], manifest: dict, duration: float,
                   skip_joins: bool) -> tuple[dict, bool]:
    if not events:
        return {"sheets": [], "entries": [], "planned": 0, "rendered": 0, "missing_frames": []}, False
    digest = manifest.get("video_hash")
    key = hashlib.sha256(json.dumps([digest, events], sort_keys=True).encode()).hexdigest()
    cache = video.parent / f".x9-joins-{key}.json"
    if digest and (skip_joins or manifest.get("cache_reused")) and cache.is_file() and not cache.is_symlink():
        try:
            prior = json.loads(cache.read_text(encoding="utf-8"))
            if (prior["planned"] == prior["rendered"] == len(events) and prior["sheets"]
                    and prior["sheet_keys"] == [c.source_key(Path(p)) for p in prior["sheets"]]):
                return prior, True
        except (OSError, ValueError, KeyError, TypeError):
            pass
    # A skip request alone is insufficient evidence of an earlier successful check.
    base = video.with_name(f"{video.stem}_joins.jpg")
    if video.parent.name != "_edit":
        base = Path(tempfile.mkdtemp(dir=video.parent, prefix="x9-joins-")) / base.name
    result = build_joins_sheets(video, events, base, duration_s=duration)
    if digest and result["sheets"] and not result["missing_frames"] and video.parent.name == "_edit":
        result["sheet_keys"] = [c.source_key(Path(p)) for p in result["sheets"]]
        c.check_output(cache, refresh=True).write_text(json.dumps(result), encoding="utf-8")
    return result, False


def verify_render(
    video_path: Path,
    *,
    manifest_path: Path | None = None,
    skip_asr: bool = False,
    skip_joins: bool = False,
    max_asr_checks: int | None = None,
    engine: str = "auto",
    lang: str = "ru",
) -> dict[str, Any]:
    video_path = video_path.expanduser().resolve()
    if not video_path.is_file():
        raise FileNotFoundError(f"Video not found: {video_path}")
    mpath = manifest_path.expanduser().resolve() if manifest_path else video_path.with_suffix(".manifest.json")
    has_manifest = mpath.is_file()
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if has_manifest else {}
    timeline = manifest.get("timeline") or []

    info = c.probe_media(video_path)
    overall_audio = c.measure_loudness(video_path) if info["has_audio"] else {}

    errors: list[str] = []
    warnings: list[str] = []
    incomplete_reasons: list[str] = []
    checks: dict[str, Any] = {}

    # 1. Manifest presence
    if has_manifest and timeline:
        errors.extend(_check_manifest(video_path, info, manifest))
        checks["manifest"] = {"status": "fail" if errors else "ok", "path": str(mpath), "segments": len(timeline)}
        if errors:
            timeline = []  # Do not apply stale edit coordinates to a different movie.
    elif has_manifest:
        checks["manifest"] = {"status": "incomplete", "path": str(mpath), "reason": "manifest has empty timeline"}
        incomplete_reasons.append("Manifest timeline is empty; zone, join, and speech boundary checks could not run")
    else:
        checks["manifest"] = {"status": "missing", "expected_path": str(mpath)}
        incomplete_reasons.append(f"Manifest not found ({mpath.name}); zone, join, and speech boundary checks skipped")

    # 2. A/V stream duration alignment
    frame_s = 1.0 / max(float(info["fps"] or 30.0), 1.0)
    sync_warn_s = max(0.05, round(frame_s * 1.5, 3))
    if info["has_video"] and info["has_audio"]:
        av_diff = info.get("av_duration_diff")
        if av_diff is None:
            checks["av_sync"] = {"status": "incomplete", "reason": "per-stream durations unavailable from ffprobe"}
            incomplete_reasons.append("Per-stream video/audio durations could not be read from ffprobe")
        elif av_diff > 0.25:
            checks["av_sync"] = {
                "status": "fail",
                "video_duration": info["video_duration"],
                "audio_duration": info["audio_duration"],
                "diff_s": av_diff,
            }
            errors.append(
                f"Video/audio duration mismatch ({info['video_duration']}s vs {info['audio_duration']}s, diff {av_diff:.3f}s)"
            )
        elif av_diff > sync_warn_s:
            checks["av_sync"] = {
                "status": "warn",
                "video_duration": info["video_duration"],
                "audio_duration": info["audio_duration"],
                "diff_s": av_diff,
            }
            warnings.append(
                f"Video/audio duration drift ({info['video_duration']}s vs {info['audio_duration']}s, diff {av_diff:.3f}s > {sync_warn_s:.3f}s)"
            )
        else:
            checks["av_sync"] = {
                "status": "ok",
                "video_duration": info["video_duration"],
                "audio_duration": info["audio_duration"],
                "diff_s": av_diff,
            }
    else:
        checks["av_sync"] = {"status": "skipped", "reason": "file does not contain both video and audio streams"}

    # 3. Overall loudness and per-zone loudness balance
    loudness_status = "ok" if info["has_audio"] else "skipped"
    measurement_failed = info["has_audio"] and overall_audio.get("integrated_lufs") is None
    if measurement_failed:
        incomplete_reasons.append("Overall loudness measurement failed")
    tp = overall_audio.get("true_peak_dbtp")
    if tp is not None and tp > c.TRUE_PEAK_LIMIT_DBTP:
        warnings.append(f"True peak is hot ({tp} dBTP > {c.TRUE_PEAK_LIMIT_DBTP} dBTP)")
        loudness_status = "warn"

    zones: list[dict[str, Any]] = []
    speech_lufs: list[float] = []
    broll_lufs: list[float] = []
    for seg in timeline:
        st, en = float(seg["start"]), float(seg["end"])
        dur = en - st
        if dur < 0.8 or not info["has_audio"]:
            continue
        m_st = st + min(0.25, dur * 0.15)
        m_dur = max(0.4, dur - min(0.5, dur * 0.3))
        lm = c.measure_loudness(video_path, start_s=m_st, duration_s=m_dur)
        if lm.get("integrated_lufs") is None:
            measurement_failed = True
            incomplete_reasons.append(f"Loudness measurement failed for segment {seg['index']}")
            continue
        zones.append({
            "index": seg["index"],
            "kind": seg["kind"],
            "range": [round(st, 2), round(en, 2)],
            "integrated_lufs": lm["integrated_lufs"],
            "true_peak_dbtp": lm["true_peak_dbtp"],
        })
        if seg["kind"] == "speech":
            speech_lufs.append(lm["integrated_lufs"])
        elif (seg["kind"] == "broll" and manifest.get("mix", {}).get("music_applied")
              and seg.get("music_mode") != "none"):
            broll_lufs.append(lm["integrated_lufs"])

    if speech_lufs and broll_lufs:
        avg_sp = sum(speech_lufs) / len(speech_lufs)
        avg_br = sum(broll_lufs) / len(broll_lufs)
        if avg_br < avg_sp - 8.0:
            warnings.append(f"B-roll music ({avg_br:.1f} LUFS) is much quieter than speech ({avg_sp:.1f} LUFS)")
            loudness_status = "warn"
        elif avg_br > avg_sp + 4.0:
            warnings.append(f"B-roll music ({avg_br:.1f} LUFS) is noticeably louder than speech ({avg_sp:.1f} LUFS)")
            loudness_status = "warn"

    if measurement_failed:
        loudness_status = "incomplete"
    checks["loudness"] = {
        "status": loudness_status,
        "true_peak_limit_dbtp": c.TRUE_PEAK_LIMIT_DBTP,
        "zones_checked": len(zones),
    }

    # 4. Visual joins sheets covering ALL joins + cover_broll edges
    join_events = _collect_join_events(timeline)
    join_times = [ev["timestamp"] for ev in join_events]
    joins_res, reused = _join_evidence(video_path, join_events, manifest, info["duration"], skip_joins)
    if reused:
        checks["joins_sheet"] = {"status": "skipped_unchanged_picture", "planned": len(join_events),
                                 "rendered": 0, "sheets": len(joins_res["sheets"])}
    elif not join_events:
        checks["joins_sheet"] = {
            "status": "skipped",
            "planned": 0,
            "rendered": 0,
            "reason": "no timeline joins to inspect" if has_manifest else "manifest missing",
        }
    elif not joins_res["sheets"]:
        checks["joins_sheet"] = {
            "status": "fail",
            "planned": joins_res["planned"],
            "rendered": 0,
            "missing_frames": joins_res["missing_frames"],
        }
        errors.append("Failed to render visual joins sheet")
    elif joins_res["missing_frames"]:
        checks["joins_sheet"] = {
            "status": "incomplete",
            "planned": joins_res["planned"],
            "rendered": joins_res["rendered"],
            "sheets": len(joins_res["sheets"]),
            "missing_frames": joins_res["missing_frames"],
        }
        incomplete_reasons.append(
            f"Joins sheet missing {len(joins_res['missing_frames'])} frame(s) out of {joins_res['planned']} transitions"
        )
    else:
        checks["joins_sheet"] = {
            "status": "ok",
            "planned": joins_res["planned"],
            "rendered": joins_res["rendered"],
            "sheets": len(joins_res["sheets"]),
            "missing_frames": [],
        }

    # 5. ASR recheck across ALL speech boundaries (starts, ends, speech-to-speech joins, internal cuts)
    edit_dir = Path(manifest.get("edit_dir") or video_path.parent)
    transcripts = {} if skip_asr else _load_transcript_index(edit_dir)
    speech_targets = _collect_speech_targets(timeline, transcripts, info["duration"])
    cut_checks: list[dict[str, Any]] = []
    asr_completed = 0
    compared = 0
    asr_failed = 0
    asr_skipped = 0

    if not speech_targets:
        checks["speech_asr"] = {
            "status": "skipped",
            "planned": 0,
            "completed": 0,
            "failed": 0,
            "skipped": 0,
            "reason": "no speech boundaries in timeline" if has_manifest else "manifest missing",
        }
    elif skip_asr:
        asr_skipped = len(speech_targets)
        checks["speech_asr"] = {
            "status": "skipped",
            "planned": len(speech_targets),
            "completed": 0,
            "failed": 0,
            "skipped": asr_skipped,
            "reason": "--skip-asr specified",
        }
        incomplete_reasons.append(f"Speech ASR boundary check skipped (--skip-asr, {asr_skipped} boundaries unchecked)")
    else:
        run_targets = speech_targets if max_asr_checks is None else speech_targets[:max(0, max_asr_checks)]
        asr_skipped = len(speech_targets) - len(run_targets)
        ff = c.require_cmd("ffmpeg")
        boundary_warnings = 0
        with tempfile.TemporaryDirectory(prefix="x9-vedit-cutchk-") as tmp_s:
            tmp = Path(tmp_s)
            for idx, tgt in enumerate(run_targets):
                w_st, w_en = tgt["window"]
                w_dur = max(0.1, w_en - w_st)
                wav = tmp / f"cut_{idx:03d}.wav"
                c.run_cmd([
                    ff, "-hide_banner", "-v", "error", "-y",
                    "-ss", f"{w_st:.3f}", "-t", f"{w_dur:.3f}", "-i", str(video_path),
                    "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav),
                ], check=False, timeout=60)
                if not wav.exists() or wav.stat().st_size <= 44:
                    asr_failed += 1
                    cut_checks.append({
                        "kind": tgt["kind"],
                        "cut_at": round(tgt["cut_at"], 2),
                        "window": [round(w_st, 2), round(w_en, 2)],
                        "error": "failed to extract WAV window",
                    })
                    continue
                try:
                    res = c.transcribe_wav_words(wav, engine=engine, lang=lang, timeout=90)
                    heard = " ".join(w["text"] for w in res.get("words") or [])
                    item: dict[str, Any] = {
                        "kind": tgt["kind"],
                        "cut_at": round(tgt["cut_at"], 2),
                        "window": [round(w_st, 2), round(w_en, 2)],
                        "heard": heard,
                    }
                    if tgt["expected_before"]:
                        item["expected_before"] = " ".join(tgt["expected_before"])
                    if tgt["expected_after"]:
                        item["expected_after"] = " ".join(tgt["expected_after"])
                    if ((tgt["kind"] == "speech_start" or tgt["expected_before"])
                            and (tgt["kind"] == "speech_end" or tgt["expected_after"])):
                        compared += 1
                    else:
                        item["comparison"] = "missing reference words"
                    missing = _boundary_missing_words(tgt["expected_before"], tgt["expected_after"], heard)
                    if missing:
                        item["missing_expected"] = missing
                        boundary_warnings += 1
                        warnings.append(
                            f"Speech {tgt['kind']} at {_format_ts(tgt['cut_at'])}: expected word(s) {missing} not heard in '{heard}'"
                        )
                    cut_checks.append(item)
                    asr_completed += 1
                except Exception as exc:
                    asr_failed += 1
                    cut_checks.append({
                        "kind": tgt["kind"],
                        "cut_at": round(tgt["cut_at"], 2),
                        "window": [round(w_st, 2), round(w_en, 2)],
                        "error": str(exc),
                    })

        if asr_failed == len(run_targets) and run_targets:
            asr_status = "fail"
            errors.append(f"Speech ASR recheck failed on all {asr_failed} boundary check(s)")
        elif asr_failed > 0:
            asr_status = "incomplete"
            incomplete_reasons.append(f"Speech ASR recheck failed on {asr_failed} of {len(run_targets)} boundary check(s)")
        elif asr_skipped > 0:
            asr_status = "incomplete"
            incomplete_reasons.append(f"Speech ASR recheck skipped {asr_skipped} of {len(speech_targets)} boundaries (--max-asr-checks)")
        elif compared < asr_completed:
            asr_status = "incomplete"
            incomplete_reasons.append(f"Missing reference words for {asr_completed - compared} speech boundary checks")
        elif boundary_warnings > 0:
            asr_status = "warn"
        else:
            asr_status = "ok"

        checks["speech_asr"] = {
            "status": asr_status,
            "planned": len(speech_targets),
            "completed": asr_completed,
            "compared": compared,
            "failed": asr_failed,
            "skipped": asr_skipped,
        }

    # 6. Localized speech volume dip detection (relative to source audio)
    source_folder = Path(manifest.get("folder") or (edit_dir.parent if edit_dir.name == "_edit" else edit_dir))
    dip_res = detect_volume_dips(video_path, timeline, source_folder) if timeline else {
        "segments_checked": 0, "skipped": [], "dips": []
    }
    for dip in dip_res["dips"]:
        warnings.append(
            f"Localized speech volume dip in seg {dip['segment_index']} at "
            f"{_format_ts(dip['range'][0])}-{_format_ts(dip['range'][1])} (-{dip['drop_db']} dB vs source)"
        )
    if dip_res.get("lost"):
        dip_status = "fail"
        errors.append(f"Active source audio disappeared in segments {dip_res['lost']}")
    elif dip_res["skipped"]:
        dip_status = "incomplete"
        incomplete_reasons.extend(dip_res["skipped"])
    elif dip_res["dips"]:
        dip_status = "warn"
    else:
        dip_status = "ok" if dip_res["segments_checked"] else "skipped"
    checks["volume_dips"] = {
        "status": dip_status,
        "segments_checked": dip_res["segments_checked"],
        "skipped": dip_res["skipped"],
        "dips_found": len(dip_res["dips"]),
    }

    # 7. Explicit manual review boundary (automated verification never replaces watching/listening)
    checks["manual_review"] = {
        "status": "not_performed",
        "note": "Automated verification only; the video was not watched in motion or listened to by ear.",
    }

    auto_checks = [checks[k] for k in ("manifest", "av_sync", "loudness", "joins_sheet", "speech_asr", "volume_dips")]
    checks_summary = {
        "planned": len(auto_checks),
        "completed": sum(1 for ch in auto_checks if ch["status"] in ("ok", "warn")),
        "incomplete": sum(1 for ch in auto_checks if ch["status"] in ("incomplete", "missing")),
        "skipped": sum(1 for ch in auto_checks if ch["status"].startswith("skipped")),
        "failed": sum(1 for ch in auto_checks if ch["status"] == "fail"),
    }

    if errors:
        overall_status = "fail"
    elif incomplete_reasons:
        overall_status = "incomplete"
    elif warnings:
        overall_status = "warn"
    else:
        overall_status = "ok"

    return {
        "status": overall_status,
        "video": str(video_path),
        "resolution": f"{info['width']}x{info['height']}",
        "fps": info["fps"],
        "duration": info["duration"],
        "video_duration": info["video_duration"],
        "audio_duration": info["audio_duration"],
        "av_duration_diff": info["av_duration_diff"],
        "overall_audio": overall_audio,
        "zones": zones,
        "joins_sheet": joins_res["sheets"][0] if joins_res["sheets"] else None,
        "joins_sheets": joins_res["sheets"],
        "join_timestamps": join_times,
        "join_entries": joins_res["entries"],
        "speech_cut_recheck": cut_checks,
        "volume_dips": dip_res["dips"],
        "checks": checks,
        "checks_summary": checks_summary,
        "errors": errors,
        "warnings": warnings,
        "incomplete_reasons": incomplete_reasons,
    }


def color_preview(folder: Path, *, plan_path: Path | None = None, out_path: Path | None = None) -> dict[str, Any]:
    """Generate a side-by-side Before | After JPEG sheet for every clip with color correction in plan.json."""
    folder = folder.expanduser().resolve()
    edit_dir = c.workspace(folder)
    pfile = plan_path.expanduser().resolve() if plan_path else (edit_dir / "plan.json")
    plan = json.loads(pfile.read_text(encoding="utf-8"))
    errors = rmod.validate_plan(plan, folder)
    if errors:
        raise ValueError("Invalid plan.json:\n- " + "\n- ".join(errors))

    ff = c.require_cmd("ffmpeg")
    out_jpg = c.check_output(out_path or edit_dir / "color_preview.jpg", refresh=out_path is None)
    rmod.check_destinations(plan, folder, [out_jpg])
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    issues = []
    pairs: list[Path] = []
    details: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix=".x9-vedit-col-", dir=out_jpg.parent) as tmp_s:
        tmp = Path(tmp_s)
        seen: set[str] = set()
        clips = [item for s in plan["segments"] for item in [s, *(s.get("cover_broll") or [])]]
        for idx, seg in enumerate(clips):
            col_cfg = rmod._effective_color(plan, seg)
            if not col_cfg or col_cfg == "none":
                continue
            src = rmod.resolve_media_path(folder, str(seg["source"]))
            info = c.probe_media(src)
            duration = info["video_duration"] or info["duration"]
            if seg.get("kind") == "speech":
                st, en = rmod.speech_ranges(seg, duration)[0]
            elif "kind" not in seg:
                st = float(seg.get("source_start", 0))
                en = min(duration, st + float(seg["duration"]))
            else:
                st = float(seg.get("start") or 0.0)
                en = float(seg["end"]) if seg.get("end") is not None else duration
            key = f"{src.resolve()}:{st}:{en}:{json.dumps(col_cfg, sort_keys=True)}"
            if key in seen:
                continue
            seen.add(key)
            mid = min(max(st, (st + en) / 2.0), max(0.0, info["duration"] - 0.1))

            cfilters, cmeta = c.resolve_color_spec(
                col_cfg, video_path=src, start_s=st, duration_s=en - st, is_hdr=info["is_hdr"],
            )
            if cmeta.get("unsupported"):
                issues.append(f"{src.name}: unsupported filters {cmeta['unsupported']}")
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
            if r.returncode == 0 and pair_jpg.is_file() and pair_jpg.stat().st_size:
                pairs.append(pair_jpg)
                details.append({"source": src.name, "sample_at": round(mid, 2), "applied": cmeta})

            else:
                issues.append(f"{src.name}: preview extraction failed")

        if not pairs:
            if issues:
                return {"status": "fail", "preview": None, "clips": [], "errors": issues}
            return {"status": "none", "preview": None, "clips": [], "note": "No color correction configured in plan.json"}

        if len(pairs) == 1:
            staged = pairs[0]
        else:
            inputs: list[str] = []
            for p in pairs:
                inputs += ["-i", str(p)]
            staged = tmp / "preview.jpg"
            chains = [f"[{i}:v]scale=1280:-2[s{i}]" for i in range(len(pairs))]
            stack = "".join(f"[s{i}]" for i in range(len(pairs)))
            fc = ";".join(chains) + f";{stack}vstack=inputs={len(pairs)}[out]"
            c.run_cmd([
                ff, "-hide_banner", "-v", "error", "-y",
                *inputs, "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", "-q:v", "4", str(staged),
            ], timeout=60)
        if out_path is None:
            os.replace(staged, out_jpg)
        else:
            c.publish_exclusive(staged, out_jpg)

    return {"status": "incomplete" if issues else "ok", "preview": str(out_jpg), "clips": details, "errors": issues}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Verify a rendered MP4 (sync, joins sheets, loudness, dips, ASR boundaries)")
    p_chk.add_argument("video", type=Path)
    p_chk.add_argument("--manifest", type=Path, default=None)
    p_chk.add_argument("--skip-joins", action="store_true", help="Reuse verified unchanged joins when available")
    p_chk.add_argument("--skip-asr", action="store_true")
    p_chk.add_argument("--max-asr-checks", type=int, default=None, help="Optional cap on speech boundary ASR checks")
    p_chk.add_argument("--engine", choices=("auto", "gigaam", "whisper"), default="auto")
    p_chk.add_argument("--lang", default="ru")

    p_col = sub.add_parser("color-preview", help="Side-by-side Before|After preview of color correction in plan.json")
    p_col.add_argument("folder", type=Path)
    p_col.add_argument("--plan", type=Path, default=None)
    p_col.add_argument("--out", type=Path, default=None)

    args = ap.parse_args()
    if args.cmd == "check":
        rep = verify_render(
            args.video,
            manifest_path=args.manifest,
            skip_asr=args.skip_asr,
            skip_joins=args.skip_joins,
            max_asr_checks=args.max_asr_checks,
            engine=args.engine,
            lang=args.lang,
        )
    else:
        rep = color_preview(args.folder, plan_path=args.plan, out_path=args.out)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep.get("status") != "fail" else 1


if __name__ == "__main__":
    raise SystemExit(main())
