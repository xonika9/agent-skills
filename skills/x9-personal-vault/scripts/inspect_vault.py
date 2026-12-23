#!/usr/bin/env python3
"""Read-only survey and deterministic drift checker for x9-personal-vault.

Subcommands:
  inspect <path> [<extra> ...]  Survey folders before setup: tree, counts/sizes
                                by kind, markers, symlinks, macOS dataless cloud
                                placeholders, large files, exact duplicates,
                                version-suffixed copies, and temp/lock junk.
                                The full JSON report goes to a file (--out, or
                                a new temp dir by default, never inside an
                                inspected folder); stdout gets a bounded
                                summary with counts and a few examples per list.
  check <vault>                 Check a set-up vault for mechanical drift against
                                its AGENTS.md block while skipping off-limits
                                private paths.

Strictly read-only. Supported on macOS and Linux with Python 3 stdlib only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote

SF_DATALESS = getattr(stat, "SF_DATALESS", 0x40000000)

BLOCK_START = "<!-- x9-personal-vault:start -->"
BLOCK_END = "<!-- x9-personal-vault:end -->"

VALID_STATES = {"active", "waiting", "later", "done", "reference"}
PLACEHOLDER_STEP_RE = re.compile(r"^(?:<[^>]*>|\{\{.*\}\})$")
FORBIDDEN_NAME_CHARS = set('/\\:*?"<>|#^[]')
DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[\s_-]|$)")

MARKDOWN_EXTS = {".md", ".markdown"}
DOCUMENT_EXTS = {
    ".txt", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".rtf", ".odt", ".ods", ".odp", ".csv", ".pages", ".numbers", ".key",
    ".epub", ".html", ".htm",
}
MEDIA_EXTS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".tif", ".tiff",
    ".bmp", ".svg", ".raw", ".cr2", ".nef", ".arw", ".dng",
    ".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v",
    ".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".opus",
}
APP_BUNDLE_EXTS = {
    ".photoslibrary", ".fcpbundle", ".logicx", ".band", ".xcodeproj",
    ".xcworkspace", ".pxd", ".sketch", ".fig", ".aep", ".prproj", ".drp",
    ".lrcat", ".app",
}

VERSION_SUFFIX_RE = re.compile(
    r"(?:[\s._-]+(?:v\d+|final\d*|copy\d*|копия\d*)|\s*\(\d+\))$",
    re.IGNORECASE,
)
PARALLEL_COPY_RE = re.compile(
    r"(?:-(?:codex|claude|gpt|backup|old)\.md|\.(?:bak|orig))$",
    re.IGNORECASE,
)
JUNK_NAMES = {".ds_store", "thumbs.db", "desktop.ini"}
JUNK_EXTS = {".tmp", ".part", ".crdownload"}

MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
BACKTICK_PATH_RE = re.compile(r"`([^`\n]+)`")
FLOW_ITEM_RE = re.compile(r"""\s*(?:"[^"]*"|'[^']*'|[^,]+)""")
LOG_DATE_RE = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})\b", re.MULTILINE)


def norm_key(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MARKDOWN_EXTS:
        return "markdown"
    if ext in DOCUMENT_EXTS:
        return "document"
    if ext in MEDIA_EXTS:
        return "media"
    if ext in APP_BUNDLE_EXTS:
        return "app_project"
    return "other"


def is_junk(path: Path, size: int) -> str | None:
    name_low = path.name.lower()
    if path.name.startswith("~$"):
        return "office_lock"
    if name_low in JUNK_NAMES:
        return "os_metadata"
    if path.suffix.lower() in JUNK_EXTS:
        return "temp_file"
    if size == 0:
        return "empty_file"
    return None


def excluded_from_survey(path: Path, excluded: list[str]) -> bool:
    if not excluded:
        return False
    if is_under_any(str(path), excluded):
        return True
    # The inventory reports link targets even though the walk never follows links.
    if path.is_symlink():
        return is_under_any(os.path.realpath(path), excluded)
    return False


def build_tree(root: Path, max_depth: int, excluded: list[str], depth: int = 0) -> dict:
    node: dict = {"name": root.name or str(root), "type": "dir"}
    if depth >= max_depth:
        return node
    children = []
    try:
        visible = (p for p in root.iterdir() if not excluded_from_survey(p, excluded))
        entries = sorted(visible, key=lambda p: (not p.is_dir(), p.name.casefold()))
    except OSError:
        node["unreadable"] = True
        return node
    for entry in entries:
        if entry.name in (".git", ".x9-personal-vault"):
            continue
        if entry.is_symlink():
            children.append({
                "name": entry.name,
                "type": "symlink",
                "target": os.readlink(entry),
                "reachable": entry.exists(),
            })
        elif entry.is_dir():
            if entry.suffix.lower() in APP_BUNDLE_EXTS:
                children.append({"name": entry.name, "type": "app_project"})
            else:
                children.append(build_tree(entry, max_depth, excluded, depth + 1))
        else:
            children.append({"name": entry.name, "type": "file"})
    node["children"] = children
    return node


ROOT_FILES_KEY = "(files at root)"
SUMMARY_EXAMPLES = 5
SUMMARY_TOP_LEVEL = 40
SUMMARY_UNREADABLE = 50


def summarize_inspect(report: dict, report_file: Path) -> dict:
    """Bounded stdout view of the full inspect report."""
    n = SUMMARY_EXAMPLES
    roots = []
    for root in report["roots"]:
        if "error" in root:
            roots.append(root)
            continue
        top = sorted(root["top_level"].items(), key=lambda kv: (-kv[1]["bytes"], kv[0]))
        symlinks = root["symlinks"]
        roots.append({
            "path": root["path"],
            "markers": root["markers"],
            "kinds": root["kinds"],
            "top_level": [{"name": k, **v} for k, v in top[:SUMMARY_TOP_LEVEL]],
            "top_level_omitted": max(0, len(top) - SUMMARY_TOP_LEVEL),
            "symlinks": {
                "count": len(symlinks),
                "unreachable": sum(1 for x in symlinks if not x["reachable"]),
                "examples": symlinks[:n],
            },
        })
    dups = sorted(report["exact_duplicates"], key=lambda g: -g["bytes"] * (len(g["files"]) - 1))
    junk_by_reason: dict[str, int] = defaultdict(int)
    for j in report["junk_files"]:
        junk_by_reason[j["reason"]] += 1
    large = sorted(report["large_files"], key=lambda f: -f["bytes"])
    return {
        "mode": "inspect",
        "report_file": str(report_file),
        "report_note": "Full JSON report is in report_file; query it selectively (for example with jq or python), do not print it whole.",
        "max_read_mb": report["max_read_mb"],
        "roots": roots,
        "unreadable": {"count": len(report["unreadable"]), "items": report["unreadable"][:SUMMARY_UNREADABLE]},
        "dataless_placeholders": {
            "count": len(report["dataless_placeholders"]),
            "examples": report["dataless_placeholders"][:n],
        },
        "large_files": {"count": len(large), "examples": large[:n]},
        "exact_duplicates": {
            "groups": len(dups),
            "extra_copy_bytes": sum(g["bytes"] * (len(g["files"]) - 1) for g in dups),
            "examples": [{**g, "files": g["files"][:n]} for g in dups[:n]],
        },
        "version_suffixed_copies": {
            "count": len(report["version_suffixed_copies"]),
            "examples": report["version_suffixed_copies"][:n],
        },
        "junk_files": {
            "count": len(report["junk_files"]),
            "by_reason": dict(sorted(junk_by_reason.items())),
            "examples": report["junk_files"][:n],
        },
    }


def resolve_report_path(out: Path | None, paths: list[Path]) -> Path:
    """Pick the report file; refuse any location inside an inspected folder."""
    if out is None:
        out = Path(tempfile.mkdtemp(prefix="x9-vault-inspect-")) / "inspect.json"
    out = out.expanduser().resolve()
    for root in paths:
        resolved = root.expanduser().resolve()
        if out == resolved or resolved in out.parents:
            raise SystemExit(f"error: report file {out} is inside inspected folder {resolved}; pass --out outside it")
    if out.is_dir():
        raise SystemExit(f"error: --out {out} is a directory; pass a file path")
    return out


def cmd_inspect(paths: list[Path], max_depth: int, max_read_mb: int, excluded: list[str]) -> dict:
    max_read_bytes = max_read_mb * 1024 * 1024
    roots_out = []
    size_buckets: dict[int, list[tuple[Path, str]]] = defaultdict(list)
    version_copies: list[dict] = []
    junk_files: list[dict] = []
    dataless_files: list[str] = []
    large_files: list[dict] = []
    unreadable: list[dict] = []

    for root in paths:
        resolved = root.expanduser().resolve()
        if is_under_any(str(resolved), excluded):
            raise SystemExit("error: an inspection root is inside an excluded path")
        if not resolved.exists() or not resolved.is_dir():
            roots_out.append({"path": str(resolved), "error": "directory not found"})
            continue

        markers = {
            name: (resolved / name).exists()
            for name in ("AGENTS.md", "CLAUDE.md", ".x9-okf.json", ".obsidian", ".git")
            if not excluded_from_survey(resolved / name, excluded)
        }
        kinds: dict[str, dict[str, int]] = defaultdict(lambda: {"count": 0, "bytes": 0})
        symlinks: list[dict] = []
        top_level: dict[str, dict[str, int]] = {}

        def on_walk_error(err: OSError, *, _resolved: Path = resolved) -> None:
            raw_path = getattr(err, "filename", None)
            if raw_path:
                epath = Path(raw_path)
                try:
                    rel = str(epath.relative_to(_resolved))
                except ValueError:
                    rel = str(epath)
                display = str(epath) if len(paths) > 1 else rel
            else:
                display = str(_resolved)
            unreadable.append({"path": display, "error": err.strerror or str(err)})

        for current, dirs, files in os.walk(resolved, followlinks=False, onerror=on_walk_error):
            base = Path(current)
            keep_dirs = []
            for dname in sorted(dirs):
                dpath = base / dname
                if excluded_from_survey(dpath, excluded):
                    continue
                rel = str(dpath.relative_to(resolved))
                if dpath.is_symlink():
                    symlinks.append({
                        "path": rel,
                        "target": os.readlink(dpath),
                        "reachable": dpath.exists(),
                    })
                    continue
                if dname in (".git", ".x9-personal-vault"):
                    continue
                if dpath.suffix.lower() in APP_BUNDLE_EXTS:
                    kinds["app_project"]["count"] += 1
                    continue
                keep_dirs.append(dname)
            dirs[:] = keep_dirs
            if base == resolved:
                for dname in keep_dirs:
                    top_level.setdefault(dname, {"files": 0, "bytes": 0})

            for fname in sorted(files):
                fpath = base / fname
                if excluded_from_survey(fpath, excluded):
                    continue
                rel = str(fpath.relative_to(resolved))
                display = str(fpath) if len(paths) > 1 else rel

                if fpath.is_symlink():
                    symlinks.append({
                        "path": rel,
                        "target": os.readlink(fpath),
                        "reachable": fpath.exists(),
                    })
                    continue

                try:
                    st = os.lstat(fpath)
                except OSError:
                    continue

                size = st.st_size
                kind = classify_file(fpath)
                kinds[kind]["count"] += 1
                kinds[kind]["bytes"] += size
                top_name = rel.split(os.sep, 1)[0] if os.sep in rel else ROOT_FILES_KEY
                top_entry = top_level.setdefault(top_name, {"files": 0, "bytes": 0})
                top_entry["files"] += 1
                top_entry["bytes"] += size

                placeholder = bool(getattr(st, "st_flags", 0) & SF_DATALESS)
                if placeholder:
                    dataless_files.append(display)

                junk_reason = is_junk(fpath, size)
                if junk_reason:
                    junk_files.append({"path": display, "reason": junk_reason})

                if VERSION_SUFFIX_RE.search(fpath.stem):
                    version_copies.append({"path": display, "stem": fpath.stem})

                if size > max_read_bytes:
                    large_files.append({
                        "path": display,
                        "bytes": size,
                        "kind": kind,
                        "skip_content_read": True,
                    })
                elif size > 0 and not placeholder and junk_reason != "os_metadata":
                    size_buckets[size].append((fpath, display))

        roots_out.append({
            "path": str(resolved),
            "markers": markers,
            "kinds": dict(sorted(kinds.items())),
            "top_level": dict(sorted(top_level.items())),
            "symlinks": symlinks,
            "tree": build_tree(resolved, max_depth, excluded),
        })

    exact_duplicates = []
    for size, items in sorted(size_buckets.items()):
        if len(items) < 2:
            continue
        by_hash: dict[str, list[str]] = defaultdict(list)
        for fpath, display in items:
            try:
                digest = sha256_file(fpath)
            except OSError:
                continue
            by_hash[digest].append(display)
        for digest, group in by_hash.items():
            if len(group) >= 2:
                exact_duplicates.append({
                    "sha256": digest[:16],
                    "bytes": size,
                    "files": sorted(group),
                })

    return {
        "mode": "inspect",
        "max_read_mb": max_read_mb,
        "roots": roots_out,
        "unreadable": unreadable,
        "dataless_placeholders": sorted(dataless_files),
        "large_files": large_files,
        "exact_duplicates": exact_duplicates,
        "version_suffixed_copies": version_copies,
        "junk_files": junk_files,
    }


def extract_block(agents_text: str) -> str | None:
    start = agents_text.find(BLOCK_START)
    end = agents_text.find(BLOCK_END)
    if agents_text.count(BLOCK_START) != 1 or agents_text.count(BLOCK_END) != 1 or end < start:
        return None
    return agents_text[start + len(BLOCK_START):end]


def parse_vault_block(block: str) -> dict:
    cfg: dict = {
        "topics_dir": None,
        "chronicle_dir": None,
        "inbox_dir": None,
        "archive_dir": None,
        "system_dir": None,
        "templates_dir": None,
        "areas": [],
        "streams": [],
        "external_links": [],
        "off_limits": [],
    }

    m = re.search(r"Every (?:tracked )?matter lives in one topic folder,\s*`([^/`]+)/<[^`>]+>/`", block)
    if not m:
        m = re.search(r"Every (?:tracked )?matter lives in one topic folder,\s*`([^/`]+)/", block)
    if m:
        cfg["topics_dir"] = m.group(1)

    m = re.search(r"^- `([^/`]+)/` holds one monthly note", block, re.MULTILINE)
    if m and m.group(1) not in {".", ".."}:
        cfg["chronicle_dir"] = m.group(1)

    m = re.search(r"`([^/`]+)/`\s+is the user's drop zone", block)
    if m:
        cfg["inbox_dir"] = m.group(1)

    m = re.search(r"`([^/`]+)/`\s+holds old periods", block)
    if m:
        cfg["archive_dir"] = m.group(1)

    m = re.search(r"from `([^/`]+)/([^/`]+)/[^`]+`", block)
    if m:
        cfg["system_dir"] = m.group(1)
        cfg["templates_dir"] = f"{m.group(1)}/{m.group(2)}"

    m = re.search(r"`area`,\s*one of\s+([^\n;]+)", block)
    if m:
        cfg["areas"] = re.findall(r"`([^`]+)`", m.group(1))

    m = re.search(r"Streams:\s*(.+)", block)
    if m:
        line = m.group(1)
        for sm in re.finditer(r"`([^`]+)`\s*\(template\s*`([^`]+)`\)", line):
            cfg["streams"].append({
                "path": sm.group(1).strip("/"),
                "template": sm.group(2).strip("/"),
            })

    for lm in re.finditer(r"^-\s*`([^`]+)`\s+links to\b", block, re.MULTILINE):
        cfg["external_links"].append(lm.group(1).strip("/"))

    for pm in re.finditer(r"^-\s*`([^`]+)`\s+is off limits:", block, re.MULTILINE):
        cfg["off_limits"].append(pm.group(1).strip("/"))

    return cfg


def strip_inline_comment(value: str) -> str:
    """Strip an unquoted trailing YAML `# ...` comment."""
    val = value.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        quote = val[0]
        end = val.find(quote, 1)
        if end != -1:
            return val[1:end]
        return val.strip("\"'")
    val = re.sub(r"\s+#.*$", "", val).strip()
    return val.strip("\"'")


def parse_frontmatter(path: Path) -> tuple[bool, dict[str, object]]:
    """Minimal YAML frontmatter parser for vault keys (state, step, area, stage, aliases)."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False, {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return False, {}
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return False, {}

    data: dict[str, object] = {}
    current_list_key: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if current_list_key and re.match(r"^\s*-\s+", raw):
            val = strip_inline_comment(re.sub(r"^\s*-\s+", "", raw))
            lst = data.setdefault(current_list_key, [])
            if isinstance(lst, list):
                lst.append(val)
            continue
        current_list_key = None
        if ":" not in raw:
            continue
        k, v = raw.split(":", 1)
        key = k.strip()
        val = v.strip()
        if not val or val.startswith("#"):
            data[key] = []
            current_list_key = key
        elif val.startswith("["):
            bracket_end = val.find("]")
            if bracket_end != -1:
                inner = val[1:bracket_end].strip()
                if not inner:
                    data[key] = []
                else:
                    data[key] = [strip_inline_comment(item) for item in FLOW_ITEM_RE.findall(inner) if item.strip()]
            else:
                data[key] = strip_inline_comment(val)
        else:
            data[key] = strip_inline_comment(val)
    return True, data


def parse_template_stages(template_path: Path) -> list[str]:
    try:
        text = template_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    for line in text.splitlines():
        if "→" in line or "->" in line:
            cleaned = re.sub(r"^[^#]*#\s*", "", line).strip()
            sep = "→" if "→" in cleaned else "->"
            parts = [p.strip().strip("`\"'") for p in cleaned.split(sep)]
            parts[0] = parts[0].rsplit(": ", 1)[-1].strip("`\"'")
            parts = [p for p in parts if p]
            if len(parts) >= 2:
                return parts
    return []


def is_under_any(rel_posix: str, prefixes: list[str]) -> bool:
    rel_norm = norm_key(rel_posix.strip("/"))
    for pref in prefixes:
        p_norm = norm_key(pref.strip("/"))
        if not p_norm:
            continue
        if rel_norm == p_norm or rel_norm.startswith(p_norm + "/"):
            return True
    return False


def check_folder_name(name: str) -> list[str]:
    issues = []
    bad = sorted(ch for ch in name if ch in FORBIDDEN_NAME_CHARS)
    if bad:
        issues.append(f"contains forbidden characters: {''.join(bad)}")
    if DATE_PREFIX_RE.match(name):
        issues.append("folder name starts with a date")
    return issues


def latest_topic_activity(
    topic_dir: Path,
    vault: Path,
    off_limits: list[str],
    on_error=None,
) -> dt.date | None:
    latest: dt.date | None = None
    log_path = topic_dir / "log.md"
    if log_path.is_file():
        try:
            for m in LOG_DATE_RE.finditer(log_path.read_text(encoding="utf-8", errors="replace")):
                d = dt.date.fromisoformat(m.group(1))
                if latest is None or d > latest:
                    latest = d
        except (OSError, ValueError):
            pass
    for current, dirs, files in os.walk(topic_dir, followlinks=False, onerror=on_error):
        base = Path(current)
        rel_base = str(base.relative_to(vault))
        if is_under_any(rel_base, off_limits):
            dirs[:] = []
            continue
        dirs[:] = [
            d for d in dirs
            if not (base / d).is_symlink()
            and not is_under_any(str((base / d).relative_to(vault)), off_limits)
        ]
        for fname in files:
            fpath = base / fname
            if fpath.is_symlink() or is_under_any(str(fpath.relative_to(vault)), off_limits):
                continue
            try:
                mtime_date = dt.date.fromtimestamp(fpath.stat().st_mtime)
            except OSError:
                continue
            if latest is None or mtime_date > latest:
                latest = mtime_date
    return latest


def has_parent_pointer(vault: Path) -> bool:
    parent = vault.parent
    if parent == vault:
        return False
    parent_agents = parent / "AGENTS.md"
    if not parent_agents.is_file():
        return False
    try:
        block = extract_block(parent_agents.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return False
    if not block:
        return False
    block_norm = norm_key(block)
    name_norm = norm_key(vault.name)
    return f"`{name_norm}/`" in block_norm or f"`{name_norm}/agents.md`" in block_norm


def check_memory_pointers(
    vault: Path,
    off_limits: list[str],
    *,
    is_child_vault: bool = False,
) -> list[dict]:
    findings = []
    known_dirs: set[str] = set()
    for base in (vault, vault.parent) if is_child_vault else (vault,):
        try:
            for entry in base.iterdir():
                if entry.is_dir() and not entry.name.startswith("."):
                    known_dirs.add(norm_key(entry.name))
        except OSError:
            pass

    for mem_name in ("MEMORY.md", "USER.md"):
        mem_file = vault / "memory" / mem_name
        mem_rel = f"memory/{mem_name}"
        if is_under_any(mem_rel, off_limits) or not mem_file.is_file():
            continue
        try:
            text = mem_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        candidates: set[str] = set()
        for m in MARKDOWN_LINK_RE.finditer(text):
            target = unquote(m.group(1).strip().strip("<>").split("#", 1)[0]).strip()
            if target and not re.match(r"^[a-z]+:", target, re.IGNORECASE):
                candidates.add(target)
        for m in BACKTICK_PATH_RE.finditer(text):
            token = m.group(1).strip()
            if not token or token.startswith(("http://", "https://", "/")):
                continue
            if "<" in token or ">" in token or "*" in token:
                continue
            if token.endswith(".md") or token.endswith("/") or token.startswith(("./", "../")):
                candidates.add(token)
            elif "/" in token and norm_key(token.split("/", 1)[0]) in known_dirs:
                candidates.add(token)

        for raw_target in sorted(candidates):
            cleaned = raw_target.strip("/")
            # A pointer may be written from the vault root or, as Markdown links are, from memory/.
            from_memory = os.path.normpath(os.path.join("memory", cleaned))
            if not cleaned or is_under_any(cleaned, off_limits) or is_under_any(from_memory, off_limits):
                continue
            if is_child_vault and norm_key(cleaned) == norm_key(vault.name):
                continue
            if any(os.path.lexists(vault / rel) for rel in (cleaned, from_memory)):
                continue
            if is_child_vault:
                parent_resolved = vault.parent / cleaned
                if parent_resolved.exists() or parent_resolved.is_symlink():
                    continue
            findings.append({
                "path": mem_rel,
                "issue": f"pointer target does not exist: `{raw_target}`",
                "fix": f"update or remove the stale pointer in {mem_rel}",
            })
    return findings


def cmd_check(vault: Path, stale_inbox_days: int, stalled_topic_days: int) -> dict:
    vault = vault.expanduser().resolve()
    rule_drift: list[dict] = []
    hygiene: list[dict] = []
    not_checked: list[dict] = [
        {"check": "x9-okf-docs validation", "reason": "owned by x9-okf-docs; run separately"},
        {"check": "x9-obsidian link audit", "reason": "owned by x9-obsidian; run separately if Obsidian is in use"},
    ]

    if not vault.is_dir():
        return {
            "mode": "check",
            "vault": str(vault),
            "error": "vault directory not found",
        }

    agents_path = vault / "AGENTS.md"
    if not agents_path.is_file():
        rule_drift.append({
            "path": "AGENTS.md",
            "issue": "missing AGENTS.md",
            "fix": "run x9-personal-vault setup to create AGENTS.md",
        })
        return {
            "mode": "check",
            "vault": str(vault),
            "counts": {"rule_drift": len(rule_drift), "hygiene": 0, "not_checked": len(not_checked)},
            "rule_drift": rule_drift,
            "hygiene": hygiene,
            "not_checked": not_checked,
        }

    block = extract_block(agents_path.read_text(encoding="utf-8", errors="replace"))
    if block is None:
        rule_drift.append({
            "path": "AGENTS.md",
            "issue": "missing, reversed or duplicate x9-personal-vault markers in AGENTS.md",
            "fix": "verify the target and restore one marked block before updating",
        })
        return {
            "mode": "check",
            "vault": str(vault),
            "counts": {"rule_drift": len(rule_drift), "hygiene": 0, "not_checked": len(not_checked)},
            "rule_drift": rule_drift,
            "hygiene": hygiene,
            "not_checked": not_checked,
        }

    cfg = parse_vault_block(block)
    off_limits: list[str] = cfg["off_limits"]
    for p in off_limits:
        not_checked.append({"check": f"off-limits path `{p}`", "reason": "declared off limits in AGENTS.md"})

    unreadable_seen: set[str] = set()

    def record_unreadable(err: OSError, fallback_path: Path | None = None) -> None:
        raw_path = getattr(err, "filename", None)
        epath = Path(raw_path) if raw_path else fallback_path
        if epath is None:
            rel = str(vault)
        else:
            try:
                rel = str(epath.relative_to(vault))
            except ValueError:
                rel = str(epath)
        if rel != str(vault) and is_under_any(rel, off_limits):
            return
        if rel in unreadable_seen:
            return
        unreadable_seen.add(rel)
        not_checked.append({
            "check": f"unreadable folder `{rel}`",
            "reason": err.strerror or str(err),
        })

    topics_dir_name = cfg["topics_dir"] or "Темы"
    inbox_dir_name = cfg["inbox_dir"] or "Входящее"
    archive_dir_name = cfg["archive_dir"] or "Архив"
    system_dir_name = cfg["system_dir"] or "Система"

    for field, fallback in (
        ("topics_dir", topics_dir_name),
        ("inbox_dir", inbox_dir_name),
        ("archive_dir", archive_dir_name),
        ("system_dir", system_dir_name),
    ):
        if cfg[field] is None:
            not_checked.append({
                "check": f"block folder name `{field}`",
                "reason": f"could not parse from AGENTS.md block; fell back to `{fallback}`",
            })
    if not cfg["areas"]:
        not_checked.append({
            "check": "topic `area` values against block list",
            "reason": "could not parse allowed `area` values from AGENTS.md block",
        })

    external_links_norm = {norm_key(p) for p in cfg["external_links"]}

    # 1. Vault root clutter
    allowed_root = {
        norm_key(x) for x in (
            "AGENTS.md", "CLAUDE.md", ".x9-okf.json", "memory",
            topics_dir_name, inbox_dir_name, archive_dir_name, system_dir_name,
        )
    }
    chronicle = cfg["chronicle_dir"]
    if chronicle:
        allowed_root.add(norm_key(chronicle))
        if not is_under_any(chronicle, off_limits) and not (vault / chronicle).is_dir():
            rule_drift.append({
                "path": chronicle,
                "issue": "declared Chronicle folder is missing or not a directory",
                "fix": "verify the configured location before creating a folder",
            })
    elif "### Daily memory" in block:
        not_checked.append({"check": "Chronicle folder", "reason": "could not parse its name from AGENTS.md"})
    is_child_vault = has_parent_pointer(vault)
    has_obsidian = (vault / ".obsidian").is_dir() or (
        is_child_vault and (vault.parent / ".obsidian").is_dir()
    )
    root_md_seen = 0
    try:
        root_entries = sorted(vault.iterdir(), key=lambda p: p.name.casefold())
    except OSError as err:
        record_unreadable(err, vault)
        root_entries = []
    for entry in root_entries:
        if entry.name.startswith("."):
            continue
        if norm_key(entry.name) in allowed_root:
            continue
        if is_under_any(entry.name, off_limits):
            continue
        if has_obsidian and entry.is_file() and entry.suffix.lower() == ".md" and root_md_seen == 0:
            root_md_seen += 1
            continue
        rule_drift.append({
            "path": entry.name,
            "issue": "item in vault root outside the model",
            "fix": f"move into {topics_dir_name}/, {archive_dir_name}/, or {system_dir_name}/",
        })

    # 2. Declared external links
    for ext_rel in cfg["external_links"]:
        ext_path = vault / ext_rel
        if ext_path.is_symlink():
            if not ext_path.exists():
                hygiene.append({
                    "path": ext_rel,
                    "issue": "external link is disconnected (target unreachable)",
                    "fix": "connect the external disk or cloud volume; do not recreate the folder",
                })
                not_checked.append({
                    "check": f"contents of `{ext_rel}`",
                    "reason": "external link is disconnected",
                })
        elif not ext_path.exists():
            rule_drift.append({
                "path": ext_rel,
                "issue": "external link declared in AGENTS.md is missing",
                "fix": "recreate the symlink or remove it from AGENTS.md",
            })

    # 3. Declared streams and their items
    stream_paths_norm: set[str] = set()
    for stream in cfg["streams"]:
        s_rel = stream["path"]
        t_rel = stream["template"]
        stream_paths_norm.add(norm_key(s_rel))
        s_dir = vault / s_rel
        t_path = vault / t_rel
        if not s_dir.is_dir():
            rule_drift.append({
                "path": s_rel,
                "issue": "stream declared in AGENTS.md is missing on disk",
                "fix": "create the stream folder or remove it from AGENTS.md",
            })
            continue
        stages: list[str] = []
        if not t_path.is_file():
            rule_drift.append({
                "path": t_rel,
                "issue": "stream template declared in AGENTS.md is missing",
                "fix": "create the stream template with stage and stage list",
            })
        else:
            stages = parse_template_stages(t_path)

        try:
            stream_items = sorted(s_dir.iterdir(), key=lambda p: p.name.casefold())
        except OSError as err:
            record_unreadable(err, s_dir)
            continue

        for item in stream_items:
            if not item.is_dir() or item.is_symlink() or item.name.startswith("."):
                continue
            item_rel = str(item.relative_to(vault))
            if is_under_any(item_rel, off_limits):
                continue
            for n_issue in check_folder_name(item.name):
                rule_drift.append({
                    "path": item_rel,
                    "issue": f"stream item {n_issue}",
                    "fix": "rename the stream item folder to a clean human name",
                })
            readme = item / "README.md"
            if not readme.is_file():
                continue
            _, fm = parse_frontmatter(readme)
            stage = fm.get("stage")
            if stages and (not isinstance(stage, str) or stage not in stages):
                rule_drift.append({
                    "path": f"{item_rel}/README.md",
                    "issue": f"invalid or missing stage `{stage}` (expected one of {', '.join(stages)})",
                    "fix": "set `stage` to a value from the stream template",
                })
            aliases = fm.get("aliases")
            aliases_norm = {norm_key(a) for a in aliases} if isinstance(aliases, list) else set()
            if norm_key(item.name) not in aliases_norm:
                rule_drift.append({
                    "path": f"{item_rel}/README.md",
                    "issue": f"aliases missing folder name `{item.name}`",
                    "fix": f"add `{item.name}` to `aliases`",
                })

    # 4. Topics, episodes, crowded roots, README drift, stalled topics
    today = dt.date.today()
    topics_root = vault / topics_dir_name
    allowed_areas = {norm_key(a) for a in cfg["areas"]}

    def check_entry_readme(folder: Path, *, required: bool) -> dict[str, object]:
        rel = str(folder.relative_to(vault))
        readme = folder / "README.md"
        if not readme.is_file():
            if required:
                rule_drift.append({
                    "path": rel,
                    "issue": "topic folder has no README.md",
                    "fix": f"create {rel}/README.md from the topic template or remove the empty folder",
                })
            return {}
        _, fm = parse_frontmatter(readme)
        is_entry = required or ("state" in fm) or ("area" in fm)
        if not is_entry:
            return fm
        state = fm.get("state")
        if not isinstance(state, str) or state not in VALID_STATES:
            rule_drift.append({
                "path": f"{rel}/README.md",
                "issue": f"missing or unknown state `{state}`",
                "fix": f"set `state` to one of {', '.join(sorted(VALID_STATES))}",
            })
        if state in ("active", "waiting"):
            step = fm.get("step")
            if not isinstance(step, str) or not step.strip() or PLACEHOLDER_STEP_RE.match(step.strip()):
                rule_drift.append({
                    "path": f"{rel}/README.md",
                    "issue": f"state `{state}` is missing a concrete `step`",
                    "fix": "add a concrete `step` or change `state` to `later`/`done`/`reference`",
                })
        area = fm.get("area")
        if allowed_areas and (not isinstance(area, str) or norm_key(area) not in allowed_areas):
            rule_drift.append({
                "path": f"{rel}/README.md",
                "issue": f"missing or unlisted area `{area}`",
                "fix": "use an allowed `area` or add it to AGENTS.md",
            })
        aliases = fm.get("aliases")
        aliases_norm = {norm_key(a) for a in aliases} if isinstance(aliases, list) else set()
        if norm_key(folder.name) not in aliases_norm:
            rule_drift.append({
                "path": f"{rel}/README.md",
                "issue": f"aliases missing folder name `{folder.name}`",
                "fix": f"add `{folder.name}` to `aliases`",
            })
        return fm

    if topics_root.is_dir():
        try:
            topic_dirs = sorted(topics_root.iterdir(), key=lambda p: p.name.casefold())
        except OSError as err:
            record_unreadable(err, topics_root)
            topic_dirs = []
        for topic in topic_dirs:
            if not topic.is_dir() or topic.is_symlink() or topic.name.startswith("."):
                continue
            t_rel = str(topic.relative_to(vault))
            if is_under_any(t_rel, off_limits):
                continue

            for n_issue in check_folder_name(topic.name):
                rule_drift.append({
                    "path": t_rel,
                    "issue": f"topic {n_issue}",
                    "fix": "rename the topic folder to a clean human name",
                })

            try:
                topic_entries = sorted(topic.iterdir(), key=lambda p: p.name.casefold())
            except OSError as err:
                record_unreadable(err, topic)
                continue

            fm = check_entry_readme(topic, required=True)

            # Stalled active/waiting topic check
            if fm.get("state") in ("active", "waiting"):
                last_date = latest_topic_activity(topic, vault, off_limits, on_error=record_unreadable)
                if last_date is not None:
                    age_days = (today - last_date).days
                    if age_days >= stalled_topic_days:
                        hygiene.append({
                            "path": t_rel,
                            "issue": f"stalled `{fm.get('state')}` topic (no updates for {age_days} days)",
                            "fix": "refresh `step`, move to `state: later`, or mark `state: done`",
                        })

            # Direct files count (crowded root) & subfolder coverage in README.md
            direct_files = [
                f for f in topic_entries
                if f.is_file() and not f.name.startswith(".") and f.name not in ("README.md", "log.md")
            ]
            if len(direct_files) > 12:
                hygiene.append({
                    "path": t_rel,
                    "issue": f"crowded topic root ({len(direct_files)} files)",
                    "fix": "propose grouping notes into subfolders by subject",
                })

            readme_text_nfc = ""
            if (topic / "README.md").is_file():
                try:
                    readme_text_nfc = unicodedata.normalize("NFC", (topic / "README.md").read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass

            for sub in topic_entries:
                if not sub.is_dir() or sub.is_symlink() or sub.name.startswith("."):
                    continue
                sub_rel = str(sub.relative_to(vault))
                if is_under_any(sub_rel, off_limits):
                    continue
                if norm_key(sub.name) in ("raw", "archive"):
                    continue
                if norm_key(sub_rel) in stream_paths_norm:
                    continue
                # Episode check if subfolder has README.md with topic properties
                if (sub / "README.md").is_file():
                    check_entry_readme(sub, required=False)
                if readme_text_nfc and unicodedata.normalize("NFC", sub.name) not in readme_text_nfc:
                    hygiene.append({
                        "path": f"{t_rel}/README.md",
                        "issue": f"subfolder/episode `{sub.name}` is not mentioned in topic README.md",
                        "fix": f"list `{sub.name}` in {t_rel}/README.md",
                    })

    # 5. Walk vault for log.md with frontmatter, parallel copies, and disconnected symlinks
    #    Skip <Archive>/, raw/, and archive/ subfolders (immutable or archived material).
    for current, dirs, files in os.walk(vault, followlinks=False, onerror=record_unreadable):
        base = Path(current)
        rel_base = "" if base == vault else str(base.relative_to(vault))
        if rel_base and (is_under_any(rel_base, off_limits) or is_under_any(rel_base, [archive_dir_name])):
            dirs[:] = []
            continue

        keep_dirs = []
        for dname in sorted(dirs):
            if dname.startswith("."):
                continue
            dpath = base / dname
            drel = str(dpath.relative_to(vault))
            if is_under_any(drel, off_limits):
                continue
            if dpath.is_symlink():
                if not dpath.exists() and norm_key(drel) not in external_links_norm:
                    hygiene.append({
                        "path": drel,
                        "issue": "symlink is disconnected (target unreachable)",
                        "fix": "check external target or remove stale symlink",
                    })
                continue
            if norm_key(dname) in ("raw", "archive") or is_under_any(drel, [archive_dir_name]):
                continue
            keep_dirs.append(dname)
        dirs[:] = keep_dirs

        for fname in sorted(files):
            if fname.startswith("."):
                continue
            fpath = base / fname
            frel = str(fpath.relative_to(vault))
            if is_under_any(frel, off_limits):
                continue
            if fpath.is_symlink():
                if not fpath.exists():
                    hygiene.append({
                        "path": frel,
                        "issue": "symlink is disconnected (target unreachable)",
                        "fix": "check target or remove stale symlink",
                    })
                continue
            if fname == "log.md":
                has_fm, _ = parse_frontmatter(fpath)
                if has_fm:
                    rule_drift.append({
                        "path": frel,
                        "issue": "log.md has frontmatter properties",
                        "fix": "remove frontmatter from log.md",
                    })
            if PARALLEL_COPY_RE.search(fname):
                rule_drift.append({
                    "path": frel,
                    "issue": "parallel copy or backup file beside note",
                    "fix": "merge into the canonical note and move previous version to topic archive/ if needed",
                })

    # 6. Stale inbox items
    inbox_root = vault / inbox_dir_name
    if not is_under_any(inbox_dir_name, off_limits) and inbox_root.is_dir():
        cutoff = dt.datetime.now().timestamp() - stale_inbox_days * 86400
        for current, dirs, files in os.walk(inbox_root, followlinks=False, onerror=record_unreadable):
            base = Path(current)
            dirs[:] = [
                d for d in dirs if not d.startswith(".")
                and not is_under_any(str((base / d).relative_to(vault)), off_limits)
                and not (base / d).is_symlink()
            ]
            for fname in sorted(files):
                if fname.startswith("."):
                    continue
                fpath = base / fname
                if is_under_any(str(fpath.relative_to(vault)), off_limits) or fpath.is_symlink():
                    continue
                try:
                    mtime = fpath.stat().st_mtime
                except OSError:
                    continue
                if mtime < cutoff:
                    age_days = int((dt.datetime.now().timestamp() - mtime) // 86400)
                    hygiene.append({
                        "path": str(fpath.relative_to(vault)),
                        "issue": f"inbox item older than {stale_inbox_days} days ({age_days} days)",
                        "fix": "sort into a topic or ask the user where it goes",
                    })

    # 7. Broken pointers in memory/MEMORY.md and memory/USER.md
    rule_drift.extend(check_memory_pointers(vault, off_limits, is_child_vault=is_child_vault))

    return {
        "mode": "check",
        "vault": str(vault),
        "counts": {
            "rule_drift": len(rule_drift),
            "hygiene": len(hygiene),
            "not_checked": len(not_checked),
        },
        "rule_drift": rule_drift,
        "hygiene": hygiene,
        "not_checked": not_checked,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only survey and drift check for x9-personal-vault.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inspect = sub.add_parser("inspect", help="Survey one or more folders before setup.")
    p_inspect.add_argument("paths", nargs="+", type=Path)
    p_inspect.add_argument("--exclude", type=Path, action="append", default=[],
                           help="absolute file or folder to skip in all input roots (repeatable)")
    p_inspect.add_argument("--depth", type=int, default=3, help="Max tree depth (default: 3)")
    p_inspect.add_argument("--out", type=Path, default=None, help="File for the full JSON report (default: new temp dir; never inside an inspected folder)")
    p_inspect.add_argument("--max-read-mb", type=int, default=50, help="Size cap in MB for hashing/reading (default: 50)")

    p_check = sub.add_parser("check", help="Check a set-up vault for mechanical drift.")
    p_check.add_argument("vault", type=Path)
    p_check.add_argument("--stale-inbox-days", type=int, default=30)
    p_check.add_argument("--stalled-topic-days", type=int, default=45)

    args = parser.parse_args(argv)
    if args.cmd == "inspect":
        excluded = []
        for path in args.exclude:
            if not path.is_absolute() or path.resolve() == Path("/"):
                parser.error("--exclude requires an absolute file or folder below /")
            excluded.append(str(path.resolve()))
        report_file = resolve_report_path(args.out, args.paths)
        if is_under_any(str(report_file), excluded):
            parser.error("report file is inside an excluded path")
        report = cmd_inspect(args.paths, args.depth, args.max_read_mb, excluded)
        report_file.parent.mkdir(parents=True, exist_ok=True)
        report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        result = summarize_inspect(report, report_file)
    else:
        result = cmd_check(args.vault, args.stale_inbox_days, args.stalled_topic_days)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
