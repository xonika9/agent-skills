#!/usr/bin/env python3
"""Local timestamped transcripts for video and audio files (ffmpeg + GigaAM v4 or Whisper).

Subcommands:
  check   [--engine gigaam|whisper] [--download]                     report dependencies; fetch missing default models
  run     PATH... [--engine gigaam|whisper] [--out DIR] [--lang L] [--force] [--model FILE]
                  [--prompt TEXT | --no-context] [--vad-threshold F | --no-vad]
                  [--stream N] [--channel left|right] [--max-line-len N]
  search  QUERY PATH... [--max N] [--fuzzy] [--context N]

Outputs per source `<stem>.<ext>`: `<stem>.transcript.srt` and `<stem>.transcript.txt`,
next to the source or mirrored under --out. Only stdlib is used.
"""
from __future__ import annotations

import argparse
import difflib
import errno
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

# Extensions picked up when scanning folders; files named explicitly are passed to ffmpeg as-is.
MEDIA_EXT = {
    ".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".m2ts", ".ts", ".mpg", ".mpeg",
    ".wmv", ".flv", ".3gp", ".mp3", ".m4a", ".qta", ".wav", ".flac", ".ogg", ".oga", ".opus",
    ".aac", ".wma", ".aif", ".aiff", ".amr",
}
SRT_SUFFIX = ".transcript.srt"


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
            st = src.stat()
            fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=f".x9-p-{tag}-")
            staged_local = Path(tmp_name)
            with os.fdopen(fd, "wb") as out_f, src.open("rb") as in_f:
                shutil.copyfileobj(in_f, out_f)
                out_f.flush()
                os.fsync(out_f.fileno())
            staged_local.chmod(mode)
            os.utime(staged_local, (st.st_atime, st.st_mtime))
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
TXT_SUFFIX = ".transcript.txt"
ENGINES = {"gigaam": "transcribe-cli", "whisper": "whisper-cli"}
MODELS = {
    "gigaam": (
        "gigaam-v4-e2e-rnnt-Q8_0.gguf",
        "https://huggingface.co/handy-computer/gigaam-v4-e2e-rnnt-gguf/resolve/"
        "442d9ac7b0e71f6db48ad8021600a51bf48509c8/gigaam-v4-e2e-rnnt-Q8_0.gguf",
    ),
    "whisper": (
        "ggml-large-v3-turbo-q8_0.bin",
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q8_0.bin",
    ),
    "vad": (
        "ggml-silero-v6.2.0.bin",
        "https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v6.2.0.bin",
    ),
}
TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{3})")
LANG_RE = re.compile(r"auto-detected language:\s*([a-z]{2,3})")
WORD_RE = re.compile(r"\w+", re.UNICODE)
FUZZY_MIN_LEN = 4
FUZZY_THRESHOLD = 0.75
MIN_TIMEOUT = 900  # seconds per file, raised to 3x the audio length for long recordings


def models_dir() -> Path:
    env = os.environ.get("X9_TRANSCRIPTS_MODELS")
    return Path(env).expanduser() if env else Path.home() / ".cache" / "x9-video-transcripts" / "models"


def engine_cli(engine: str) -> str | None:
    key = "X9_TRANSCRIBE_CLI" if engine == "gigaam" else "X9_WHISPER_CLI"
    return shutil.which(os.environ.get(key) or ENGINES[engine])


# ---------- pure helpers (unit-tested) ----------

def parse_srt(text: str) -> list[tuple[float, float, str]]:
    segs: list[tuple[float, float, str]] = []
    if text and not text.strip():
        raise RecognizerError("malformed SRT: whitespace only")
    for block in re.split(r"\n\s*\n", text.lstrip("\ufeff").replace("\r\n", "\n").strip()):
        if not block:
            continue
        lines = [line.strip() for line in block.splitlines()]
        if lines[0].isdigit():
            lines.pop(0)
        match = TIME_RE.fullmatch(lines[0]) if lines else None
        if not match or len(lines) < 2 or any(TIME_RE.search(line) for line in lines[1:]):
            raise RecognizerError("malformed SRT cue")
        h, m, sec, ms, eh, em, es, ems = map(int, match.groups())
        start = h * 3600 + m * 60 + sec + ms / 1000
        end = eh * 3600 + em * 60 + es + ems / 1000
        if max(m, sec, em, es) >= 60 or end <= start:
            raise RecognizerError("invalid SRT interval")
        segs.append((start, end, " ".join(lines[1:])))
    return segs


def hms(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def segments_to_txt(segments: list[tuple[float, float, str]], source: Path, lang: str, model: str | None = None) -> str:
    lines = [f"# source: {source}", f"# language: {lang}"]
    if model:
        lines.append(f"# model: {model}")
    lines += [f"[{hms(s)}] {t}" for s, _e, t in segments]
    return "\n".join(lines) + "\n"


def _walk(folder: Path, *, transcripts: bool = False):
    """Media or transcript files under folder; hidden entries are skipped and folder symlinks are not followed."""
    for dirpath, dirnames, filenames in os.walk(folder, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            f = Path(dirpath) / name
            matches = name.endswith(TXT_SUFFIX) if transcripts else f.suffix.lower() in MEDIA_EXT
            if not name.startswith(".") and matches and f.is_file():
                yield f


def discover(paths: list[Path]) -> list[tuple[Path, Path]]:
    """Return (source, root) pairs; root is the widest folder argument containing the source."""
    args = [Path(os.path.abspath(p.expanduser())) for p in paths]
    missing = [str(p) for p in args if not p.exists()]
    if missing:
        raise FileNotFoundError(", ".join(missing))
    folders = sorted((p for p in args if p.is_dir()), key=lambda p: len(p.parts))
    sources: list[Path] = []
    for p in args:
        sources += list(_walk(p)) if p.is_dir() else [p]
    found: dict[Path, Path] = {}
    for f in sources:
        root = next((d for d in folders if f.parent == d or d in f.parents), f.parent)
        found.setdefault(f, root)
    return list(found.items())


def output_base(source: Path, root: Path, out: Path | None) -> Path:
    stem = source.name[: -len(source.suffix)] if source.suffix else source.name
    if out is None:
        return source.parent / stem
    return Path(os.path.abspath(out.expanduser())) / source.parent.relative_to(root) / stem


def output_key(base: Path) -> str:
    # macOS and Windows volumes are usually case-insensitive: Clip.MP4 and clip.mov share outputs.
    return str(base).casefold()


def recorded_source(txt: Path) -> Path | None:
    """The source path written into a transcript's header, if any."""
    try:
        with open(txt, encoding="utf-8", errors="replace") as f:
            for _ in range(10):
                line = f.readline()
                if not line or not line.startswith("#"):
                    break
                if line.startswith("# source: "):
                    return Path(line[len("# source: "):].rstrip("\n"))
    except OSError:
        return None
    return None


def pair_state(source: Path, base: Path) -> tuple[str, Path | None]:
    """Use the TXT header for ownership, and both timestamps for completion."""
    srt, txt = (Path(str(base) + suffix) for suffix in (SRT_SUFFIX, TXT_SUFFIX))
    if txt.is_symlink():
        return "unknown", None
    if not txt.exists():
        return ("unknown" if srt.exists() else "missing"), None
    owner = recorded_source(txt)
    if owner is None or not owner.is_absolute():
        return "unknown", None
    if owner.exists():
        if not owner.samefile(source):
            return "foreign", owner
    elif owner.name != source.name or base.parent != source.parent or not srt.exists():
        return "unknown", None
    if srt.is_symlink():
        return "unknown", owner
    # A folder moved with both sidecars can still be read. A missing old source
    # alone does not authorize overwriting an unrelated stale pair.
    if srt.exists() and min(srt.stat().st_mtime_ns, txt.stat().st_mtime_ns) >= source.stat().st_mtime_ns:
        return "current", owner
    return ("stale" if owner.exists() else "unknown"), owner


def normalize(s: str) -> str:
    return s.casefold().replace("ё", "е")


def find_repeated_segments(segs: list[tuple[float, float, str]], min_run: int = 3) -> tuple[str, int] | None:
    """First run of >= min_run consecutive identical non-trivial cues, as (hh:mm:ss, count)."""
    run_key = ""
    run_start = 0.0
    run_count = 0
    for start, _end, body in segs:
        words = WORD_RE.findall(normalize(body))
        key = " ".join(words)
        trivial = len(words) < 2 and len(key) < 8
        if not trivial and key == run_key:
            run_count += 1
        else:
            if run_count >= min_run:
                return hms(run_start), run_count
            if trivial:
                run_key, run_count = "", 0
            else:
                run_key, run_start, run_count = key, start, 1
    if run_count >= min_run:
        return hms(run_start), run_count
    return None


def stem(term: str) -> str:
    """Drop a likely inflectional ending so «загородный» also finds «загородном»."""
    if len(term) >= 6:
        return term[:-2]
    if len(term) == 5:
        return term[:-1]
    return term


def _term_matches(word: str, stemmed: str, text: str, tokens: list[str] | None) -> bool:
    if stemmed in text:
        return True
    if tokens is None or len(word) < FUZZY_MIN_LEN:
        return False
    return any(
        len(tok) >= 3 and difflib.SequenceMatcher(None, word, tok).ratio() >= FUZZY_THRESHOLD
        for tok in tokens
    )


def _line_body(line: str) -> str:
    idx = line.find("] ")
    return line[idx + 2:] if idx != -1 else line


def search_lines(lines: list[str], query: str, fuzzy: bool = False) -> list[int]:
    """Indexes of timestamped lines that contain every query term.

    A phrase split across a segment boundary matches at the first of the two lines,
    unless the next line alone already contains every term.
    """
    words = normalize(query).split()
    terms = [(w, stem(w)) for w in words]
    if not terms:
        return []
    rows = [i for i, l in enumerate(lines) if l.startswith("[")]
    hits: list[int] = []
    for k, i in enumerate(rows):
        cur = normalize(_line_body(lines[i]))
        nxt = normalize(_line_body(lines[rows[k + 1]])) if k + 1 < len(rows) else ""
        cur_tokens = WORD_RE.findall(cur) if fuzzy else None
        nxt_tokens = WORD_RE.findall(nxt) if fuzzy else None
        pair_text = cur + " " + nxt
        pair_tokens = (cur_tokens + nxt_tokens) if (cur_tokens is not None and nxt_tokens is not None) else None
        if all(_term_matches(w, st, cur, cur_tokens) for w, st in terms) or (
            all(_term_matches(w, st, pair_text, pair_tokens) for w, st in terms)
            and not all(_term_matches(w, st, nxt, nxt_tokens) for w, st in terms)
        ):
            hits.append(i)
    return hits


# ---------- side-effecting commands ----------

def check(download: bool, engine: str) -> int:
    report: dict = {"ffmpeg": shutil.which("ffmpeg"), "ffprobe": shutil.which("ffprobe"),
                    "engine": engine, f"{engine}_cli": engine_cli(engine), "models_dir": str(models_dir())}
    for key in (engine, "vad"):
        name, url = MODELS[key]
        path = models_dir() / name
        if not path.exists() and download:
            try:
                fetch(url, path)
            except Exception as e:  # report instead of a traceback
                report[f"{key}_download_error"] = str(e)
        report[f"{key}_model"] = str(path) if path.exists() else None
    missing = [k for k in ("ffmpeg", "ffprobe", f"{engine}_cli", f"{engine}_model", "vad_model") if report[k] is None]
    report["status"] = "ok" if not missing else "missing"
    report["missing"] = missing
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if not missing else 2


def fetch(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}", file=sys.stderr)
    temporary = tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".x9-model-", suffix=".part", delete=False)
    part = Path(temporary.name)
    try:
        with temporary as f, urllib.request.urlopen(url, timeout=60) as r:
            expected = int(r.headers.get("Content-Length") or 0)
            shutil.copyfileobj(r, f, length=1 << 20)
        if not part.stat().st_size or (expected and part.stat().st_size != expected):
            raise RuntimeError(f"incomplete download: {url}")
        os.replace(part, dest)
    finally:
        part.unlink(missing_ok=True)


def duration(path: Path) -> float:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120,
        )
        return float(r.stdout.strip())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0.0


def audio_channels(path: Path, stream: int | None) -> int | None:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", f"a:{stream if stream is not None else 0}",
             "-show_entries", "stream=channels", "-of", "default=nw=1:nk=1", str(path)],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120,
        )
        first = (r.stdout.strip().splitlines() or [""])[0].strip()
        return int(first)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


class RecognizerError(RuntimeError):
    """A recognizer failure; the same message on consecutive files aborts the batch."""


def _last_line(text: str, fallback: str) -> str:
    return (text.strip().splitlines() or [fallback])[-1]


def gigaam_srt(cli, model, wav, vad, threshold, line_len, timeout):
    def recognize(weights, *flags):
        try:
            result = subprocess.run([cli, "-m", str(weights), *flags, str(wav)],
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RecognizerError(f"transcribe-cli: no result after {timeout:.0f}s")
        if result.returncode or "run: ok" not in result.stdout.splitlines():
            raise RecognizerError("transcribe-cli: " + _last_line(result.stderr, "recognition failed"))
        return result.stdout

    speech = None
    if vad:
        flags = [] if threshold is None else ["--vad-threshold", f"{threshold:g}"]
        report = recognize(vad, *flags)
        count = re.search(r"^speech segments: (\d+)$", report, re.M)
        speech = [(float(a), float(b)) for a, b in re.findall(r" t0=([\d.]+) t1=([\d.]+)", report)]
        if not count or int(count[1]) != len(speech):
            raise RecognizerError("transcribe-cli: invalid Silero segment output")
        if not speech:
            return ""
    return token_subtitles(recognize(model, "--timestamps", "token"), speech, line_len or 84)


def token_subtitles(report: str, speech: list[tuple[float, float]] | None, limit: int) -> str:
    """Group timed SentencePiece tokens on the original timeline, even across long pauses."""
    count = re.search(r"^tokens: (\d+)$", report, re.M)
    tokens = re.findall(r"^ +\[ *([\d.]+) -> *([\d.]+)\] p=\S+ (.*)$", report, re.M)
    if not count or int(count[1]) != len(tokens) or (not tokens and re.search(r"^text: \S", report, re.M)):
        raise RecognizerError("transcribe-cli: missing or incomplete token timestamps")
    words = []
    for t0, t1, piece in tokens:
        start, end = float(t0), float(t1)
        if end < start or (words and start < words[-1][0]):
            raise RecognizerError("transcribe-cli: invalid token times")
        if not words or piece.startswith("▁"):
            words.append((start, end, piece.lstrip("▁")))
        else:
            first, _, previous = words[-1]
            words[-1] = (first, end, previous + piece)

    cues = []
    region = 0
    for start, end, word in words:
        if not word:
            continue
        # Allow for VAD boundary jitter without clipping the waveform or shifting timestamps.
        if speech is not None:
            while region < len(speech) and speech[region][1] + 0.25 < start:
                region += 1
            if region == len(speech) or speech[region][0] > end + 0.25:
                continue
        if cues:
            first, last, text = cues[-1]
            if (start - last < 0.7 and end - first <= 6 and len(text) + 1 + len(word) <= limit
                    and not text.endswith((".", "!", "?", "…"))):
                cues[-1] = (first, end, f"{text} {word}")
                continue
        cues.append((start, end, word))

    def stamp(seconds):
        ms = round(seconds * 1000)
        return f"{hms(ms // 1000)},{ms % 1000:03d}"

    return "".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n"
                   for i, (a, b, text) in enumerate(cues, 1))


def transcribe_one(
    source: Path,
    base: Path,
    lang: str,
    model: Path,
    vad: Path | None,
    cli: str,
    seconds: float,
    *,
    engine: str,
    prompt: str | None = None,
    no_context: bool = False,
    vad_threshold: float | None = None,
    stream: int | None = None,
    channel: str | None = None,
    max_line_len: int | None = None,
    force: bool = False,
) -> tuple[int, tuple[str, int] | None]:
    """Publish each output atomically; an incomplete pair stays stale for a rerun."""
    if channel and stream is None:
        stream = 0
    if channel == "right":
        channels = audio_channels(source, stream)
        if channels is not None and channels < 2:
            raise RuntimeError("ffmpeg: --channel right requires at least 2 audio channels")
    source_state = source.stat()
    timeout = max(MIN_TIMEOUT, 3 * seconds)
    with tempfile.TemporaryDirectory(prefix="x9-transcripts-") as tmp:
        wav = Path(tmp) / "audio.wav"
        ff = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source)]
        if stream is not None:
            ff += ["-map", f"0:a:{stream}"]
        ff += ["-vn", "-ar", "16000"]
        if channel == "left":
            ff += ["-af", "pan=mono|c0=c0"]
        elif channel == "right":
            ff += ["-af", "pan=mono|c0=c1"]
        else:
            ff += ["-ac", "1"]
        ff += ["-c:a", "pcm_s16le", str(wav)]
        try:
            r = subprocess.run(ff, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"ffmpeg: no result after {timeout:.0f}s")
        if r.returncode != 0 or not wav.exists():
            raise RuntimeError("ffmpeg: " + _last_line(r.stderr, "no audio stream"))
        if engine == "gigaam":
            srt_text = gigaam_srt(cli, model, wav, vad, vad_threshold, max_line_len, timeout)
        else:
            cmd = [cli, "-m", str(model), "-l", lang]
            if vad is not None:
                cmd += ["--vad", "-vm", str(vad)]
                if vad_threshold is not None:
                    cmd += ["-vt", f"{vad_threshold:g}"]
            if prompt:
                cmd += ["--prompt", prompt, "--carry-initial-prompt"]
            if no_context:
                cmd += ["-mc", "0"]
            if max_line_len is not None:
                cmd += ["-ml", str(max_line_len), "-sow"]
            cmd += ["-f", str(wav), "-osrt", "-of", str(Path(tmp) / "out")]
            try:
                r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                raise RecognizerError(f"whisper-cli: no result after {timeout:.0f}s")
            produced = Path(tmp) / "out.srt"
            if r.returncode != 0 or not produced.exists():
                raise RecognizerError("whisper-cli: " + _last_line(r.stderr, "no output"))
            detected = LANG_RE.search(r.stderr or "")
            if detected:
                lang = detected.group(1)
            srt_text = produced.read_text(encoding="utf-8-sig")
        segs = parse_srt(srt_text)
        srt, txt = Path(str(base) + SRT_SUFFIX), Path(str(base) + TXT_SUFFIX)
        staged: list[tuple[Path, Path]] = []
        try:
            for dest, content in (
                (srt, srt_text),
                (txt, segments_to_txt(segs, source, lang, model=model.name)),
            ):
                # Keep the exclusive handle: reopening a predictable .part could follow a user-owned link.
                # A bounded prefix also keeps valid long destination names publishable.
                temporary = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent,
                                                        prefix=".x9-transcript-", suffix=".part", delete=False)
                part = Path(temporary.name)
                staged.append((part, dest))
                with temporary:
                    temporary.write(content)

            # Freshness is the completion marker. Make the new SRT stale before it can
            # replace an old one; only promote it after TXT is published too. A failed
            # second rename or interrupted process therefore cannot make a mixed pair current.
            current_state = source.stat()
            if any(getattr(current_state, field) != getattr(source_state, field)
                   for field in ("st_dev", "st_ino", "st_size", "st_mtime_ns")):
                raise RuntimeError("source changed during transcription; retry after it stops changing")
            source_mtime = source_state.st_mtime
            srt_part = staged[0][0]
            os.utime(srt_part, (source_mtime - 2, source_mtime - 2))
            if srt_part.stat().st_mtime >= source_mtime:
                raise RuntimeError("cannot mark incomplete transcript publication as stale")
            state, _owner = pair_state(source, base)
            if state == "foreign" or (state in ("current", "unknown") and not force):
                raise RuntimeError("output ownership or freshness changed during transcription")
            # Publish the ownership header first for a new pair so an interruption
            # never leaves an unidentifiable lone SRT.
            if not os.path.lexists(srt):
                staged.reverse()
            for part, dest in staged:
                if state == "missing":
                    publish_exclusive(part, dest)
                else:
                    os.replace(part, dest)
            os.utime(srt, None, follow_symlinks=False)
        finally:
            for part, _dest in staged:
                part.unlink(missing_ok=True)
        return len(segs), find_repeated_segments(segs)


def run(
    paths: list[Path],
    out: Path | None,
    lang: str,
    force: bool,
    model: Path | None,
    *,
    engine: str,
    prompt: str | None = None,
    no_context: bool = False,
    vad_threshold: float | None = None,
    no_vad: bool = False,
    stream: int | None = None,
    channel: str | None = None,
    max_line_len: int | None = None,
) -> int:
    cli = engine_cli(engine)
    model = model.expanduser() if model is not None else models_dir() / MODELS[engine][0]
    vad = None if no_vad else models_dir() / MODELS["vad"][0]
    checks = [
        ("ffmpeg", shutil.which("ffmpeg")),
        ("ffprobe", shutil.which("ffprobe")),
        (ENGINES[engine], cli),
        (f"model {model}", model.exists()),
    ]
    if vad is not None:
        checks.append((f"vad model {vad}", vad.exists()))
    problems = [n for n, ok in checks if not ok]
    if problems:
        print(json.dumps({"status": "setup_required", "missing": problems}, ensure_ascii=False))
        return 2
    try:
        items = discover(paths)
    except FileNotFoundError as e:
        print(json.dumps({"status": "failed", "error": f"not found: {e}"}, ensure_ascii=False))
        return 2
    if not items:
        print(json.dumps({"status": "no_media", "error": "no audio or video files found"}, ensure_ascii=False))
        return 2
    source_paths = {output_key(source.resolve()): source for source, _root in items}
    source_inodes: dict[tuple[int, int], Path] = {}
    for source, _root in items:
        source_stat = source.stat()
        source_inodes[(source_stat.st_dev, source_stat.st_ino)] = source
    planned: dict[str, Path] = {}
    summary: dict = {"files": len(items), "done": 0, "skipped": 0, "failed": [], "collisions": [],
                     "no_speech": [], "repeated_segments": [], "audio_seconds": 0.0}
    started = time.time()
    batch_wall = 0.0
    last_recognizer_error = None
    for n, (source, root) in enumerate(items, 1):
        previous_recognizer_error, last_recognizer_error = last_recognizer_error, None
        base = output_base(source, root, out)
        label = f"[{n}/{len(items)}] {source}"
        key = output_key(base)
        destinations = [Path(str(base) + suffix) for suffix in (SRT_SUFFIX, TXT_SUFFIX)]
        overwritten_source = None
        try:
            for dest in destinations:
                overwritten_source = source_paths.get(output_key(dest.resolve()))
                if overwritten_source is None:
                    try:
                        dest_stat = dest.stat()
                    except FileNotFoundError:
                        continue
                    overwritten_source = source_inodes.get((dest_stat.st_dev, dest_stat.st_ino))
                if overwritten_source is not None:
                    break
        except (OSError, RuntimeError) as e:
            summary["failed"].append({"file": str(source), "error": f"cannot check output safety: {e}"})
            print(f"{label}: FAILED cannot check output safety", file=sys.stderr)
            continue
        if overwritten_source is not None:
            summary["collisions"].append({"file": str(source), "same_output_as": str(overwritten_source),
                                          "error": "output would overwrite an input source"})
            print(f"{label}: output would overwrite source {overwritten_source}", file=sys.stderr)
            continue
        if key in planned:
            summary["collisions"].append({"file": str(source), "same_output_as": str(planned[key])})
            print(f"{label}: output name collides with {planned[key]}", file=sys.stderr)
            continue
        planned[key] = source
        state, owner = pair_state(source, base)
        if state == "foreign" or (state == "unknown" and not force):
            reason = (f"existing transcript belongs to {owner}" if state == "foreign"
                      else "unknown transcript owner: choose a free --out or explicitly authorize --force")
            summary["collisions"].append({"file": str(source), "same_output_as": str(owner or base),
                                          "error": reason})
            print(f"{label}: {reason}", file=sys.stderr)
            continue
        if state == "current" and not force:
            summary["skipped"] += 1
            print(f"{label}: up to date", file=sys.stderr)
            continue
        try:
            base.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            summary["failed"].append({"file": str(source), "error": f"cannot create output folder: {e}"})
            print(f"{label}: FAILED cannot create output folder", file=sys.stderr)
            continue
        if not os.access(base.parent, os.W_OK):
            summary["failed"].append({"file": str(source), "error": f"output folder is not writable: {base.parent}"})
            print(f"{label}: FAILED output folder is not writable", file=sys.stderr)
            continue
        secs = duration(source)
        eta_note = ""
        if len(items) > 1 and summary["done"] > 0 and batch_wall > 0:
            remaining = len(items) - n + 1
            eta_secs = (batch_wall / summary["done"]) * remaining
            rate = summary["audio_seconds"] / batch_wall
            speed = f", ~{rate:.1f}x" if rate >= 0.1 else ""
            eta_note = f" (ETA ~{hms(eta_secs)}{speed})"
        print(f"{label}: transcribing {hms(secs)} of audio{eta_note}", file=sys.stderr)
        t0 = time.time()
        try:
            segments, repeated = transcribe_one(
                source, base, lang, model, vad, cli, secs,  # type: ignore[arg-type]
                engine=engine, prompt=prompt,
                no_context=no_context,
                vad_threshold=vad_threshold,
                stream=stream,
                channel=channel,
                max_line_len=max_line_len,
                force=force,
            )
        except RecognizerError as e:
            summary["failed"].append({"file": str(source), "error": str(e)})
            print(f"{label}: FAILED {e}", file=sys.stderr)
            if str(e) == previous_recognizer_error:
                summary["status"] = "aborted"
                summary["not_attempted"] = [str(s) for s, _r in items[n:]]
                summary["error"] = "the same recognizer error repeated on consecutive files"
                break
            last_recognizer_error = str(e)
            continue
        except Exception as e:  # report and continue with the batch
            summary["failed"].append({"file": str(source), "error": str(e)})
            print(f"{label}: FAILED {e}", file=sys.stderr)
            continue
        elapsed_one = time.time() - t0
        batch_wall += elapsed_one
        last_recognizer_error = None
        summary["done"] += 1
        summary["audio_seconds"] += secs
        if segments == 0:
            summary["no_speech"].append(str(source))
        repeat_note = ""
        if repeated is not None:
            at, count = repeated
            summary["repeated_segments"].append({"file": str(source), "at": at, "count": count})
            repeat_note = f", repeated x{count} at {at}"
        print(f"{label}: done ({hms(secs)} audio in {elapsed_one:.0f}s, {segments} segments{repeat_note})", file=sys.stderr)
    summary["elapsed_seconds"] = round(time.time() - started, 1)
    summary["audio_seconds"] = round(summary["audio_seconds"], 1)
    if "status" not in summary:
        summary["status"] = "ok" if not (summary["failed"] or summary["collisions"]) else "partial"
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if summary["status"] == "ok" else 1


def search(query: str, paths: list[Path], limit: int, *, fuzzy: bool = False, context: int = 0) -> int:
    files: dict[Path, Path] = {}
    uncurrent_media: set[Path] = set()
    stale: set[Path] = set()
    for p in paths:
        p = Path(os.path.abspath(p.expanduser()))
        if not p.exists():
            print(f"not found: {p}")
            return 2
        if p.name.endswith(TXT_SUFFIX) and p.is_file():
            files.setdefault(p.resolve(), p)
            continue
        folder = p.is_dir()
        candidates = set()
        usable = set()
        for src in _walk(p) if folder else [p]:
            base = output_base(src, src.parent, None)
            txt = Path(str(base) + TXT_SUFFIX)
            candidates.add(txt)
            state, _owner = pair_state(src, base)
            if state != "current":
                uncurrent_media.add(src.resolve())
            if state == "stale":
                stale.add(txt.resolve())
            if state in ("current", "stale"):
                usable.add(txt)
            elif not folder:
                print(f"no owned transcript for {p} ({state}); pass its {TXT_SUFFIX} file directly")
        for txt in sorted(_walk(p, transcripts=True)) if folder else usable:
            if txt not in candidates or txt in usable:
                files.setdefault(txt.resolve(), txt)
    if not files:
        print("no transcripts found; run the run command first")
        return 2

    def _print_uncurrent_note() -> None:
        if uncurrent_media:
            n = len(uncurrent_media)
            if n == 1:
                print("note: 1 media file has no current transcript beside it")
            else:
                print(f"note: {n} media files have no current transcript beside them")

    shown = 0
    printed_blocks = 0
    for f in files.values():
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        rec = recorded_source(f)
        src = str(rec) if rec and rec.exists() else str(f)  # a moved source is reported by its transcript
        hits = search_lines(lines, query, fuzzy=fuzzy)
        if not hits:
            continue
        if f.resolve() in stale:
            print(f"note: stale or incomplete transcript {f}")
        if context <= 0:
            for i in hits:
                if shown >= limit:
                    print("... more matches; raise --max to see them")
                    _print_uncurrent_note()
                    return 0
                print(f"{src}\t{lines[i]}")
                shown += 1
            continue
        rows = [idx for idx, l in enumerate(lines) if l.startswith("[")]
        pos = {idx: k for k, idx in enumerate(rows)}
        spans: list[list[int]] = []
        truncated = False
        for i in hits:
            if shown >= limit:
                truncated = True
                break
            k = pos[i]
            lo, hi = max(0, k - context), min(len(rows) - 1, k + context)
            if spans and lo <= spans[-1][1] + 1:
                spans[-1][1] = max(spans[-1][1], hi)
            else:
                spans.append([lo, hi])
            shown += 1
        for lo, hi in spans:
            if printed_blocks > 0:
                print("--")
            for k in range(lo, hi + 1):
                print(f"{src}\t{lines[rows[k]]}")
            printed_blocks += 1
        if truncated:
            print("... more matches; raise --max to see them")
            _print_uncurrent_note()
            return 0
    if not shown:
        print(f"no matches in {len(files)} transcripts")
    _print_uncurrent_note()
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--engine", choices=ENGINES, default="gigaam")
    c.add_argument("--download", action="store_true", help="download missing default models")
    r = sub.add_parser("run")
    r.add_argument("paths", nargs="+", type=Path)
    r.add_argument("--out", type=Path, help="mirror outputs under this directory instead of next to sources")
    r.add_argument("--engine", choices=ENGINES, help="default GigaAM v4 for Russian and English")
    r.add_argument("--lang", type=str.lower, help="ru/en for GigaAM, auto or another language selects Whisper")
    r.add_argument("--force", action="store_true", help="re-transcribe even when outputs are current")
    r.add_argument("--model", type=Path, help="GigaAM v4 GGUF or Whisper ggml .bin")
    prompt_group = r.add_mutually_exclusive_group()
    prompt_group.add_argument("--prompt", help="short vocabulary or proper-name hint for whisper-cli")
    prompt_group.add_argument("--no-context", action="store_true", help="disable cross-segment text context (whisper-cli -mc 0)")
    vad_group = r.add_mutually_exclusive_group()
    vad_group.add_argument("--vad-threshold", type=float, help="Silero VAD speech threshold 0..1 (default 0.50)")
    vad_group.add_argument("--no-vad", action="store_true", help="disable Silero VAD")
    r.add_argument("--stream", type=int, help="0-based audio stream index to extract (ffmpeg -map 0:a:N)")
    r.add_argument("--channel", choices=("left", "right"), help="extract one stereo channel (default audio stream 0)")
    r.add_argument("--max-line-len", type=int, help="target maximum subtitle length in characters")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("paths", nargs="+", type=Path)
    s.add_argument("--max", type=int, default=50)
    s.add_argument("--fuzzy", action="store_true", help="match approximate word spellings via SequenceMatcher")
    s.add_argument("--context", "-C", type=int, default=0, help="neighboring timestamped lines around each hit")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check(a.download, a.engine)
    if a.cmd == "run":
        if a.vad_threshold is not None and not (0.0 <= a.vad_threshold <= 1.0):
            ap.error("--vad-threshold must be between 0 and 1")
        if a.stream is not None and a.stream < 0:
            ap.error("--stream must be >= 0")
        if a.max_line_len is not None and a.max_line_len <= 0:
            ap.error("--max-line-len must be > 0")
        prompt = a.prompt.strip() if a.prompt else None
        gguf = a.model is not None and a.model.suffix.lower() == ".gguf"
        needs_whisper = a.lang not in (None, "ru", "en") or prompt or a.no_context
        engine = a.engine or ("whisper" if needs_whisper or (a.model and not gguf) else "gigaam")
        if engine == "gigaam" and (needs_whisper or (a.model and not gguf)):
            ap.error("GigaAM requires a v4 GGUF, ru/en or no --lang, and no --prompt or --no-context")
        if engine == "whisper" and gguf:
            ap.error("Whisper options require a ggml model, not GGUF")
        lang = a.lang or ("ru/en" if engine == "gigaam" else "auto")
        return run(
            a.paths, a.out, lang, a.force, a.model, engine=engine,
            prompt=prompt,
            no_context=a.no_context,
            vad_threshold=a.vad_threshold,
            no_vad=a.no_vad,
            stream=a.stream,
            channel=a.channel,
            max_line_len=a.max_line_len,
        )
    if a.context < 0:
        ap.error("--context must be >= 0")
    return search(a.query, a.paths, a.max, fuzzy=a.fuzzy, context=a.context)


if __name__ == "__main__":
    sys.exit(main())
