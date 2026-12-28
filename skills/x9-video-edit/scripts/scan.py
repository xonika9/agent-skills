#!/usr/bin/env python3
"""Scan a footage folder: probe media, build B-roll contact sheets, transcribe speech with word timestamps.

Usage:
  python3 scan.py <folder> [--engine auto|gigaam|whisper] [--lang ru] [--force] [--no-transcribe]

Writes all working artifacts under `<folder>/_edit/`:
  - inventory.json          full ffprobe metadata, guessed roles, sheet paths, transcript paths
  - transcripts/<stem>.json cached word-level timestamps + phrases per speech clip
  - sheets/<stem>.jpg       3x2 visual contact sheet per video clip
  - takes_packed.md         compact phrase-level transcript across all speech clips for LLM planning
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def make_contact_sheet(video_path: Path, out_jpg: Path, duration_s: float) -> bool:
    """Extract a 3x2 (6-frame) JPEG contact sheet evenly distributed across the full clip duration."""
    ff = c.require_cmd("ffmpeg")
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    dur = max(duration_s, 0.2)
    positions = [
        min(max(0.02, dur * (i + 0.5) / 6.0), max(0.02, dur - 0.05))
        for i in range(6)
    ]
    with tempfile.TemporaryDirectory(prefix="x9-vedit-sheet-") as tmp_s:
        tmp = Path(tmp_s)
        frames: list[Path] = []
        for idx, ts in enumerate(positions):
            fp = tmp / f"f_{idx}.jpg"
            for attempt_ts in (ts, max(0.0, ts - 0.25), 0.0):
                c.run_cmd([
                    ff, "-hide_banner", "-v", "error", "-y",
                    "-ss", f"{attempt_ts:.3f}", "-i", str(video_path),
                    "-frames:v", "1", "-vf", "scale=360:-2:force_original_aspect_ratio=decrease",
                    "-q:v", "5", str(fp),
                ], check=False, timeout=30)
                if fp.exists() and fp.stat().st_size > 0:
                    frames.append(fp)
                    break
        if not frames:
            return False
        inputs: list[str] = []
        for fp in frames:
            inputs += ["-i", str(fp)]
        n = len(frames)
        stack = "".join(f"[{i}:v]" for i in range(n))
        fc = f"{stack}concat=n={n}:v=1:a=0,tile=3x2:padding=4:margin=4:color=black[out]"
        r = c.run_cmd([
            ff, "-hide_banner", "-v", "error", "-y",
            *inputs, "-filter_complex", fc, "-map", "[out]",
            "-frames:v", "1", "-q:v", "5", str(out_jpg),
        ], check=False, timeout=60)
        return r.returncode == 0 and out_jpg.exists() and out_jpg.stat().st_size > 0


def stable_media_id(media: Path, used_ids: set[str]) -> str:
    """Deterministic filename-based cache key that stays stable when other files enter the folder."""
    base = media.stem
    candidate = base
    if candidate.casefold() in used_ids:
        digest = hashlib.sha1(media.name.encode("utf-8")).hexdigest()[:6]
        candidate = f"{base}_{digest}"
    used_ids.add(candidate.casefold())
    return candidate


def extract_wav_16k(video_path: Path, wav_out: Path) -> bool:
    ff = c.require_cmd("ffmpeg")
    cmd = [
        ff, "-hide_banner", "-v", "error", "-y", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav_out),
    ]
    r = c.run_cmd(cmd, check=False, timeout=180)
    return r.returncode == 0 and wav_out.exists() and wav_out.stat().st_size > 44


def _cached_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _asr_key(engine: str, lang: str) -> dict[str, Any]:
    key = {"engine": engine, "lang": lang}
    for name in (engine, "vad"):
        path = c.models_dir() / c.MODELS[name]
        key[name] = c.source_key(path) if path.is_file() else str(path.resolve())
    return key


def scan_folder(
    folder: Path,
    *,
    engine: str = "auto",
    lang: str = "ru",
    force: bool = False,
    no_transcribe: bool = False,
) -> dict[str, Any]:
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    edit_dir = c.workspace(folder)
    sheets_dir = edit_dir / "sheets"
    tr_dir = edit_dir / "transcripts"
    if sheets_dir.is_symlink() or tr_dir.is_symlink():
        raise ValueError("Refusing symlinked sheet or transcript directory")
    sheets_dir.mkdir(parents=True, exist_ok=True)
    tr_dir.mkdir(parents=True, exist_ok=True)

    # Scan top-level files only (skip _edit and hidden files) to avoid picking up renders or caches.
    candidates = sorted(
        p for p in folder.iterdir()
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in (c.VIDEO_EXT | c.AUDIO_EXT)
    )
    companion_docs = sorted(
        p.name for p in folder.iterdir()
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in c.DOC_EXT
    )

    inv_path = c.check_output(edit_dir / "inventory.json", refresh=True)
    previous = {f["file"]: f for f in _cached_json(inv_path).get("files", [])}
    if not no_transcribe:
        engine = c.selected_engine(engine, lang)
        asr_key = _asr_key(engine, lang)
    errors: list[str] = []
    items: list[dict[str, Any]] = []
    warnings: list[str] = []
    packed_lines: list[str] = ["# Packed Transcripts", ""]
    used_ids: set[str] = set()

    for media in candidates:
        try:
            key = c.source_key(media)
            info = c.probe_media(media)
        except Exception as exc:
            errors.append(f"{media.name}: ffprobe failed ({exc})")
            continue

        safe_id = stable_media_id(media, used_ids)
        role = c.classify_role(media, info, has_speech=False)
        sheet_rel: str | None = None
        tr_rel: str | None = None
        word_count = 0
        phrase_count = 0
        asr_error: str | None = None

        if info["has_video"]:
            sheet_path = c.check_output(sheets_dir / f"{safe_id}.jpg", refresh=True)
            old = previous.get(media.name, {})
            try:
                sheet_rel = str(sheet_path.relative_to(folder))
                if (force or old.get("source_key") != key or old.get("contact_sheet") != sheet_rel
                        or not sheet_path.is_file() or not sheet_path.stat().st_size):
                    if not make_contact_sheet(media, sheet_path, info["duration"]):
                        raise RuntimeError("could not extract frames")
            except Exception as exc:
                sheet_rel = None
                errors.append(f"{media.name}: contact sheet failed ({exc})")

            if info["orientation"] == "portrait":
                warnings.append(f"{media.name}: vertical video ({info['width']}x{info['height']}); default render uses blur-pillarbox to fit 16:9")
            if info["is_hdr"]:
                warnings.append(f"{media.name}: HDR ({info['color_transfer']}); {c.hdr_mode()}")

        if not no_transcribe and info["has_audio"]:
            tr_path = c.check_output(tr_dir / f"{safe_id}.json", refresh=True)
            tr_data = _cached_json(tr_path) if not force else {}
            if tr_data.get("source_key") != key or tr_data.get("asr_key") != asr_key:
                try:
                    with tempfile.TemporaryDirectory(prefix="x9-vedit-scan-") as tmp:
                        wav = Path(tmp) / "audio.wav"
                        if not extract_wav_16k(media, wav):
                            raise RuntimeError("audio extraction failed")
                        tr_data = c.transcribe_wav_words(
                            wav, engine=engine, lang=lang, timeout=max(300.0, info["duration"] * 3.0),
                        )
                    tr_data.update(source=media.name, source_key=key, asr_key=asr_key)
                    tr_path.write_text(json.dumps(tr_data, ensure_ascii=False, indent=2), encoding="utf-8")
                except Exception as exc:
                    tr_data = None
                    asr_error = str(exc)
                    errors.append(f"{media.name}: transcription failed ({exc})")
                    if role == "broll":
                        role = "unknown"
            if tr_data is not None:
                tr_rel = str(tr_path.relative_to(folder))
                words = tr_data.get("words") or []
                phrases = tr_data.get("phrases") or []
                word_count = len(words)
                phrase_count = len(phrases)
                if word_count >= 2 and role == "broll":
                    role = "speech"
                if word_count >= 1:
                    packed_lines.append(f"## {media.name} ({info['duration']:.1f}s, {word_count} words)")
                    for ph in phrases:
                        packed_lines.append(f"  [{ph['start']:06.2f}-{ph['end']:06.2f}] {ph['text']}")
                    packed_lines.append("")

        items.append({
            "id": safe_id,
            "file": media.name,
            "source_key": key,
            "asr_key": asr_key if tr_rel else None,
            "role_guess": role,
            "duration": info["duration"],
            "width": info["width"],
            "height": info["height"],
            "orientation": info["orientation"],
            "fps": info["fps"],
            "has_video": info["has_video"],
            "has_audio": info["has_audio"],
            "is_hdr": info["is_hdr"],
            "color_transfer": info["color_transfer"],
            "word_count": word_count,
            "phrase_count": phrase_count,
            "contact_sheet": sheet_rel,
            "transcript": tr_rel,
            "asr_error": asr_error,
        })

    packed_path = c.check_output(edit_dir / "takes_packed.md", refresh=True)
    if len(packed_lines) == 2:
        packed_lines.append("_No speech clips transcribed._")
    packed_path.write_text("\n".join(packed_lines).rstrip() + "\n", encoding="utf-8")

    inventory = {
        "status": "partial" if errors else "ok",
        "errors": errors,
        "folder": str(folder),
        "edit_dir": str(edit_dir),
        "files": items,
        "companion_docs": companion_docs,
        "takes_packed": str(packed_path.relative_to(folder)),
        "warnings": warnings,
    }
    inv_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
    return inventory


def check_deps(engine: str = "auto", lang: str = "ru", no_transcribe: bool = False) -> dict[str, Any]:
    mdir = c.models_dir()
    report = {
        "ffmpeg": c.shutil.which("ffmpeg"),
        "ffprobe": c.shutil.which("ffprobe"),
        "ffmpeg_major": c.ffmpeg_major_version(),
        "transcribe_cli": c.engine_cli("gigaam"),
        "whisper_cli": c.engine_cli("whisper"),
        "models_dir": str(mdir),
        "gigaam_model": str(mdir / c.MODELS["gigaam"]) if (mdir / c.MODELS["gigaam"]).exists() else None,
        "whisper_model": str(mdir / c.MODELS["whisper"]) if (mdir / c.MODELS["whisper"]).exists() else None,
        "vad_model": str(mdir / c.MODELS["vad"]) if (mdir / c.MODELS["vad"]).exists() else None,
    }
    missing = [name for name in ("ffmpeg", "ffprobe") if not report[name]]
    if not no_transcribe:
        chosen = c.selected_engine(engine, lang)
        if not c.engine_cli(chosen) or not report[f"{chosen}_model"]:
            missing.append(f"{c.ENGINES[chosen]} + {c.MODELS[chosen]}")
    report["status"] = "ok" if not missing else "missing"
    report["missing"] = missing
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", nargs="?", help="Folder containing footage, music, and intro/outro")
    ap.add_argument("--check", action="store_true", help="Check installed ffmpeg, ffprobe, and ASR dependencies")
    ap.add_argument("--engine", choices=("auto", "gigaam", "whisper"), default="auto")
    ap.add_argument("--lang", default="ru")
    ap.add_argument("--force", action="store_true", help="Re-generate contact sheets and transcripts")
    ap.add_argument("--no-transcribe", action="store_true", help="Skip ASR transcription (probe and sheets only)")
    args = ap.parse_args()

    if args.check:
        rep = check_deps(args.engine, args.lang, args.no_transcribe)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["status"] == "ok" else 2

    if not args.folder:
        ap.error("folder is required unless --check is set")

    inv = scan_folder(
        Path(args.folder),
        engine=args.engine,
        lang=args.lang,
        force=args.force,
        no_transcribe=args.no_transcribe,
    )
    summary = {
        "status": inv["status"],
        "errors": inv["errors"],
        "inventory": str(Path(inv["edit_dir"]) / "inventory.json"),
        "takes_packed": str(Path(inv["folder"]) / inv["takes_packed"]),
        "counts": {
            role: sum(1 for f in inv["files"] if f["role_guess"] == role)
            for role in ("intro", "outro", "music", "speech", "broll", "unknown")
        },
        "files": [
            {
                "file": f["file"],
                "role": f["role_guess"],
                "dur": f["duration"],
                "size": f"{f['width']}x{f['height']}" if f["has_video"] else "audio",
                "words": f["word_count"],
                "sheet": f["contact_sheet"],
            }
            for f in inv["files"]
        ],
        "companion_docs": inv["companion_docs"],
        "warnings": inv["warnings"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if inv["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
