#!/usr/bin/env python3
"""Shared stdlib helpers for x9-video-edit scripts (ffprobe, ffmpeg, ASR, color, audio)."""
from __future__ import annotations

import array
import errno
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

VIDEO_EXT = {
    ".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".m2ts", ".ts", ".mpg", ".mpeg", ".3gp",
}
AUDIO_EXT = {
    ".mp3", ".m4a", ".wav", ".flac", ".ogg", ".oga", ".opus", ".aac", ".aif", ".aiff",
}
DOC_EXT = {".txt", ".md", ".rtf", ".doc", ".docx", ".pdf"}

TRUE_PEAK_LIMIT_DBTP = -1.0

ENGINES = {"gigaam": "transcribe-cli", "whisper": "whisper-cli"}
MODELS = {
    "gigaam": "gigaam-v4-e2e-rnnt-Q8_0.gguf",
    "whisper": "ggml-large-v3-turbo-q8_0.bin",
    "vad": "ggml-silero-v6.2.0.bin",
}

INTRO_RE = re.compile(r"(^|[\s._-])(intro|opening|open|start|заставк|открыв|интро|начал)", re.I)
OUTRO_RE = re.compile(r"(^|[\s._-])(outro|ending|end|close|closing|финал|закрыв|аутро|конец|концовк)", re.I)

HDR_TRANSFERS = {"arib-std-b67", "smpte2084"}

COLOR_PRESETS: dict[str, dict[str, Any]] = {
    "none": {},
    "natural": {
        "white_balance": "auto",
        "contrast": 1.04,
        "vibrance": 0.08,
    },
    "bright_clean": {
        "white_balance": "auto",
        "exposure": 0.12,
        "contrast": 1.05,
        "vibrance": 0.06,
    },
    "warm": {
        "white_balance": "auto",
        "temperature": 6100,
        "contrast": 1.03,
        "vibrance": 0.06,
    },
}

_FILTER_CACHE: set[str] | None = None
_FFMPEG_MAJOR_CACHE: int | None = None


def source_key(path: Path) -> dict[str, Any]:
    st = path.stat()
    return {"name": path.name, "path": str(path.resolve()), "size": st.st_size, "mtime_ns": st.st_mtime_ns}


def check_output(path: Path, *, refresh: bool = False) -> Path:
    """Resolve parent aliases without dereferencing an existing output symlink."""
    path = path.expanduser()
    path = path.parent.resolve() / path.name
    if path.is_symlink() or (path.exists() and (not refresh or not path.is_file() or path.stat().st_nlink > 1)):
        raise FileExistsError(f"Refusing to overwrite {path}")
    return path


def publish_exclusive(src: Path, dest: Path, mode: int = 0o644) -> None:
    """Publish src to a non-existent dest without overwriting, including across volumes and on filesystems without hardlinks (e.g., exFAT)."""
    try:
        os.link(src, dest)
        return
    except OSError as exc:
        if exc.errno not in (errno.EOPNOTSUPP, errno.ENOTSUP, errno.EPERM, errno.EXDEV, errno.EMLINK):
            raise
        err = exc.errno

    tag = hashlib.sha256(dest.name.encode("utf-8", "surrogateescape")).hexdigest()[:16]
    staged_local: Path | None = None
    candidate = src
    try:
        if err == errno.EXDEV:
            fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=f".x9-p-{tag}-")
            staged_local = Path(tmp_name)
            with os.fdopen(fd, "wb") as out_f, src.open("rb") as in_f:
                shutil.copyfileobj(in_f, out_f)
                out_f.flush()
                os.fsync(out_f.fileno())
            staged_local.chmod(mode)
            candidate = staged_local
            try:
                os.link(candidate, dest)
                return
            except OSError as exc2:
                if exc2.errno not in (errno.EOPNOTSUPP, errno.ENOTSUP, errno.EPERM, errno.EMLINK):
                    raise
        lock = dest.parent / f".x9-l-{tag}.lock"
        try:
            lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc2:
            raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(dest)) from exc2
        try:
            os.close(lock_fd)
            if os.path.lexists(dest):
                raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(dest))
            with candidate.open("rb") as f:
                os.fsync(f.fileno())
            os.replace(candidate, dest)
        finally:
            lock.unlink(missing_ok=True)
    finally:
        if staged_local is not None:
            staged_local.unlink(missing_ok=True)


def workspace(folder: Path) -> Path:
    edit = folder / "_edit"
    if edit.is_symlink():
        raise ValueError(f"Refusing symlinked workspace: {edit}")
    edit.mkdir(exist_ok=True)
    return edit


def models_dir() -> Path:
    env = os.environ.get("X9_TRANSCRIPTS_MODELS")
    return Path(env).expanduser() if env else Path.home() / ".cache" / "x9-video-transcripts" / "models"


def engine_cli(engine: str) -> str | None:
    env_var = "X9_TRANSCRIBE_CLI" if engine == "gigaam" else "X9_WHISPER_CLI"
    return shutil.which(os.environ.get(env_var) or ENGINES[engine])


def require_cmd(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required command not found on PATH: {name}")
    return path


def ffmpeg_filters() -> set[str]:
    global _FILTER_CACHE
    if _FILTER_CACHE is not None:
        return _FILTER_CACHE
    ff = shutil.which("ffmpeg")
    if not ff:
        _FILTER_CACHE = set()
        return _FILTER_CACHE
    r = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    found: set[str] = set()
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.match(r"^[T.][S.][C.]?$", parts[0]):
            found.add(parts[1])
    _FILTER_CACHE = found
    return found


def ffmpeg_major_version() -> int:
    global _FFMPEG_MAJOR_CACHE
    if _FFMPEG_MAJOR_CACHE is not None:
        return _FFMPEG_MAJOR_CACHE
    ff = shutil.which("ffmpeg")
    if not ff:
        _FFMPEG_MAJOR_CACHE = 0
        return 0
    r = subprocess.run([ff, "-version"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    first = (r.stdout.splitlines() or [""])[0]
    m = re.search(r"ffmpeg version\s+n?(\d+)", first, re.I)
    _FFMPEG_MAJOR_CACHE = int(m.group(1)) if m else 0
    return _FFMPEG_MAJOR_CACHE


def filter_complex_script_flag() -> str:
    """FFmpeg 8/9 removed -filter_complex_script in favor of -/filter_complex."""
    return "-/filter_complex" if ffmpeg_major_version() >= 8 else "-filter_complex_script"


def run_cmd(cmd: list[str], *, timeout: float | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        tail = "\n".join((r.stderr or r.stdout).strip().splitlines()[-12:])
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(cmd[:6])}...\n{tail}")
    return r


def _parse_stream_duration(stream: dict[str, Any] | None) -> float | None:
    """Extract per-stream duration in seconds from ffprobe stream dict (MP4 duration or MKV DURATION tag)."""
    if not stream:
        return None
    raw = stream.get("duration")
    if raw not in (None, "", "N/A"):
        try:
            return float(raw)
        except (TypeError, ValueError):
            pass
    tags = stream.get("tags") or {}
    for k, v in tags.items():
        if k.upper().startswith("DURATION") and isinstance(v, str):
            m = re.match(r"^(\d+):(\d+):(\d+(?:\.\d+)?)$", v.strip())
            if m:
                return int(m.group(1)) * 3600.0 + int(m.group(2)) * 60.0 + float(m.group(3))
    return None


def probe_media(path: Path) -> dict[str, Any]:
    """Probe media file metadata (dimensions respecting rotation, fps, stream durations, HDR, audio)."""
    ffprobe = require_cmd("ffprobe")
    r = run_cmd([
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ], timeout=60)
    data = json.loads(r.stdout)
    streams = data.get("streams", [])
    fmt = data.get("format", {})
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    v_dur = _parse_stream_duration(vstream)
    a_dur = _parse_stream_duration(astream)
    duration = float(fmt.get("duration") or v_dur or a_dur or 0.0)
    av_diff = round(abs(v_dur - a_dur), 3) if (v_dur is not None and a_dur is not None) else None
    width = int((vstream or {}).get("width") or 0)
    height = int((vstream or {}).get("height") or 0)

    rotation = 0
    if vstream:
        tags = vstream.get("tags") or {}
        if "rotate" in tags:
            try:
                rotation = int(float(tags["rotate"]))
            except ValueError:
                rotation = 0
        for sd in vstream.get("side_data_list") or []:
            if "rotation" in sd:
                try:
                    rotation = int(float(sd["rotation"]))
                except ValueError:
                    pass
    if abs(rotation) % 180 == 90:
        width, height = height, width

    fps = 0.0
    if vstream:
        rate_s = vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0/1"
        if "/" in rate_s:
            num, den = rate_s.split("/", 1)
            if float(den) > 0:
                fps = round(float(num) / float(den), 3)
        else:
            try:
                fps = round(float(rate_s), 3)
            except ValueError:
                fps = 0.0

    color_transfer = (vstream or {}).get("color_transfer") or ""
    color_primaries = (vstream or {}).get("color_primaries") or ""
    is_hdr = color_transfer.lower() in HDR_TRANSFERS

    orientation = "none"
    if width and height:
        if width > height:
            orientation = "landscape"
        elif height > width:
            orientation = "portrait"
        else:
            orientation = "square"

    return {
        "duration": round(duration, 3),
        "video_duration": round(v_dur, 3) if v_dur is not None else None,
        "audio_duration": round(a_dur, 3) if a_dur is not None else None,
        "av_duration_diff": av_diff,
        "streams": [stream.get("codec_type") for stream in streams if stream.get("codec_type") in ("video", "audio")],
        "has_video": vstream is not None,
        "has_audio": astream is not None,
        "width": width,
        "height": height,
        "rotation": rotation,
        "orientation": orientation,
        "fps": fps,
        "video_codec": (vstream or {}).get("codec_name"),
        "audio_codec": (astream or {}).get("codec_name"),
        "sample_rate": int((astream or {}).get("sample_rate") or 0) if astream else 0,
        "channels": int((astream or {}).get("channels") or 0) if astream else 0,
        "color_transfer": color_transfer,
        "color_primaries": color_primaries,
        "is_hdr": is_hdr,
    }


def classify_role(path: Path, info: dict[str, Any], has_speech: bool = False) -> str:
    """Heuristically classify a source file into intro, outro, music, speech, or broll."""
    ext = path.suffix.lower()
    stem = path.stem
    if ext in AUDIO_EXT or (info.get("has_audio") and not info.get("has_video")):
        return "music"
    if INTRO_RE.search(stem):
        return "intro"
    if OUTRO_RE.search(stem):
        return "outro"
    if has_speech:
        return "speech"
    return "broll"


def parse_gigaam_tokens(report: str, speech_regions: list[tuple[float, float]] | None = None) -> list[dict[str, Any]]:
    """Parse GigaAM v4 --timestamps token stdout into word-level [{start, end, text}]."""
    count_m = re.search(r"^tokens:\s*(\d+)$", report, re.M)
    tokens = re.findall(r"^ +\[ *([\d.]+) -> *([\d.]+)\] p=\S+ (.*)$", report, re.M)
    if not count_m or int(count_m.group(1)) != len(tokens):
        if re.search(r"^text:\s*\S", report, re.M):
            raise RuntimeError("transcribe-cli: missing or incomplete token timestamps")
        return []

    words: list[dict[str, Any]] = []
    for t0_s, t1_s, piece in tokens:
        start, end = float(t0_s), float(t1_s)
        if end < start:
            end = start
        if not words or piece.startswith("▁"):
            text = piece.lstrip("▁")
            words.append({"start": round(start, 3), "end": round(end, 3), "text": text})
        else:
            words[-1]["end"] = round(max(words[-1]["end"], end), 3)
            words[-1]["text"] += piece

    words = [w for w in words if w["text"].strip()]
    if speech_regions is not None:
        filtered: list[dict[str, Any]] = []
        idx = 0
        for w in words:
            while idx < len(speech_regions) and speech_regions[idx][1] + 0.25 < w["start"]:
                idx += 1
            if idx < len(speech_regions) and speech_regions[idx][0] <= w["end"] + 0.25:
                filtered.append(w)
        words = filtered
    return words


def parse_whisper_json(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse whisper-cli -ojf JSON output into word-level [{start, end, text}]."""
    words: list[dict[str, Any]] = []
    for seg in data.get("transcription", []):
        tokens = seg.get("tokens")
        if tokens:
            cur: dict[str, Any] | None = None
            for tok in tokens:
                raw = tok.get("text", "")
                if not raw or raw.startswith("[_") or raw.startswith("<|"):
                    continue
                off = tok.get("offsets") or {}
                t0 = float(off.get("from", 0)) / 1000.0
                t1 = float(off.get("to", 0)) / 1000.0
                if raw.startswith(" ") or cur is None:
                    piece = raw.strip()
                    if piece:
                        cur = {"start": round(t0, 3), "end": round(max(t1, t0), 3), "text": piece}
                        words.append(cur)
                else:
                    cur["text"] += raw.strip()
                    cur["end"] = round(max(cur["end"], t1), 3)
        else:
            text = (seg.get("text") or "").strip()
            off = seg.get("offsets") or {}
            if text:
                t0 = float(off.get("from", 0)) / 1000.0
                t1 = float(off.get("to", 0)) / 1000.0
                words.append({"start": round(t0, 3), "end": round(max(t1, t0), 3), "text": text})
    # Spread stacked timestamps monotonically.
    i = 0
    while i < len(words):
        j = i
        while j + 1 < len(words) and words[j + 1]["start"] <= words[i]["start"] + 0.005:
            j += 1
        if j > i:
            t0 = words[i]["start"]
            nxt = words[j + 1]["start"] if j + 1 < len(words) else words[j]["end"]
            t1 = max(nxt if nxt > t0 else words[j]["end"], t0 + 0.12 * (j - i + 1))
            step = (t1 - t0) / (j - i + 1)
            for k in range(i, j + 1):
                words[k]["start"] = round(t0 + step * (k - i), 3)
                words[k]["end"] = round(t0 + step * (k - i + 1), 3)
        i = j + 1
    return words


def pack_words_to_phrases(words: list[dict[str, Any]], gap_s: float = 0.5, max_chars: int = 90) -> list[dict[str, Any]]:
    """Group word timestamps into compact phrase lines for LLM reading."""
    phrases: list[dict[str, Any]] = []
    for w in words:
        text = w["text"].strip()
        if not text:
            continue
        if phrases:
            prev = phrases[-1]
            if (
                w["start"] - prev["end"] < gap_s
                and len(prev["text"]) + 1 + len(text) <= max_chars
                and not prev["text"].endswith((".", "!", "?", "…"))
            ):
                prev["end"] = w["end"]
                prev["text"] = f"{prev['text']} {text}"
                continue
        phrases.append({"start": w["start"], "end": w["end"], "text": text})
    return phrases


def selected_engine(engine: str, lang: str) -> str:
    if engine != "auto":
        return engine
    if lang in ("ru", "en") and engine_cli("gigaam") and (models_dir() / MODELS["gigaam"]).is_file():
        return "gigaam"
    return "whisper"


def transcribe_wav_words(
    wav_path: Path,
    *,
    engine: str = "auto",
    lang: str = "ru",
    vad_threshold: float | None = None,
    timeout: float = 600.0,
) -> dict[str, Any]:
    """Run local GigaAM v4 or Whisper on a 16 kHz mono WAV and return word-level timestamps."""
    mdir = models_dir()
    chosen = selected_engine(engine, lang)
    cli = engine_cli(chosen)
    if not cli:
        raise RuntimeError(f"Recognizer CLI not found for engine '{chosen}': {ENGINES[chosen]}")
    model = mdir / MODELS[chosen]
    if not model.exists():
        raise RuntimeError(f"Model file missing: {model}")
    vad = mdir / MODELS["vad"]
    vad_path = vad if vad.exists() else None

    if chosen == "gigaam":
        speech_regions: list[tuple[float, float]] | None = None
        if vad_path is not None:
            vcmd = [cli, "-m", str(vad_path)]
            if vad_threshold is not None:
                vcmd += ["--vad-threshold", f"{vad_threshold:g}"]
            vcmd.append(str(wav_path))
            vr = run_cmd(vcmd, timeout=timeout)
            speech_regions = [(float(a), float(b)) for a, b in re.findall(r" t0=([\d.]+) t1=([\d.]+)", vr.stdout)]
            if not speech_regions:
                return {"engine": "gigaam", "model": model.name, "words": [], "phrases": []}
        rr = run_cmd([cli, "-m", str(model), "--timestamps", "token", str(wav_path)], timeout=timeout)
        if "run: ok" not in rr.stdout.splitlines():
            raise RuntimeError("transcribe-cli did not report 'run: ok'")
        words = parse_gigaam_tokens(rr.stdout, speech_regions)
        return {
            "engine": "gigaam",
            "model": model.name,
            "words": words,
            "phrases": pack_words_to_phrases(words),
        }

    with tempfile.TemporaryDirectory(prefix="x9-vedit-wh-") as tmp:
        out_base = Path(tmp) / "words"
        wcmd = [cli, "-m", str(model), "-l", lang, "-ml", "1", "-sow", "-ojf", "-of", str(out_base)]
        if vad_path is not None:
            wcmd += ["--vad", "-vm", str(vad_path)]
            if vad_threshold is not None:
                wcmd += ["-vt", f"{vad_threshold:g}"]
        wcmd += ["-f", str(wav_path)]
        run_cmd(wcmd, timeout=timeout)
        jpath = Path(f"{out_base}.json")
        if not jpath.exists():
            raise RuntimeError("whisper-cli produced no JSON output")
        words = parse_whisper_json(json.loads(jpath.read_text(encoding="utf-8")))
        return {
            "engine": "whisper",
            "model": model.name,
            "words": words,
            "phrases": pack_words_to_phrases(words),
        }


def wav_rms_envelope(wav_path: Path, frame_ms: int = 20) -> tuple[float, list[float]]:
    """Compute dBFS RMS loudness envelope in pure Python stdlib (no numpy)."""
    with wave.open(str(wav_path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        if sw != 2:
            raise RuntimeError(f"Expected 16-bit PCM WAV, got sample width {sw}")
        raw = w.readframes(w.getnframes())
    samples = array.array("h")
    samples.frombytes(raw)
    step = max(1, int(sr * frame_ms / 1000)) * ch
    env: list[float] = []
    for i in range(0, len(samples), step):
        chunk = samples[i:i + step]
        if not chunk:
            break
        sq = sum(s * s for s in chunk) / len(chunk)
        rms = math.sqrt(sq) / 32768.0
        db = 20.0 * math.log10(rms + 1e-9)
        env.append(round(db, 1))
    return frame_ms / 1000.0, env


def snap_cut_boundary(
    env_db: list[float],
    frame_s: float,
    target_s: float,
    *,
    side: str,
    pad_s: float = 0.06,
    search_s: float = 0.25,
    silence_db: float = -45.0,
    neighbor: float | None = None,
) -> float:
    """Refine a speech cut edge toward the quietest point so word heads/tails are not clipped.

    side='start': look backward up to search_s for quiet floor, keep pad_s before speech onset.
    side='end':   look forward up to search_s so quiet word tails (-45..-58 dB) finish before cutting.
    """
    if not env_db or frame_s <= 0:
        return max(0.0, target_s)
    total_s = len(env_db) * frame_s
    idx = min(max(0, int(round(target_s / frame_s))), len(env_db) - 1)
    midpoint = (neighbor + target_s) / 2 if neighbor is not None else None
    if midpoint is not None:
        search_s = min(search_s, abs(target_s - midpoint))
    win = max(1, int(round(search_s / frame_s)))

    if side == "start":
        lo = max(0, idx - win)
        hi = min(len(env_db) - 1, idx + max(1, win // 3))
        # Walk backwards from target while still in active speech.
        pos = idx
        while pos > lo and env_db[pos] > silence_db:
            pos -= 1
        # Pick minimum energy in a small neighborhood around pos.
        best = min(range(max(lo, pos - 2), min(hi, pos + 2) + 1), key=lambda k: env_db[k])
        snapped = max(0.0, best * frame_s - pad_s * 0.5)
        if env_db[best] > silence_db or (midpoint is not None and round(snapped, 3) <= midpoint):
            return target_s
        return round(min(snapped, target_s + 0.04), 3)

    # side == "end": extend forward if the voice is still above silence_db (protects Russian word tails).
    lo = max(0, idx - max(1, win // 3))
    hi = min(len(env_db) - 1, idx + win)
    pos = idx
    while pos < hi and env_db[pos] > silence_db:
        pos += 1
    best = min(range(max(lo, pos - 1), min(hi, pos + 3) + 1), key=lambda k: env_db[k])
    snapped = min(total_s, best * frame_s + pad_s)
    if env_db[best] > silence_db or (midpoint is not None and round(snapped, 3) >= midpoint):
        return target_s
    return round(max(snapped, target_s - 0.02), 3)


def estimate_white_balance_gains(
    rgb_bytes: bytes,
    *,
    min_luma: int = 18,
    max_luma: int = 242,
    strength: float = 0.75,
    min_gain: float = 0.85,
    max_gain: float = 1.18,
) -> tuple[float, float, float]:
    """Estimate conservative gray-world white balance RGB gains from raw RGB24 pixels.

    Excludes deep shadows and clipped highlights, blends toward 1.0 by `strength`,
    and clamps gains so colored walls or clothes never cause harsh casts.
    """
    n = len(rgb_bytes) // 3
    if n == 0:
        return (1.0, 1.0, 1.0)
    sr = sg = sb = cnt = 0
    for i in range(0, n * 3, 3):
        r = rgb_bytes[i]
        g = rgb_bytes[i + 1]
        b = rgb_bytes[i + 2]
        luma = (77 * r + 150 * g + 29 * b) >> 8
        if min_luma <= luma <= max_luma:
            sr += r
            sg += g
            sb += b
            cnt += 1
    if cnt < 50:
        return (1.0, 1.0, 1.0)
    mr, mg, mb = sr / cnt, sg / cnt, sb / cnt
    avg = (mr + mg + mb) / 3.0
    if avg < 1.0:
        return (1.0, 1.0, 1.0)

    def gain(m: float) -> float:
        raw = avg / max(m, 1.0)
        blended = 1.0 + (raw - 1.0) * strength
        return round(min(max(blended, min_gain), max_gain), 4)

    return (gain(mr), gain(mg), gain(mb))


def sample_clip_wb_gains(
    video_path: Path,
    start_s: float = 0.0,
    duration_s: float = 0.0,
    *,
    is_hdr: bool = False,
) -> tuple[float, float, float]:
    """Sample up to 5 low-res RGB24 frames from a clip and compute conservative WB gains."""
    ff = require_cmd("ffmpeg")
    dur = max(duration_s, 0.5)
    sample_dur = min(dur, 12.0)
    fps_expr = f"{min(5.0, max(1.0, 5.0 / sample_dur)):.4f}"
    vf_parts = [f"fps={fps_expr}"]
    if is_hdr:
        vf_parts.extend(hdr_to_sdr_filters())
    vf_parts.append("scale=160:90:force_original_aspect_ratio=decrease")
    cmd = [ff, "-hide_banner", "-v", "error"]
    if start_s > 0:
        cmd += ["-ss", f"{start_s:.3f}"]
    cmd += [
        "-t", f"{sample_dur:.3f}", "-i", str(video_path),
        "-vf", ",".join(vf_parts),
        "-frames:v", "5", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    if r.returncode != 0 or not r.stdout:
        return (1.0, 1.0, 1.0)
    return estimate_white_balance_gains(r.stdout)


def hdr_to_sdr_filters() -> list[str]:
    """Return FFmpeg video filter chain for HLG/PQ HDR -> SDR bt709 using available filters."""
    avail = ffmpeg_filters()
    if "zscale" in avail and "tonemap" in avail:
        return [
            "zscale=t=linear:npl=203",
            "format=gbrpf32le",
            "zscale=p=bt709",
            "tonemap=hable:desat=0",
            "zscale=t=bt709:m=bt709:r=tv",
            "format=yuv420p",
        ]
    if "colorspace" in avail:
        return ["colorspace=all=bt709:iall=bt2020:fast=1", "format=yuv420p"]
    return ["format=yuv420p"]


def hdr_mode() -> str:
    chain = hdr_to_sdr_filters()
    if any(f.startswith("tonemap=") for f in chain):
        return "zscale + Hable tone mapping"
    fallback = "colorspace fast" if chain[0].startswith("colorspace") else "pixel format only"
    return f"{fallback} (no HDR tone mapping)"


def resolve_color_spec(
    color_cfg: dict[str, Any] | str | None,
    *,
    video_path: Path | None = None,
    start_s: float = 0.0,
    duration_s: float = 0.0,
    is_hdr: bool = False,
) -> tuple[list[str], dict[str, Any]]:
    """Build FFmpeg video filter list and metadata for white balance + color correction."""
    meta = {"hdr_mode": hdr_mode()} if is_hdr else {}
    if not color_cfg or color_cfg == "none":
        return [], meta
    if isinstance(color_cfg, str):
        if color_cfg not in COLOR_PRESETS:
            raise ValueError(f"Unknown color preset '{color_cfg}'. Available: {', '.join(COLOR_PRESETS)}")
        cfg: dict[str, Any] = dict(COLOR_PRESETS[color_cfg])
    else:
        cfg = {}
        preset = color_cfg.get("preset")
        if preset and preset != "none":
            if preset not in COLOR_PRESETS:
                raise ValueError(f"Unknown color preset '{preset}'. Available: {', '.join(COLOR_PRESETS)}")
            cfg.update(COLOR_PRESETS[preset])
        for k, v in color_cfg.items():
            if k != "preset" and v is not None:
                cfg[k] = v

    avail = ffmpeg_filters()
    filters: list[str] = []
    requirements = {"temperature": "colortemperature", "tint": "colorbalance", "exposure": "exposure",
                    "vibrance": "vibrance", "white_balance": "colorchannelmixer",
                    "brightness": "eq", "contrast": "eq", "saturation": "eq", "gamma": "eq"}
    missing = [k for k, f in requirements.items() if k in cfg and f not in avail]
    if missing:
        meta["unsupported"] = missing
        for key in missing:
            cfg.pop(key)

    wb = cfg.get("white_balance")
    if wb == "auto" and video_path is not None:
        rr, gg, bb = sample_clip_wb_gains(video_path, start_s=start_s, duration_s=duration_s, is_hdr=is_hdr)
        meta["auto_wb_rgb"] = [rr, gg, bb]
        if abs(rr - 1.0) > 0.01 or abs(gg - 1.0) > 0.01 or abs(bb - 1.0) > 0.01:
            filters.append(f"colorchannelmixer=rr={rr:.4f}:gg={gg:.4f}:bb={bb:.4f}")
    elif isinstance(wb, (list, tuple)) and len(wb) == 3:
        rr, gg, bb = (float(wb[0]), float(wb[1]), float(wb[2]))
        meta["wb_rgb"] = [rr, gg, bb]
        filters.append(f"colorchannelmixer=rr={rr:.4f}:gg={gg:.4f}:bb={bb:.4f}")

    temp = cfg.get("temperature")
    if temp is not None and "colortemperature" in avail:
        kelvin = max(2000.0, min(15000.0, float(temp)))
        meta["temperature_k"] = kelvin
        filters.append(f"colortemperature=temperature={kelvin:.0f}:pl=0.7")

    tint = cfg.get("tint")
    if tint is not None and abs(float(tint)) > 0.001 and "colorbalance" in avail:
        tval = max(-0.35, min(0.35, float(tint)))
        meta["tint"] = tval
        # Positive tint = more magenta (less green); negative = greener.
        gm = round(-tval, 3)
        filters.append(f"colorbalance=gm={gm:.3f}:gs={gm * 0.5:.3f}:gh={gm * 0.5:.3f}:pl=true")

    exposure = cfg.get("exposure")
    if exposure is not None and abs(float(exposure)) > 0.001 and "exposure" in avail:
        ev = max(-1.5, min(1.5, float(exposure)))
        meta["exposure_ev"] = ev
        filters.append(f"exposure=exposure={ev:.3f}")

    eq_parts: list[str] = []
    for key, lo, hi, default in (
        ("brightness", -0.3, 0.3, 0.0),
        ("contrast", 0.6, 1.5, 1.0),
        ("saturation", 0.3, 1.6, 1.0),
        ("gamma", 0.6, 1.5, 1.0),
    ):
        val = cfg.get(key)
        if val is not None:
            clamped = max(lo, min(hi, float(val)))
            if abs(clamped - default) > 0.001:
                eq_parts.append(f"{key}={clamped:.3f}")
                meta[key] = clamped
    if eq_parts:
        filters.append("eq=" + ":".join(eq_parts))

    vibrance = cfg.get("vibrance")
    if vibrance is not None and abs(float(vibrance)) > 0.001 and "vibrance" in avail:
        vib = max(-0.5, min(0.5, float(vibrance)))
        meta["vibrance"] = vib
        filters.append(f"vibrance=intensity={vib:.3f}")

    custom = cfg.get("custom_filter")
    if isinstance(custom, str) and custom.strip():
        filters.append(custom.strip())
        meta["custom_filter"] = custom.strip()

    meta["filters"] = filters
    return filters, meta


def measure_loudness(path: Path, start_s: float | None = None, duration_s: float | None = None) -> dict[str, Any]:
    """Measure integrated LUFS and true peak (dBTP) using ffmpeg ebur128."""
    ff = require_cmd("ffmpeg")
    cmd = [ff, "-hide_banner", "-nostats"]
    if start_s is not None and start_s > 0:
        cmd += ["-ss", f"{start_s:.3f}"]
    if duration_s is not None and duration_s > 0:
        cmd += ["-t", f"{duration_s:.3f}"]
    cmd += ["-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]
    failed = {"status": "failed", "integrated_lufs": None, "true_peak_dbtp": None, "lra_lu": None}
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return failed
    if r.returncode or "Summary:" not in r.stderr:
        return failed
    stderr = r.stderr
    # Grab summary section at end of ebur128 output.
    idx = stderr.rfind("Summary:")
    tail = stderr[idx:] if idx != -1 else stderr
    i_m = re.search(r"\bI:\s*(-?\d+(?:\.\d+)?)\s*LUFS", tail)
    tp_m = re.search(r"\bPeak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", tail)
    lra_m = re.search(r"\bLRA:\s*(-?\d+(?:\.\d+)?)\s*LU", tail)
    silence = bool(re.search(r"Peak:\s*-inf\s*dBFS", tail))
    if not i_m or (not tp_m and not silence):
        return failed
    return {
        "status": "silence" if silence else "ok",
        "integrated_lufs": float(i_m.group(1)),
        "true_peak_dbtp": float(tp_m.group(1)) if tp_m else None,
        "lra_lu": float(lra_m.group(1)) if lra_m else None,
    }
