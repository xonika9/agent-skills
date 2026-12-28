#!/usr/bin/env python3
"""Generate one or more images with Codex's built-in image tool and verify each PNG.

Runs `codex exec` turns (one image per call, or a parallel batch via --batch).
By default Codex receives a brief and shapes the prompt with its own imagegen
skill; with --verbatim it passes the given prompt to the image tool unchanged.
Image validity is decided by the file, not by Codex's reply: the PNG signature,
chunk checksums, and raster layout are verified on disk. When Codex generated an
image but did not save it, the newest PNG from that thread's generated_images
folder is recovered instead of generating again.

Prints one JSON object. Exit code 0 only when status is "ok"; a verified PNG
without its final prompt is "incomplete" and remains available at --out.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass
import errno
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from pathlib import Path
from urllib.parse import unquote, urlsplit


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

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
NETWORK_ERROR = re.compile(r"error sending request|network error|stream disconnected", re.I)
FINAL_PROMPT = re.compile(r"FINAL_PROMPT:\s*(.+)", re.S)
# A network that drops connections silent for ~30 s makes the image tool fail
# only after several reconnects; transient faults usually fail within seconds.
IDLE_CUT_AFTER = 150.0
# Only the image tool's own failures count from stderr: other Codex connections
# (MCP servers, analytics) log "error sending request" during the same outages.
IMAGE_TOOL_ERROR = re.compile(r"image generation failed:[^\n]*")
# The image tool cannot use a SOCKS proxy, so only an HTTP proxy is accepted.
PROXY_ENV = "X9_CODEX_IMAGE_PROXY"
DEFAULT_PARALLEL = 3
JOB_KEYS = frozenset({
    "out",
    "brief",
    "brief_file",
    "images",
    "root",
    "verbatim",
    "overwrite",
    "effort",
    "timeout",
    "log_dir",
})

BRIEF_TASK = """Use your imagegen skill with the built-in image generation tool to create the image described in the brief between the markers.
Save the final image as a PNG at {out}. Do not edit any other file.
Do not use the CLI or API fallback and never draw the image another way. If the built-in tool fails, reply FAILED=<exact error>.
End your reply with a line FINAL_PROMPT: followed by the prompt of the saved image.
<<<BRIEF
{text}
BRIEF>>>
"""

VERBATIM_TASK = """Call your built-in image generation tool exactly once with the prompt between the markers, verbatim.
Save the final image as a PNG at {out}. Do not edit any other file.
If the tool fails, reply FAILED=<exact error> and do nothing else; never draw the image another way.
<<<PROMPT
{text}
PROMPT>>>
"""


@dataclass(frozen=True)
class JobSpec:
    out: Path
    root: Path
    log_dir: Path
    text: str
    images: tuple[Path, ...]
    verbatim: bool
    overwrite: bool
    effort: str
    timeout: float


class BatchCoordinator:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.stop_signal: str | None = None
        self.active: set[subprocess.Popen] = set()


@dataclass(frozen=True)
class PngInfo:
    width: int
    height: int
    has_alpha: bool
    fully_opaque: bool | None
    transparent_ratio: float | None


def _count_transparent_pixels(
    raw: bytes,
    width: int,
    height: int,
    color: int,
    channels: int,
    trns: bytes | None,
) -> int:
    """Unfilter an 8-bit non-interlaced PNG and count pixels with alpha < 255."""
    bpp = channels
    stride = width * bpp
    prev = bytearray(stride)
    transparent = 0
    pos = 0

    t_indices = frozenset(i for i, a in enumerate(trns) if a < 255) if color == 3 and trns else frozenset()
    gray_key = trns[1] if color == 0 and trns and len(trns) == 2 and trns[0] == 0 else None
    rgb_key = (
        bytes((trns[1], trns[3], trns[5]))
        if color == 2 and trns and len(trns) == 6 and trns[0] == 0 and trns[2] == 0 and trns[4] == 0
        else None
    )

    for _ in range(height):
        filt = raw[pos]
        pos += 1
        row = bytearray(raw[pos:pos + stride])
        pos += stride
        if filt == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(bpp):
                row[i] = (row[i] + (prev[i] >> 1)) & 0xFF
            for i in range(bpp, stride):
                row[i] = (row[i] + ((row[i - bpp] + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(bpp):
                row[i] = (row[i] + prev[i]) & 0xFF
            for i in range(bpp, stride):
                a = row[i - bpp]
                b = prev[i]
                c = prev[i - bpp]
                p = a + b - c
                pa = abs(p - a)
                pb = abs(p - b)
                pc = abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF

        if color == 6:
            transparent += width - row[3::4].count(255)
        elif color == 4:
            transparent += width - row[1::2].count(255)
        elif color == 3:
            for idx in t_indices:
                transparent += row.count(idx)
        elif color == 0 and gray_key is not None:
            transparent += row.count(gray_key)
        elif color == 2 and rgb_key is not None:
            for i in range(0, stride, 3):
                if row[i:i + 3] == rgb_key:
                    transparent += 1
        prev = row
    return transparent


def png_info(path: Path | bytes) -> PngInfo | None:
    """Validate PNG chunks, checksums and raster layout without another dependency."""
    try:
        data = path if isinstance(path, bytes) else path.read_bytes()
        if data[:8] != PNG_SIGNATURE:
            return None
        offset, header, compressed, palette, trns, ended = 8, None, bytearray(), False, None, False
        while offset < len(data):
            if offset + 12 > len(data):
                return None
            size = struct.unpack(">I", data[offset:offset + 4])[0]
            kind = data[offset + 4:offset + 8]
            end = offset + 12 + size
            if end > len(data):
                return None
            content = data[offset + 8:end - 4]
            if zlib.crc32(kind + content) != struct.unpack(">I", data[end - 4:end])[0]:
                return None
            if header is None and kind != b"IHDR":
                return None
            if kind == b"IHDR":
                if header is not None or size != 13:
                    return None
                header = struct.unpack(">IIBBBBB", content)
            elif kind == b"PLTE":
                if not size or size % 3 or size > 768:
                    return None
                palette = True
            elif kind == b"tRNS":
                trns = content
            elif kind == b"IDAT":
                compressed.extend(content)
            elif kind == b"IEND":
                if size or end != len(data):
                    return None
                ended = True
                break
            offset = end
        if not header or not compressed or not ended:
            return None
        width, height, depth, color, compression, filtering, interlace = header
        depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
                  4: (8, 16), 6: (8, 16)}
        if (not width or not height or depth not in depths.get(color, ()) or compression
                or filtering or interlace not in (0, 1) or (color == 3 and not palette)):
            return None
        decoder = zlib.decompressobj()
        raw = decoder.decompress(bytes(compressed)) + decoder.flush()
        if not decoder.eof or decoder.unused_data:
            return None
        channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
        passes = ((0, 0, 1, 1),) if interlace == 0 else (
            (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
            (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
        position = 0
        for x, y, dx, dy in passes:
            columns = max(0, (width - x + dx - 1) // dx)
            rows = max(0, (height - y + dy - 1) // dy)
            if not columns or not rows:
                continue
            row_size = (columns * channels * depth + 7) // 8 + 1
            for _ in range(rows):
                if position + row_size > len(raw) or raw[position] > 4:
                    return None
                position += row_size
        if position != len(raw):
            return None
        has_alpha = color in (4, 6) or (trns is not None and color in (0, 2, 3))
        if not has_alpha:
            fully_opaque: bool | None = True
            transparent_ratio: float | None = 0.0
        elif depth == 8 and interlace == 0:
            transparent = _count_transparent_pixels(raw, width, height, color, channels, trns)
            fully_opaque = transparent == 0
            transparent_ratio = round(transparent / (width * height), 4)
        else:
            fully_opaque = None
            transparent_ratio = None
        return PngInfo(width, height, has_alpha, fully_opaque, transparent_ratio)
    except (OSError, struct.error, zlib.error):
        return None


def parse_events(jsonl: str) -> tuple[str | None, list[str], list[str]]:
    thread_id, messages, errors = None, [], []
    for line in jsonl.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "thread.started":
            thread_id = event.get("thread_id")
        elif kind == "item.completed":
            item = event.get("item") or {}
            if item.get("type") == "agent_message" and item.get("text"):
                messages.append(item["text"])
            elif item.get("type") == "error" and item.get("message"):
                errors.append(item["message"])
        elif kind in ("error", "turn.failed"):
            detail = event.get("message") or (event.get("error") or {}).get("message")
            errors.append(str(detail or event))
    return thread_id, messages, errors


def classify(text: str) -> str:
    """Return the status for a run that produced no image."""
    return "network_error" if NETWORK_ERROR.search(text) else "failed"


def redact(text: str) -> str:
    """Sanitize echoed proxy settings before persisting logs or returning diagnostics."""
    proxy = os.environ.get(PROXY_ENV, "").strip()
    if "://" in proxy and "@" in proxy:
        credentials = proxy.split("://", 1)[1].rsplit("@", 1)[0]
        if credentials:
            text = text.replace(credentials + "@", "").replace(credentials, "[redacted]")
            for part in credentials.split(":", 1):
                # Isolated credentials may also appear in transport diagnostics.
                for value in {part, unquote(part)}:
                    if len(value) >= 4:
                        text = re.sub(r"(?<![\w-])" + re.escape(value) + r"(?![\w-])", "[redacted]", text)
    text = re.sub(r"(://)[^/\s\"'<>]*@", r"\1", text)
    return re.sub(r"([?&](?:access_token|token|api_key|password|signature)=)[^&\s\"'<>]+",
                  r"\1[redacted]", text, flags=re.I)


def safe_json(value: object) -> str:
    # Scrub string values before serialization so credentials such as "true"
    # cannot corrupt JSON booleans or field names.
    def clean(obj: object) -> object:
        if isinstance(obj, str):
            return redact(obj)
        if isinstance(obj, list):
            return [clean(item) for item in obj]
        if isinstance(obj, dict):
            return {k: clean(v) for k, v in obj.items()}
        return obj
    return json.dumps(clean(value), ensure_ascii=False)


def safe_event(line: str) -> str:
    try:
        return safe_json(json.loads(line))
    except json.JSONDecodeError:
        return redact(line)


def proxy_problem(url: str) -> str | None:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        return f"invalid proxy URL: {error}"
    if parts.scheme != "http" or not parts.hostname or not port:
        return "expected http://host:port"
    try:
        socket.create_connection((parts.hostname, port), timeout=5).close()
    except OSError as error:
        return f"not reachable ({error})"
    return None


STOP_SIGNALS = [getattr(signal, name) for name in ("SIGTERM", "SIGINT", "SIGHUP") if hasattr(signal, name)]


def stop_group(proc: subprocess.Popen) -> None:
    """Stop Codex with everything it started; the npm `codex` wrapper cannot forward SIGKILL."""
    if not hasattr(os, "killpg"):
        proc.kill()
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=10)
        except (ProcessLookupError, PermissionError, subprocess.TimeoutExpired):
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # whatever ignored SIGTERM or outlived the leader
        except (ProcessLookupError, PermissionError):
            pass
    proc.wait()


def generated_png(root: Path, thread_id: str | None, started: float) -> tuple[Path | None, bytes | None, PngInfo | None]:
    """Only the current thread's newest intact tool output is eligible for recovery."""
    if not thread_id or not re.fullmatch(r"[\w-]+", thread_id):
        return None, None, None
    folder = root / thread_id
    fresh = []
    if not folder.is_symlink():
        for candidate in folder.glob("*.png"):
            try:
                stamp = candidate.stat().st_mtime_ns
                if candidate.is_file() and not candidate.is_symlink() and stamp >= (started - 1) * 1e9:
                    fresh.append((stamp, candidate))
            except OSError:
                continue
    for _, candidate in sorted(fresh, reverse=True):
        try:
            data = candidate.read_bytes()
        except OSError:
            continue
        if info := png_info(data):
            return candidate, data, info
    return None, None, None


def is_supported_image(path: Path) -> bool:
    """Check magic bytes for PNG, JPEG, WebP, or GIF."""
    try:
        with path.open("rb") as fh:
            head = fh.read(12)
    except OSError:
        return False
    return (
        head.startswith(PNG_SIGNATURE)
        or head.startswith(b"\xff\xd8\xff")
        or (len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP")
        or head.startswith((b"GIF87a", b"GIF89a"))
    )


def check_codex_login(codex_bin: str) -> tuple[str | None, str | None]:
    """Run `codex login status` before spawning any image generation turn."""
    try:
        proc = subprocess.run(
            [codex_bin, "login", "status"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except FileNotFoundError:
        return "failed", f"codex executable not found: {codex_bin}"
    except OSError as error:
        return "failed", f"cannot start codex executable {codex_bin}: {error}"
    except subprocess.TimeoutExpired:
        return "failed", "codex login status timed out"
    if proc.returncode != 0:
        return "not_logged_in", "Not logged in with ChatGPT or login status unavailable"
    detail = "\n".join((proc.stdout, proc.stderr)).strip()
    if not re.fullmatch(r"Logged in (?:using|with) ChatGPT", detail, re.I):
        return "not_logged_in", "ChatGPT login required; API-key or ambiguous authentication is unsupported"
    return None, None


def resolve_proxy() -> tuple[dict[str, str] | None, str | None, str | None]:
    proxy = os.environ.get(PROXY_ENV, "").strip()
    if not proxy:
        return None, None, None
    problem = proxy_problem(proxy)
    shown = redact(proxy)
    if problem:
        return None, shown, f"{PROXY_ENV}={shown}: {problem}"
    return dict(os.environ, HTTPS_PROXY=proxy, HTTP_PROXY=proxy), shown, None


def validate_job(
    *,
    out_raw: Path,
    root_raw: Path | None,
    log_dir: Path,
    brief_file: Path | None,
    brief_inline: str | None,
    images_raw: list[Path],
    verbatim: bool,
    overwrite: bool,
    effort: str,
    timeout: float,
    label: str = "",
) -> tuple[JobSpec | None, str | None]:
    prefix = f"{label}: " if label else ""
    if out_raw.expanduser().is_symlink():
        return None, f"{prefix}--out must not be a symlink"
    out = out_raw.expanduser().resolve()
    root = root_raw.expanduser().resolve() if root_raw else out.parent
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in str(out_raw)) or any(
        ord(ch) < 0x20 or ord(ch) == 0x7F for ch in str(out)
    ):
        return None, f"{prefix}--out must not contain control characters"
    if out.suffix.lower() != ".png":
        return None, f"{prefix}--out must end with .png"
    if not out.is_relative_to(root):
        return None, f"{prefix}--out must be inside --root, or workspace-write cannot copy it"
    if out.exists() and not overwrite:
        return None, f"{prefix}--out already exists; pass --overwrite only if replacing it was requested"
    if not isinstance(effort, str) or not effort.strip():
        return None, f"{prefix}effort must be a non-empty string"
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        return None, f"{prefix}timeout must be a positive number"

    if (brief_file is None) == (brief_inline is None):
        return None, f"{prefix}provide exactly one of brief or brief_file"
    if brief_file is not None:
        try:
            text = brief_file.expanduser().read_bytes().decode("utf-8")
        except (OSError, UnicodeError) as error:
            return None, f"{prefix}cannot read brief: {error}"
    else:
        if not isinstance(brief_inline, str):
            return None, f"{prefix}brief must be a string"
        text = brief_inline
    if not verbatim:
        text = text.strip()

    marker = "PROMPT>>>" if verbatim else "BRIEF>>>"
    if not text.strip() or marker in text:
        return None, f"{prefix}brief is empty or contains the {marker} marker"

    images: list[Path] = []
    for image in images_raw:
        resolved = image.expanduser().resolve()
        if not resolved.is_file():
            return None, f"{prefix}reference image not found: {image}"
        if not is_supported_image(resolved):
            return None, f"{prefix}reference image must be PNG, JPEG, WebP, or GIF: {image}"
        images.append(resolved)

    return JobSpec(
        out=out,
        root=root,
        log_dir=log_dir.expanduser().resolve(),
        text=text,
        images=tuple(images),
        verbatim=verbatim,
        overwrite=overwrite,
        effort=effort.strip(),
        timeout=float(timeout),
    ), None


def run_job(
    job: JobSpec,
    *,
    codex_bin: str,
    env: dict[str, str] | None,
    proxy_display: str | None,
    coordinator: BatchCoordinator,
) -> dict[str, object]:
    result: dict[str, object] = {
        "out": str(job.out),
        "root": str(job.root),
        "log_dir": str(job.log_dir),
    }
    if proxy_display:
        result["proxy"] = proxy_display

    def make(status: str, **extra: object) -> dict[str, object]:
        result.update(status=status, **extra)
        return result

    job.out.parent.mkdir(parents=True, exist_ok=True)
    job.log_dir.mkdir(parents=True, exist_ok=True)
    logs = Path(tempfile.mkdtemp(dir=job.log_dir, prefix="run-"))
    result["log_dir"] = str(logs)
    command = [
        codex_bin, "exec", "--skip-git-repo-check", "-C", str(job.root), "-s", "workspace-write",
        "-c", f'model_reasoning_effort="{job.effort}"', "--ephemeral", "--json",
    ]
    for image in job.images:
        command += ["-i", str(image)]
    command += ["--", "-"]

    started = time.time()
    timed_out = False
    with tempfile.TemporaryDirectory(dir=job.out.parent, prefix=".codex-image-") as tmp:
        staging = Path(tmp) / job.out.name
        task = (VERBATIM_TASK if job.verbatim else BRIEF_TASK).format(out=staging, text=job.text)
        with coordinator.lock:
            if coordinator.stop_signal:
                return make("interrupted", elapsed_seconds=0.0, error="not started; batch stopped")
            proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, errors="replace",
                                    env=env, start_new_session=hasattr(os, "killpg"))
            coordinator.active.add(proc)
        try:
            stdout, stderr = proc.communicate(task, timeout=job.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            stop_group(proc)
            stdout, stderr = proc.communicate()
        finally:
            with coordinator.lock:
                coordinator.active.discard(proc)
        staged = staging.read_bytes() if staging.is_file() and not staging.is_symlink() else b""
        wrote_file = staging.exists()

    elapsed = round(time.time() - started, 1)
    stdout = "\n".join(safe_event(line) for line in stdout.splitlines())
    stderr = redact(stderr)
    (logs / "run.jsonl").write_text(stdout, encoding="utf-8")
    (logs / "run.err").write_text(stderr, encoding="utf-8")
    thread_id, messages, errors = parse_events(stdout)
    prompt = next((m.group(1).strip() for text in reversed(messages)
                   if (m := FINAL_PROMPT.search(text)) and m.group(1).strip()), None)
    result.update(elapsed_seconds=elapsed, thread_id=thread_id, codex_exit=proc.returncode,
                  last_message=messages[-1] if messages else None,
                  final_prompt=redact(job.text) if job.verbatim else prompt)
    root = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "generated_images"
    candidate, generated, generated_info = generated_png(root, thread_id, started)
    tool_image = bool(generated_info) if root.is_dir() else None
    info = generated_info if generated == staged else png_info(staged)
    data, source = staged, "codex-copy"
    if not info and generated:
        data, source = generated, f"recovered:{candidate}"
        info = generated_info
    if info:
        result.update(source=source, width=info.width, height=info.height, has_alpha=info.has_alpha,
                      fully_opaque=info.fully_opaque, transparent_ratio=info.transparent_ratio,
                      tool_image=tool_image)
    failure = None
    if coordinator.stop_signal:
        failure = f"stopped by {coordinator.stop_signal}"
    elif timed_out:
        failure = f"timed out after {job.timeout:g}s"
    elif info and tool_image is False:
        failure = "valid PNG but no matching thread tool output; provenance unconfirmed"
    elif info and proc.returncode:
        failure = f"codex exited {proc.returncode} after producing a PNG"
    if info and not failure:
        # Publish the validated byte snapshot, never an independently mutable child path.
        with tempfile.NamedTemporaryFile(dir=job.out.parent, prefix=".codex-image-", delete=False) as f:
            publish = Path(f.name)
            try:
                f.write(data)
                f.close()
                publish.chmod(0o644)
                if coordinator.stop_signal:
                    failure = f"stopped by {coordinator.stop_signal}"
                elif job.overwrite:
                    os.replace(publish, job.out)
                else:
                    publish_exclusive(publish, job.out)
            except OSError as error:
                failure = f"cannot publish PNG: {error}"
            finally:
                publish.unlink(missing_ok=True)
        if not failure:
            if not result["final_prompt"]:
                return make("incomplete", error="PNG produced, but final prompt is unavailable")
            return make("ok")
    if failure:
        if info:
            artifact = logs / "artifact.png"
            artifact.write_bytes(data)
            result.update(artifact=str(artifact))
        return make("interrupted" if coordinator.stop_signal else "failed", error=failure)
    if wrote_file:
        return make("failed", error="Codex staging output is not a PNG")
    tool_errors = list(dict.fromkeys(IMAGE_TOOL_ERROR.findall(stderr)))
    failure_text = "\n".join(errors + messages + tool_errors).strip()
    status = classify(failure_text)
    if status == "network_error":
        result["idle_cut_suspected"] = elapsed >= IDLE_CUT_AFTER
    return make(status, error=failure_text[:2000] or f"no image produced; see {logs / 'run.err'}")


def run_job_reporting(job: JobSpec, **kwargs: object) -> dict[str, object]:
    """Turn a filesystem error into this job's result so other batch results survive."""
    try:
        return run_job(job, **kwargs)  # type: ignore[arg-type]
    except OSError as error:
        return {"out": str(job.out), "root": str(job.root), "log_dir": str(job.log_dir),
                "status": "failed", "error": f"{type(error).__name__}: {error}"}


def parse_batch_jobs(
    batch_path: Path,
    *,
    batch_log_dir: Path,
    default_root: Path | None,
    default_verbatim: bool,
    default_overwrite: bool,
    default_effort: str,
    default_timeout: float,
) -> tuple[list[JobSpec] | None, str | None]:
    try:
        raw = json.loads(batch_path.expanduser().read_bytes().decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        return None, f"cannot read --batch manifest: {error}"
    if not isinstance(raw, list) or not raw:
        return None, "--batch manifest must be a non-empty JSON array of job objects"

    jobs: list[JobSpec] = []
    seen_outs: dict[Path, int] = {}
    for index, item in enumerate(raw):
        label = f"job[{index}]"
        if not isinstance(item, dict):
            return None, f"{label}: must be a JSON object"
        unknown = sorted(set(item) - JOB_KEYS)
        if unknown:
            return None, f"{label}: unknown key(s): {', '.join(unknown)}"
        out_val = item.get("out")
        if not isinstance(out_val, str) or not out_val.strip():
            return None, f"{label}: out must be a non-empty path string"

        brief_inline = item.get("brief")
        brief_file_val = item.get("brief_file")
        if brief_file_val is not None and (not isinstance(brief_file_val, str) or not brief_file_val.strip()):
            return None, f"{label}: brief_file must be a non-empty path string"

        images_val = item.get("images", [])
        if not isinstance(images_val, list) or any(not isinstance(p, str) or not p.strip() for p in images_val):
            return None, f"{label}: images must be an array of non-empty path strings"

        root_val = item.get("root")
        if root_val is not None and (not isinstance(root_val, str) or not root_val.strip()):
            return None, f"{label}: root must be a non-empty path string"

        verbatim = item.get("verbatim", default_verbatim)
        if not isinstance(verbatim, bool):
            return None, f"{label}: verbatim must be a boolean"

        overwrite = item.get("overwrite", default_overwrite)
        if not isinstance(overwrite, bool):
            return None, f"{label}: overwrite must be a boolean"

        effort = item.get("effort", default_effort)
        timeout = item.get("timeout", default_timeout)

        log_dir_val = item.get("log_dir")
        if log_dir_val is not None and (not isinstance(log_dir_val, str) or not log_dir_val.strip()):
            return None, f"{label}: log_dir must be a non-empty path string"
        item_log_dir = Path(log_dir_val) if log_dir_val is not None else batch_log_dir / f"job-{index + 1:02d}"

        job, error = validate_job(
            out_raw=Path(out_val),
            root_raw=Path(root_val) if root_val is not None else default_root,
            log_dir=item_log_dir,
            brief_file=Path(brief_file_val) if brief_file_val is not None else None,
            brief_inline=brief_inline,
            images_raw=[Path(p) for p in images_val],
            verbatim=verbatim,
            overwrite=overwrite,
            effort=effort,
            timeout=timeout,
            label=label,
        )
        if error or job is None:
            return None, error
        if job.out in seen_outs:
            return None, f"{label}: duplicate out path {job.out} (already used by job[{seen_outs[job.out]}])"
        seen_outs[job.out] = index
        jobs.append(job)
    return jobs, None


def execute_jobs(jobs: list[JobSpec], args: argparse.Namespace, env: dict[str, str] | None,
                 proxy_display: str | None) -> tuple[list[dict[str, object]], str | None]:
    coordinator = BatchCoordinator()

    def request_stop(signum: int, _frame: object) -> None:
        coordinator.stop_signal = signal.Signals(signum).name

    previous = {sig: signal.signal(sig, request_stop) for sig in STOP_SIGNALS}
    try:
        with ThreadPoolExecutor(max_workers=min(max(1, args.parallel), len(jobs))) as pool:
            futures = [pool.submit(run_job_reporting, job, codex_bin=args.codex, env=env,
                                   proxy_display=proxy_display, coordinator=coordinator) for job in jobs]
            while not coordinator.stop_signal:
                if not wait(futures, timeout=0.25).not_done:
                    break
            if coordinator.stop_signal:
                with coordinator.lock:
                    running = list(coordinator.active)
                for proc in running:
                    stop_group(proc)
            return [future.result() for future in futures], coordinator.stop_signal
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def run_batch(args: argparse.Namespace) -> int:
    batch_log_dir = (
        args.log_dir.expanduser().resolve()
        if args.log_dir
        else Path(tempfile.mkdtemp(prefix="codex-image-batch-"))
    )
    summary: dict[str, object] = {"log_dir": str(batch_log_dir), "parallel": args.parallel}

    def finish(status: str, **extra: object) -> int:
        summary.update(status=status, **extra)
        print(safe_json(summary))
        return 0 if status == "ok" else 1

    if args.brief is not None or args.brief_file or args.out or args.image:
        return finish("usage_error", error="--batch cannot be combined with --brief, --brief-file, --out, or --image")
    if args.parallel < 1:
        return finish("usage_error", error="--parallel must be at least 1")

    jobs, error = parse_batch_jobs(
        args.batch,
        batch_log_dir=batch_log_dir,
        default_root=args.root,
        default_verbatim=args.verbatim,
        default_overwrite=args.overwrite,
        default_effort=args.effort,
        default_timeout=args.timeout,
    )
    if error or jobs is None:
        return finish("usage_error", error=error)

    login_status, login_err = check_codex_login(args.codex)
    if login_status:
        return finish(login_status, error=login_err)

    env, proxy_display, proxy_err = resolve_proxy()
    if proxy_err:
        return finish("proxy_unreachable", error=proxy_err)
    if proxy_display:
        summary["proxy"] = proxy_display

    batch_log_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    final_results, stopped = execute_jobs(jobs, args, env, proxy_display)
    elapsed = round(time.time() - started, 1)
    counts: dict[str, int] = {}
    for item in final_results:
        item_status = str(item.get("status", "failed"))
        counts[item_status] = counts.get(item_status, 0) + 1

    if stopped:
        return finish("interrupted", elapsed_seconds=elapsed, counts=counts, results=final_results,
                      error=f"stopped by {stopped}")
    if counts.get("ok", 0) == len(final_results):
        return finish("ok", elapsed_seconds=elapsed, counts=counts, results=final_results)
    if counts.get("ok", 0) > 0 or counts.get("incomplete", 0) > 0:
        return finish("partial", elapsed_seconds=elapsed, counts=counts, results=final_results)
    return finish("failed", elapsed_seconds=elapsed, counts=counts, results=final_results)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=(
        "Batch fields: " + ", ".join(sorted(JOB_KEYS)) + ". Each job needs out and brief or brief_file. "
        "JSON: status, out, root, log_dir, error when applicable. Runs add elapsed_seconds, thread_id, "
        "codex_exit, last_message, final_prompt. PNGs add width, height, has_alpha, fully_opaque, "
        "transparent_ratio, source and tool_image. A valid unpublished PNG may have artifact. "
        "Batches report parallel, counts and results in input order."))
    briefs = parser.add_mutually_exclusive_group()
    briefs.add_argument("--brief", help="inline brief or verbatim prompt")
    briefs.add_argument("--brief-file", type=Path,
                        help="what to create; Codex shapes the prompt unless --verbatim")
    parser.add_argument("--verbatim", action="store_true", help="pass the brief/prompt to the image tool unchanged")
    parser.add_argument("--out", type=Path, help="destination .png path")
    parser.add_argument("--root", type=Path, help="Codex working root; must contain --out (default: its folder)")
    parser.add_argument("--image", action="append", default=[], type=Path, help="reference image (repeatable)")
    parser.add_argument("--batch", type=Path, help="JSON array of job objects to run in parallel")
    parser.add_argument("--parallel", type=int, default=DEFAULT_PARALLEL,
                        help=f"maximum concurrent Codex runs in --batch mode (default: {DEFAULT_PARALLEL})")
    parser.add_argument("--effort", default="medium", help="model_reasoning_effort for the Codex turn")
    parser.add_argument("--timeout", type=float, default=900.0, help="seconds before a run is stopped")
    parser.add_argument("--log-dir", type=Path, help="where run.jsonl and run.err go (default: new temp dir)")
    parser.add_argument("--overwrite", action="store_true", help="allow replacing an existing --out file")
    parser.add_argument("--codex", default="codex", help="codex executable")
    args = parser.parse_args()

    if args.batch is not None:
        return run_batch(args)

    if (args.brief_file is None and args.brief is None) or args.out is None:
        print(json.dumps({"status": "usage_error",
                          "error": "pass --brief or --brief-file and --out for one image, or --batch for a parallel batch"},
                         ensure_ascii=False))
        return 1

    out = args.out.expanduser().resolve()
    root = args.root.expanduser().resolve() if args.root else out.parent
    log_dir = args.log_dir.expanduser().resolve() if args.log_dir else Path(tempfile.mkdtemp(prefix="codex-image-"))

    def finish(status: str, **extra: object) -> int:
        payload: dict[str, object] = {"out": str(out), "root": str(root), "log_dir": str(log_dir),
                                      "status": status, **extra}
        print(safe_json(payload))
        return 0 if status == "ok" else 1

    job, error = validate_job(
        out_raw=args.out,
        root_raw=args.root,
        log_dir=log_dir,
        brief_file=args.brief_file,
        brief_inline=args.brief,
        images_raw=args.image,
        verbatim=args.verbatim,
        overwrite=args.overwrite,
        effort=args.effort,
        timeout=args.timeout,
    )
    if error or job is None:
        return finish("usage_error", error=error)

    login_status, login_err = check_codex_login(args.codex)
    if login_status:
        return finish(login_status, error=login_err)

    env, proxy_display, proxy_err = resolve_proxy()
    if proxy_err:
        return finish("proxy_unreachable", error=proxy_err)

    (result,), _ = execute_jobs([job], args, env, proxy_display)
    print(safe_json(result))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
