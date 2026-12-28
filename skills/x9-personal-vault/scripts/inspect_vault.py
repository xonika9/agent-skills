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
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote

from vault_report import report_path, write_report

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
        "scope_known": True,
    }

    if re.search(r"^### Layout\s*$", block, re.MULTILINE):
        layout = block.split("### Layout", 1)[1].split("\n### ", 1)[0]
        limits = re.findall(r"^- Off limits:[ \t]*(.*)$", layout, re.MULTILINE)
        cfg["scope_known"] = bool(limits) and all(
            re.fullmatch(r"none\.?|`[^`]+`(?:\s*,\s*`[^`]+`)*\.?", value.strip()) for value in limits
        )
        for label, value in re.findall(r"^- ([A-Za-z ]+):[ \t]*(.*)$", layout, re.MULTILINE):
            names = BACKTICK_PATH_RE.findall(value)
            field = label.lower() + "_dir"
            if field in cfg and len(names) == 1:
                cfg[field] = names[0].rstrip("/")
            elif label in ("Areas", "Off limits", "External links"):
                cfg[label.lower().replace(" ", "_")].extend(name.rstrip("/") for name in names)
            elif label == "Streams":
                for path, template in re.findall(r"`([^`]+)`\s*\(template\s*`([^`]+)`\)", value):
                    cfg["streams"].append({"path": path.rstrip("/"), "template": template.rstrip("/")})
        return cfg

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
        cfg["off_limits"].append(pm.group(1).rstrip("/"))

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


def parse_frontmatter(text: str) -> tuple[bool, dict[str, object]]:
    """Minimal YAML frontmatter parser for vault keys (state, step, area, stage, aliases)."""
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
        if re.search(r"'[^']+''|''[^']+'", raw) or re.search(r":\s*[>|][+0-9-]*\s*(?:#.*)?$", raw):
            raise ValueError("unsupported YAML quoting or block scalar")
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


def parse_template_stages(text: str) -> list[str]:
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
            if pref == "/":
                return True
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


class CheckScope:
    """Filter before listing, reading, or testing a pointer. Never descend through links."""

    def __init__(self, vault, excluded, targets, skipped):
        self.root = vault
        self.excluded = []
        self.targets = {Path(os.path.abspath(vault / p)) for p in targets}
        self.skipped = skipped
        self.exclude(excluded)
        # Match an absolute CLI exclusion even if the vault was opened via an alias.
        self.excluded.extend(str(Path(p).resolve()) for p in excluded if Path(p).is_absolute())

    def exclude(self, paths):
        for raw in paths:
            path = Path(os.path.abspath(self.root / raw))
            self.excluded.append(str(path))
            self.skip(f"off-limits path `{raw}`", "excluded by the vault or command line")

    def skip(self, check, reason):
        self.skipped.append({"check": check, "reason": reason})

    def allowed(self, path, *, leaf_link=False, external=False):
        if ".." in path.parts or is_under_any(str(path), self.excluded):
            return False
        if self.root in path.parents or path == self.root:
            base = self.root
        elif external:
            base = self.root.parent if self.root.parent in path.parents else Path(path.anchor)
        else:
            return False
        for part in path.relative_to(base).parts:
            base = base / part
            if base == path and leaf_link:
                break
            if base.is_symlink():
                return False
        return True

    def read(self, path, *, parent=False):
        if not self.allowed(path, external=parent):
            self.skip(str(path), "outside scope, excluded or linked")
            return None
        try:
            return path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as err:
            self.skip(str(path), str(err))
            return None

    def entries(self, folder, *, links=False):
        if not self.allowed(folder):
            return []
        try:
            entries = [p for p in folder.iterdir() if not p.name.startswith(".")
                       and self.allowed(p, leaf_link=links)]
            return sorted(entries, key=lambda p: p.name.casefold())
        except OSError as err:
            rel = folder.relative_to(self.root)
            check = f"unreadable folder `{rel}`"
            if not any(row["check"] == check for row in self.skipped):
                self.skip(check, str(err))
            return []

    def walk(self, folder, *, skip=(), links=False):
        pending = [folder]
        while pending:
            for entry in self.entries(pending.pop(), links=links):
                if entry.is_symlink() or entry.is_file():
                    yield entry
                elif entry.is_dir() and norm_key(entry.name) not in skip:
                    pending.append(entry)

    def exists(self, path):
        path = Path(os.path.abspath(path))
        if self.allowed(path, external=path in self.targets):
            return path.exists()
        return None


def latest_activity(scope, folder):
    dates = []
    log = folder / "log.md"
    if scope.allowed(log) and log.is_file():
        for match in LOG_DATE_RE.finditer(scope.read(log) or ""):
            try:
                dates.append(dt.date.fromisoformat(match.group(1)))
            except ValueError:
                continue
    for path in scope.walk(folder):
        try:
            dates.append(dt.date.fromtimestamp(path.stat().st_mtime))
        except OSError as err:
            scope.skip(str(path), str(err))
    return max(dates, default=None)


def check_memory_pointers(scope, is_child):
    vault = scope.root
    known = {norm_key(p.name) for p in scope.entries(vault) if p.is_dir()}
    for name in ("MEMORY.md", "USER.md"):
        mem_rel = f"memory/{name}"
        path = vault / mem_rel
        if not scope.allowed(path) or not path.is_file():
            continue
        text = scope.read(path) or ""
        candidates = set()
        for match in MARKDOWN_LINK_RE.finditer(text):
            target = unquote(match.group(1).strip().strip("<>").split("#", 1)[0]).strip()
            if target and not re.match(r"^[a-z]+:", target, re.IGNORECASE):
                candidates.add(target)
        for token in BACKTICK_PATH_RE.findall(text):
            token = token.strip()
            if token.startswith(("http://", "https://")) or any(ch in token for ch in "<>*"):
                continue
            if (token.endswith((".md", "/")) or token.startswith(("./", "../", "/"))
                    or "/" in token and norm_key(token.split("/", 1)[0]) in known):
                candidates.add(token)

        for raw in sorted(candidates):
            if is_child and norm_key(raw.rstrip("/")) == norm_key(vault.name):
                continue
            options = [path.parent / raw]
            if not raw.startswith(("./", "../")):
                options.append(vault / raw)
                if is_child and norm_key(raw.split("/", 1)[0]) not in known:
                    options.append(vault.parent / raw)
            results = [scope.exists(p) for p in options]
            if True in results:
                continue
            if None in results:
                scope.skip(f"pointer in {mem_rel}", "target outside scope, excluded or linked")
            else:
                yield {"path": mem_rel, "issue": f"pointer target does not exist: `{raw}`",
                       "fix": f"update or remove the stale pointer in {mem_rel}"}


def cmd_check(vault: Path, stale_inbox_days: int, stalled_topic_days: int,
              excluded=(), parent_context=False, targets=()) -> dict:
    vault = vault.expanduser().resolve()
    drift, hygiene, skipped = [], [], []
    scope = CheckScope(vault, excluded, targets, skipped)
    scope.skip("x9-okf-docs validation", "owned by x9-okf-docs; run separately")

    def report():
        rows = {"rule_drift": drift, "hygiene": hygiene, "not_checked": skipped}
        return {"mode": "check", "vault": str(vault), "counts": {k: len(v) for k, v in rows.items()}, **rows}

    def finding(path, issue, fix, group=drift):
        group.append({"path": str(path.relative_to(vault)), "issue": issue, "fix": fix})

    if not scope.allowed(vault):
        return report()
    if not vault.is_dir():
        return {"mode": "check", "vault": str(vault), "error": "vault directory not found"}

    agents = vault / "AGENTS.md"
    if scope.allowed(agents) and not agents.is_file():
        finding(agents, "missing AGENTS.md", "verify the target and its installation")
        return report()
    text = scope.read(agents)
    if text is None:
        return report()
    block = extract_block(text)
    if block is None:
        finding(agents, "missing, reversed or duplicate x9-personal-vault markers in AGENTS.md",
                "verify the target and restore one marked block before updating")
        return report()
    cfg = parse_vault_block(block)
    scope.exclude(cfg["off_limits"])
    folders = ("topics_dir", "inbox_dir", "archive_dir", "system_dir")
    for key in (*folders, "chronicle_dir"):
        if cfg[key] and ("/" in cfg[key] or cfg[key] in (".", "..")):
            cfg[key] = None
        if not cfg[key] and (key in folders or "### Daily memory" in block):
            scope.skip(f"block folder name `{key}`", "could not parse from AGENTS.md")
    areas = {norm_key(a) for a in cfg["areas"]}
    if not areas:
        scope.skip("topic `area` values against block list", "could not parse allowed values from AGENTS.md")
    complete = all(cfg[key] for key in folders) and ("### Daily memory" not in block or cfg["chronicle_dir"])
    if not complete:
        scope.skip("vault root", "incomplete layout; verify folder names and exclusions")
        if not any(cfg[key] for key in folders):
            return report()
    if not cfg["scope_known"]:
        scope.skip("vault contents", "cannot determine exclusions from Layout")
        return report()

    is_child = False
    if parent_context and vault.parent != vault:
        parent_agents = vault.parent / "AGENTS.md"
        pointer = extract_block(scope.read(parent_agents, parent=True) or "")
        name = norm_key(vault.name)
        is_child = any(f"`{name}/{suffix}`" in norm_key(pointer or "") for suffix in ("", "agents.md"))
    marker = vault / ".obsidian"
    parent_marker = vault.parent / ".obsidian"
    has_obsidian = (scope.allowed(marker) and marker.is_dir()) or (
        is_child and scope.allowed(parent_marker, external=True) and parent_marker.is_dir())
    if has_obsidian:
        scope.skip("x9-obsidian link audit", "owned by x9-obsidian; run separately")

    allowed_root = {norm_key(name) for name in ("AGENTS.md", "CLAUDE.md", "memory", *(cfg[k] for k in folders if cfg[k]))}
    if cfg["chronicle_dir"]:
        chronicle = vault / cfg["chronicle_dir"]
        allowed_root.add(norm_key(chronicle.name))
        if scope.allowed(chronicle) and not chronicle.is_dir():
            finding(chronicle, "declared Chronicle folder is missing or not a directory",
                    "verify the configured location before creating a folder")
    home_allowed = has_obsidian
    root_entries = scope.entries(vault, links=True) if complete else ()
    for entry in root_entries:
        if norm_key(entry.name) in allowed_root:
            continue
        if home_allowed and not entry.is_symlink() and entry.suffix.lower() == ".md" and entry.is_file():
            home_allowed = False
            continue
        finding(entry, "item in vault root outside the model",
                f"move into {cfg['topics_dir']}/, {cfg['archive_dir']}/, or {cfg['system_dir']}/")

    def check_link(path, declared):
        target = path.parent / os.readlink(path)
        reachable = scope.exists(target)
        if reachable is None:
            scope.skip(f"target of `{path.relative_to(vault)}`", "outside scope, excluded or linked")
        elif not reachable:
            finding(path, "external link is disconnected" if declared else "symlink is disconnected",
                    "check the target or connect the volume; do not recreate the folder", hygiene)
            scope.skip(f"contents of `{path.relative_to(vault)}`", "link is disconnected")

    external = {vault / rel for rel in cfg["external_links"]}
    for link in sorted(external):
        if not scope.allowed(link, leaf_link=True):
            scope.skip("external link", "outside scope or excluded")
        elif link.is_symlink():
            check_link(link, True)
        else:
            finding(link, "external link declared in AGENTS.md is missing", "verify the configured link")

    def entry_note(folder, role):
        readme = folder / "README.md"
        if not scope.allowed(readme):
            scope.skip(str(readme.relative_to(vault)), "excluded or linked")
            return {}, None
        if not readme.is_file():
            if role != "episode":
                finding(folder, f"{role} folder has no README.md", f"create {readme.name} from the {role} template")
            return {}, None
        text = scope.read(readme)
        if text is None:
            return {}, None
        try:
            _, fields = parse_frontmatter(text)
        except ValueError as err:
            scope.skip(str(readme.relative_to(vault)), str(err))
            return {}, None
        if role == "episode" and not ("state" in fields or "area" in fields):
            return {}, text
        aliases = fields.get("aliases")
        if not isinstance(aliases, list) or norm_key(folder.name) not in {norm_key(a) for a in aliases}:
            finding(readme, f"aliases missing folder name `{folder.name}`", f"add `{folder.name}` to `aliases`")
        if role != "stream item":
            state, step, area = (fields.get(k) for k in ("state", "step", "area"))
            if not isinstance(state, str) or state not in VALID_STATES:
                finding(readme, f"missing or unknown state `{state}`", f"set `state` to one of {', '.join(sorted(VALID_STATES))}")
            elif state in ("active", "waiting") and (
                    not isinstance(step, str) or not step.strip() or PLACEHOLDER_STEP_RE.match(step.strip())):
                finding(readme, f"state `{state}` is missing a concrete `step`", "add a concrete `step` or change `state`")
            if areas and (not isinstance(area, str) or norm_key(area) not in areas):
                finding(readme, f"missing or unlisted area `{area}`", "use an allowed `area` or add it to AGENTS.md")
        return fields, unicodedata.normalize("NFC", text)

    def stalled(folder, label, fix):
        last = latest_activity(scope, folder)
        if last is not None and (days := (dt.date.today() - last).days) >= stalled_topic_days:
            finding(folder, f"stalled {label} (no updates for {days} days)", fix, hygiene)

    streams = set()
    for stream in cfg["streams"]:
        folder, template = vault / stream["path"], vault / stream["template"]
        streams.add(norm_key(stream["path"]))
        if not scope.allowed(folder):
            scope.skip("stream", "outside scope, excluded or linked")
            continue
        if not folder.is_dir():
            finding(folder, "stream declared in AGENTS.md is missing on disk", "verify the stream location")
            continue
        stages = []
        if scope.allowed(template) and not template.is_file():
            finding(template, "stream template declared in AGENTS.md is missing", "create a template with an ordered stage list")
        else:
            stages = parse_template_stages(scope.read(template) or "")
        if not stages:
            scope.skip(f"stages of `{stream['path']}`", "no readable ordered stage list")
        for item in scope.entries(folder):
            if not item.is_dir():
                continue
            for issue in check_folder_name(item.name):
                finding(item, f"stream item {issue}", "rename the item folder")
            fields, text = entry_note(item, "stream item")
            if not stages or text is None:
                continue
            stage = fields.get("stage")
            if stage not in stages:
                finding(item / "README.md", f"invalid or missing stage `{stage}` (expected one of {', '.join(stages)})",
                        "set `stage` to a value from the stream template")
            elif stage != stages[-1]:
                stalled(item, f"stream item at `{stage}`", "review the next stage or confirm the current one")

    topics = cfg["topics_dir"] and vault / cfg["topics_dir"]
    if topics and scope.allowed(topics) and topics.is_dir():
        for topic in scope.entries(topics):
            if not topic.is_dir():
                continue
            for issue in check_folder_name(topic.name):
                finding(topic, f"topic {issue}", "rename the topic folder")
            entries = scope.entries(topic)
            if not entries and not os.access(topic, os.R_OK):
                continue
            fields, text = entry_note(topic, "topic")
            if fields.get("state") in ("active", "waiting"):
                stalled(topic, f"`{fields['state']}` topic", "refresh `step` or change `state`")
            count = sum(p.is_file() and p.name not in ("README.md", "log.md") for p in entries)
            if count > 12:
                finding(topic, f"crowded topic root ({count} files)", "propose grouping notes by subject", hygiene)
            for sub in entries:
                if not sub.is_dir() or norm_key(sub.name) in ("raw", "archive"):
                    continue
                if norm_key(str(sub.relative_to(vault))) in streams:
                    continue
                entry_note(sub, "episode")
                if text and unicodedata.normalize("NFC", sub.name) not in text:
                    finding(topic / "README.md", f"subfolder/episode `{sub.name}` is not mentioned in topic README.md",
                            f"list `{sub.name}` in the topic README.md", hygiene)

    if not cfg["archive_dir"]:
        scope.skip("logs, parallel copies and links", "unknown archive location")
    skip = {"raw", "archive", norm_key(cfg["archive_dir"] or "")}
    paths = scope.walk(vault, skip=skip, links=True) if cfg["archive_dir"] else ()
    for path in paths:
        if path.is_symlink():
            if path not in external:
                check_link(path, False)
            continue
        if path.name == "log.md":
            text = scope.read(path)
            if text and re.match(r"^---\s*$", text.splitlines()[0]) and "---" in text.splitlines()[1:]:
                finding(path, "log.md has frontmatter properties", "remove frontmatter from log.md")
        if PARALLEL_COPY_RE.search(path.name):
            finding(path, "parallel copy or backup file beside note", "merge into the canonical note and archive previous versions")

    inbox = cfg["inbox_dir"] and vault / cfg["inbox_dir"]
    if inbox and scope.allowed(inbox) and inbox.is_dir():
        now = dt.datetime.now().timestamp()
        for path in scope.walk(inbox):
            try:
                age = now - path.stat().st_mtime
            except OSError as err:
                scope.skip(str(path), str(err))
                continue
            if age > stale_inbox_days * 86400:
                finding(path, f"inbox item older than {stale_inbox_days} days ({int(age // 86400)} days)",
                        "sort into a topic or ask the user where it goes", hygiene)
    drift.extend(check_memory_pointers(scope, is_child))
    return report()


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
    p_check.add_argument("--exclude", type=Path, action="append", default=[], help="additional path to skip (absolute or vault-relative)")
    p_check.add_argument("--parent-context", action="store_true", help="check parent AGENTS.md pointer and .obsidian marker")
    p_check.add_argument("--allow-target", type=Path, action="append", default=[], help="external path authorized for existence checks only")
    p_check.add_argument("--out", type=Path, help="new file outside the vault for the full JSON report")
    p_check.add_argument("--stale-inbox-days", type=int, default=30)
    p_check.add_argument("--stalled-topic-days", type=int, default=45)

    args = parser.parse_args(argv)
    if args.cmd == "inspect":
        excluded = []
        for path in args.exclude:
            if not path.is_absolute() or path.resolve() == Path("/"):
                parser.error("--exclude requires an absolute file or folder below /")
            excluded.append(str(path.resolve()))
        try:
            report_file = report_path(args.out, args.paths)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if is_under_any(str(report_file), excluded):
            parser.error("report file is inside an excluded path")
        report = cmd_inspect(args.paths, args.depth, args.max_read_mb, excluded)
        result = summarize_inspect(report, report_file)
    else:
        try:
            report_file = report_path(args.out, [args.vault]) if args.out else None
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if report_file and is_under_any(str(report_file), [str((args.vault / p).resolve()) for p in args.exclude]):
            parser.error("report file is inside an excluded path")
        report = cmd_check(args.vault, args.stale_inbox_days, args.stalled_topic_days,
                           args.exclude, args.parent_context, args.allow_target)
        result = report if not report_file else {
            "report_file": str(report_file), **{k: v for k, v in report.items() if k in ("mode", "vault", "counts", "error")}
        }
    if report_file:
        try:
            write_report(report_file, report)
        except OSError as exc:
            parser.error(f"cannot write --out: {exc}")

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
