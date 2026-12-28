#!/usr/bin/env python3
"""Shared scope, parsing, and field rules for the x9 OKF contract."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import date
from pathlib import Path

from okf_yaml import inspect_many, inspect_yaml

BOM = b"\xef\xbb\xbf"
RESERVED_FILES = {"index.md", "log.md"}
INSTRUCTION_KEYS = {"agents.md", "claude.md", "gemini.md"}
DEFAULT_EXCLUDES = {
    "raw", "transcripts", "summaries", "artifacts", "archive", "node_modules",
    "dist", "build", "vendor",
}
INVENTORY_VERSION = 5
POLICY_FILE = ".x9-okf.json"
POLICY_KEYS = {"include", "exclude", "include_readme", "keep_fields", "types"}
FIELDS = ("type", "title", "description", "tags")
REQUIRED = FIELDS
RETIRED_OKF_FIELDS = (
    "generated",
    "timestamp",
    "verified",
    "status",
    "stale_after",
    "sources",
    "usage_window",
    "resource",
    "superseded_by",
)
ROOT_INDEX_KEYS = {"okf_version", "title", "description", "license"}
OKF_STATUS_VALUES = {"draft", "stable", "deprecated"}
MAX_TAGS = 5
MAX_DESCRIPTION_CHARS = 200
TAG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
DATE_HEADING_RE = re.compile(r"(?m)^##[ \t]+(.+?)[ \t]*\r?$")
LOG_DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:$|[\s:]+.+)")
DATE_LIKE_RE = re.compile(r"^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}\b")
PLACEHOLDER_DESC_RE = re.compile(
    r"^(?:todo|tbd|n/?a|none|wip|\.{2,}|…+|no description(?: available)?)$",
    re.IGNORECASE,
)
TEMPLATE_MARKER_RE = re.compile(r"\{\{.+?\}\}")
MARKDOWN_DESC_RE = re.compile(
    r"\[[^\]]+\]\([^)\s]+\)|(?<![\w/])\*\*(?![\s/*])[^*]+(?<![\s/*])\*\*(?![\w/])"
)
BOILERPLATE_DESC_RE = re.compile(
    r"^(?:(?:this (?:document|page|file|note) (?:describes|explains|covers|contains|is)|"
    r"этот документ (?:описывает|объясняет|содержит))\b|"
    r"(?:reference|tutorial|guide|how-to)\s*[-–—:])",
    re.IGNORECASE,
)


def nfc(text: str):
    return unicodedata.normalize("NFC", text)


def name_key(text: str):
    """Comparison key that ignores case and Unicode composition."""
    return nfc(text).casefold()


def rel_key(rel: str):
    parts = [part for part in nfc(rel).replace("\\", "/").split("/") if part not in ("", ".")]
    return "/".join(name_key(part) for part in parts)


class Scope:
    def __init__(self, root: Path, excludes, include_readme: bool, policy_path, includes=(), keep_fields=(), types=()):
        self.root = root
        self.includes = {rel_key(item) for item in includes if rel_key(item)}
        self.include_readme = include_readme
        self.policy_path = policy_path
        self.keep_fields = {name_key(item) for item in keep_fields}
        self.types = {nfc(item) for item in types}
        self.names = {name_key(item) for item in DEFAULT_EXCLUDES}
        self.paths = set()
        self.explicit_names = set()
        for item in excludes:
            key = rel_key(item)
            if not key:
                continue
            if "/" in item.replace("\\", "/"):
                self.paths.add(key)
            else:
                self.names.add(key)
                self.explicit_names.add(key)

    def excluded_dir(self, rel_parts):
        key = "/".join(name_key(part) for part in rel_parts)
        if any(key == path or key.startswith(path + "/") for path in self.paths):
            return True
        if name_key(rel_parts[-1]) in self.explicit_names:
            return True
        on_include = any(
            key == path or key.startswith(path + "/") or path.startswith(key + "/") for path in self.includes
        )
        if self.includes and not on_include:
            return True
        explicit = any(key == path or path.startswith(key + "/") for path in self.includes)
        if not explicit and (rel_parts[-1].startswith(".") or name_key(rel_parts[-1]) in self.names):
            return True
        return False

    def excluded_file(self, rel_parts):
        key = "/".join(name_key(part) for part in rel_parts)
        return name_key(rel_parts[-1]) in self.names or key in self.paths

    def included_file(self, rel_parts):
        if not self.includes:
            return True
        if self.include_readme and len(rel_parts) == 1 and name_key(rel_parts[0]) == "readme.md":
            return True
        key = "/".join(name_key(part) for part in rel_parts)
        return any(key.startswith(path + "/") for path in self.includes)

    def describe(self):
        source = self.policy_path.name if self.policy_path else "defaults"
        readme = "README.md included" if self.include_readme else "README.md excluded"
        return f"scope: {source}; {readme}"


def load_scope(root: Path):
    policy_path = root / POLICY_FILE
    excludes = []
    include_readme = False
    keep_fields = []
    types = []
    if policy_path.is_symlink():
        raise SystemExit(f"{POLICY_FILE} must be a regular file, not a link")
    if policy_path.is_file():
        try:
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SystemExit(f"cannot read {POLICY_FILE}: {exc}") from None
        if not isinstance(policy, dict) or set(policy) - POLICY_KEYS:
            allowed = ", ".join(sorted(POLICY_KEYS))
            raise SystemExit(f"{POLICY_FILE} may contain only {allowed}")
        for key in ("include", "exclude"):
            value = policy.get(key, [])
            if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                raise SystemExit(f"{POLICY_FILE}: '{key}' must be a list of folder names or paths")
            for item in value:
                if not item.strip() or not rel_key(item):
                    raise SystemExit(f"{POLICY_FILE}: '{key}' contains an empty or root-level entry: {item!r}")
        for key in ("keep_fields", "types"):
            value = policy.get(key, [])
            if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
                raise SystemExit(f"{POLICY_FILE}: '{key}' must be a list of non-empty strings")
        listed = policy.get("exclude", [])
        includes = policy.get("include", [])
        keep_fields = policy.get("keep_fields", [])
        types = policy.get("types", [])
        if not isinstance(policy.get("include_readme", False), bool):
            raise SystemExit(f"{POLICY_FILE}: 'include_readme' must be true or false")
        excludes.extend(listed)
        include_readme = policy.get("include_readme", False)
    else:
        policy_path = None
        includes = []
    return Scope(root, excludes, include_readme, policy_path, includes, keep_fields, types)


def markdown_files(scope: Scope):
    """Return {nfc relative path: Path} for Markdown files in scope; links are never followed."""
    found = {}
    seen = {}

    def register(path):
        rel = nfc(path.relative_to(scope.root).as_posix())
        previous = seen.get(rel)
        if previous is not None and previous != path:
            raise SystemExit(f"ambiguous Unicode-normalized path: {previous} and {path}")
        seen[rel] = path
        return rel

    for current, dirs, files in os.walk(scope.root, followlinks=False):
        base = Path(current)
        rel_base = [nfc(part) for part in base.relative_to(scope.root).parts]
        dirs[:] = sorted(
            name for name in dirs
            if not (base / name).is_symlink() and not scope.excluded_dir(rel_base + [nfc(name)])
        )
        for name in dirs:
            register(base / name)
        for name in sorted(files):
            path = base / name
            if (
                not name.lower().endswith(".md")
                or name.startswith(".")
                or path.is_symlink()
                or name.casefold() in INSTRUCTION_KEYS
                or (name.casefold() == "readme.md" and not scope.include_readme)
                or not scope.included_file(rel_base + [nfc(name)])
                or scope.excluded_file(rel_base + [nfc(name)])
            ):
                continue
            found[register(path)] = path
    return dict(sorted(found.items()))


def partition(files: dict):
    concepts = {rel: path for rel, path in files.items() if path.name.casefold() not in RESERVED_FILES}
    reserved = {rel: path for rel, path in files.items() if path.name.casefold() in RESERVED_FILES}
    return concepts, reserved


def root_relative(root: Path, raw: str):
    """Accept a path relative to the root, relative to the current folder, or absolute."""
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        if (root / candidate).exists() or not (Path.cwd() / candidate).exists():
            return raw
        candidate = Path.cwd() / candidate
    roots = [root]
    resolved_root = root.resolve()
    if resolved_root != root:
        roots.append(resolved_root)
    candidates = [Path(os.path.abspath(candidate))]
    resolved_parent = candidate.parent.resolve() / candidate.name
    if resolved_parent != candidates[0]:
        candidates.append(resolved_parent)
    for base in candidates:
        for target_root in roots:
            try:
                return base.relative_to(target_root).as_posix()
            except ValueError:
                continue
    for base in candidates:
        for ancestor in base.parents:
            try:
                if os.path.samefile(ancestor, resolved_root):
                    return base.relative_to(ancestor).as_posix()
            except OSError:
                continue
    return str(candidate)


def names_other_entry(literal: Path, path: Path):
    """True when the path as written exists and is not the matched file; links are not followed."""
    try:
        return not os.path.samestat(os.lstat(literal), os.lstat(path))
    except OSError:
        return False


def resolve_named(files: dict, names, root: Path, *, reject_duplicates=False):
    """Map user-supplied paths to scoped files, ignoring case and Unicode form.

    Where case or Unicode variants are separate files (Linux), an existing path never selects its variant.
    """
    index = {}
    for rel in files:
        index.setdefault(rel_key(rel), []).append(rel)
    resolved = {}
    for raw in names:
        rel = root_relative(root, raw)
        matches = index.get(rel_key(rel), [])
        if not matches:
            raise SystemExit(f"not an OKF document in scope (paths are relative to {root}): {raw}")
        if len(matches) > 1:
            raise SystemExit(f"ambiguous path, several files differ only by case: {raw}")
        if names_other_entry(root / rel, files[matches[0]]):
            raise SystemExit(f"not an OKF document in scope, and not the same file as {matches[0]}: {raw}")
        if reject_duplicates and matches[0] in resolved:
            raise SystemExit(f"manifest names the same document twice: {matches[0]}")
        resolved[matches[0]] = None
    return list(resolved)


def load_inventory(path: Path, root: Path):
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"cannot read inventory: {exc}") from None
    files = raw.get("files") if isinstance(raw, dict) else None
    valid = (
        isinstance(files, dict)
        and raw.get("version") == INVENTORY_VERSION
        and len({nfc(rel) for rel in files}) == len(files)
        and all(
            isinstance(record, dict)
            and all(isinstance(record.get(key), str) and re.fullmatch(r"[0-9a-f]{64}", record[key])
                    for key in ("file_sha256", "body_sha256"))
            and isinstance(record.get("bom"), bool)
            and isinstance(record.get("line_endings"), dict)
            and all(type(record["line_endings"].get(key)) is int for key in ("cr", "lf", "crlf"))
            for record in files.values()
        )
    )
    if not valid:
        raise SystemExit(f"unsupported inventory; recreate it with --inventory-out (format {INVENTORY_VERSION})")
    if "root" in raw and raw["root"] != str(root.resolve()):
        raise SystemExit("inventory belongs to a different root; recreate it with --inventory-out")
    return {nfc(rel): record for rel, record in files.items()}


def split_document(data: bytes):
    bom = data.startswith(BOM)
    raw = data[len(BOM):] if bom else data
    lines = raw.splitlines(keepends=True)
    if not lines or lines[0].rstrip(b"\r\n") != b"---":
        return None, raw, bom, "missing"
    end = next(
        (index for index, line in enumerate(lines[1:], 1) if line.rstrip(b"\r\n") == b"---"),
        None,
    )
    if end is None:
        return None, raw, bom, "unclosed frontmatter"
    header_bytes = b"".join(lines[1:end])
    if b"\x00" in header_bytes:
        return None, raw, bom, "null bytes in frontmatter"
    header = header_bytes.decode("utf-8", errors="strict")
    body = b"".join(lines[end + 1:])
    return header, body, bom, None


def parse_headers(headers):
    """Read many headers with one YAML process; each item is (result, error)."""
    return inspect_many(headers)


def line_endings(data: bytes):
    crlf = data.count(b"\r\n")
    return {"crlf": crlf, "lf": data.count(b"\n") - crlf, "cr": data.count(b"\r") - crlf}


def has_mixed_eol(data: bytes) -> bool:
    counts = line_endings(data)
    return sum(1 for count in counts.values() if count > 0) > 1


def field_issue(key: str, value, date_keys=()):
    """Return the problem with one contract field value, or None."""
    if key in ("type", "title", "description"):
        if key in date_keys:
            return f"{key} must be a quoted string, not an unquoted date"
        if not isinstance(value, str) or not value.strip():
            return f"{key} must be a non-empty string"
        if key == "description" and ("\n" in value or "\r" in value):
            return "description must be one line"
        return None
    if key == "tags":
        if isinstance(value, str) and "," in value:
            return "tags must be a YAML list, not a comma-separated string (OKF reads a scalar as one tag)"
        if not isinstance(value, list) or not value:
            return "tags must be a non-empty list"
        if len(value) > MAX_TAGS:
            return f"tags must contain at most {MAX_TAGS} values"
        if any(isinstance(tag, bool) for tag in value):
            return "tags: a bare yes, no, on, or off is read as true or false; quote it or choose another word"
        if any(not isinstance(tag, str) or not TAG_RE.fullmatch(tag) for tag in value):
            return "tags must be English kebab-case words, such as health or video-ideas"
        if len(set(value)) != len(value):
            return "tags must be unique"
        return None
    raise ValueError(f"not a contract field: {key}")


def validate_fields(fields: dict, date_keys=()):
    issues = [f"missing {key}" for key in REQUIRED if key not in fields]
    for key in FIELDS:
        if key in fields:
            issue = field_issue(key, fields[key], date_keys=date_keys)
            if issue:
                issues.append(issue)
    return issues


def warning_issues(fields: dict, scope: Scope):
    """Return non-blocking advisory warnings for one valid or partially valid header."""
    warnings = []
    for key in RETIRED_OKF_FIELDS:
        if key in fields and name_key(key) not in scope.keep_fields:
            warnings.append(f"retired OKF field '{key}' (remove it or list it in {POLICY_FILE} keep_fields)")
    if "status" in fields and "status" in scope.keep_fields:
        status = fields["status"]
        if not isinstance(status, str) or status not in OKF_STATUS_VALUES:
            warnings.append("status should be 'draft', 'stable', or 'deprecated'")
    if "superseded_by" in fields and "superseded_by" in scope.keep_fields and fields.get("status") != "deprecated":
        warnings.append("superseded_by pairs only with status: 'deprecated'")
    for key in fields:
        lowered = key.casefold()
        if key not in FIELDS and (lowered in FIELDS or lowered == "tag"):
            canonical = "tags" if lowered == "tag" else lowered
            warnings.append(f"non-canonical key '{key}' (contract uses '{canonical}')")
    doc_type = fields.get("type")
    if scope.types and isinstance(doc_type, str) and nfc(doc_type) not in scope.types:
        warnings.append(f"type '{doc_type}' is not in {POLICY_FILE} types")
    desc = fields.get("description")
    if isinstance(desc, str) and desc.strip():
        stripped = desc.strip()
        if PLACEHOLDER_DESC_RE.match(stripped):
            warnings.append("description looks like a placeholder")
        title = fields.get("title")
        if isinstance(title, str) and stripped.casefold() == title.strip().casefold():
            warnings.append("description repeats title")
        if len(stripped) > MAX_DESCRIPTION_CHARS:
            warnings.append(f"description is {len(stripped)} characters (aim for {MAX_DESCRIPTION_CHARS} or fewer)")
        if TEMPLATE_MARKER_RE.search(stripped):
            warnings.append("description contains unrendered template syntax '{{...}}'")
        if MARKDOWN_DESC_RE.search(stripped):
            warnings.append("description should be plain text without Markdown formatting")
        if BOILERPLATE_DESC_RE.match(stripped):
            warnings.append("description starts with boilerplate or a label prefix")
    tags = fields.get("tags")
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and not re.search(r"[a-z]", tag):
                warnings.append(
                    f"tag '{tag}' needs an ASCII letter (add a word prefix such as 'year-{tag}')"
                )
    return warnings


def corpus_warnings(tag_counts: dict, type_variants: dict):
    """Return corpus-level advisory warnings as (subject, message) tuples."""
    warnings = []
    for variants in type_variants.values():
        if len(variants) > 1:
            warnings.append(("corpus", f"type casing drift: {', '.join(sorted(variants))}"))
    by_joined = {}
    for tag in sorted(tag_counts):
        by_joined.setdefault(tag.replace("-", ""), []).append(tag)
    for group in by_joined.values():
        if len(group) > 1:
            warnings.append(("corpus", f"similar tags (hyphenation): {', '.join(group)}"))
    for tag in sorted(tag_counts):
        if len(tag) >= 3 and not tag.endswith("s") and f"{tag}s" in tag_counts:
            warnings.append(("corpus", f"similar tags (singular/plural): {tag}, {tag}s"))
    return warnings


def validate_reserved(rel: str, data: bytes, scope: Scope | None = None):
    try:
        header, body, _, split_error = split_document(data)
    except UnicodeDecodeError as exc:
        return [f"frontmatter is not UTF-8: {exc}"], []
    issues, warnings = [], []
    try:
        text = body.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        issues.append(f"body is not UTF-8: {exc}")
        text = body.decode("utf-8", errors="replace")
    if rel.rsplit("/", 1)[-1].casefold() == "index.md":
        if split_error is None:
            result, error = inspect_yaml(header)
            if error:
                issues.append(error)
            else:
                fields = result["value"]
                date_keys = result.get("date_keys", ())
                is_bundle_root = "/" not in rel or (
                    scope is not None and rel_key(rel.rsplit("/", 1)[0]) in scope.includes
                )
                if not is_bundle_root:
                    if fields:
                        issues.append("a nested index.md must not have frontmatter")
                elif fields:
                    invalid_keys = [
                        key for key in fields
                        if key not in ROOT_INDEX_KEYS and not key.startswith("x-")
                    ]
                    if invalid_keys:
                        issues.append(
                            "root index.md frontmatter may hold only okf_version, title, description, license, or x-* keys"
                        )
                    if "okf_version" in fields and (
                        not isinstance(fields["okf_version"], str)
                        or "okf_version" in date_keys
                        or not fields["okf_version"].strip()
                    ):
                        issues.append('root index.md okf_version must be a quoted string, such as "0.3"')
                    for key in ("title", "description", "license"):
                        if key in fields and (
                            not isinstance(fields[key], str)
                            or key in date_keys
                            or not fields[key].strip()
                        ):
                            issues.append(f"root index.md {key} must be a non-empty string")
        elif split_error != "missing":
            issues.append(split_error)
        return issues, warnings
    if split_error is None:
        result, error = inspect_yaml(header)
        if error or result["value"]:
            issues.append("log.md must not have frontmatter")
    elif split_error != "missing":
        issues.append("log.md must not have frontmatter" if split_error == "unclosed frontmatter" else split_error)
    headings = DATE_HEADING_RE.findall(text)
    dates = []
    for heading in headings:
        match = LOG_DATE_PREFIX_RE.match(heading)
        if match:
            date_part = match.group(1)
            try:
                date.fromisoformat(date_part)
            except ValueError:
                issues.append(f"log.md heading is not a YYYY-MM-DD date: {heading}")
                return issues, warnings
            dates.append(date_part)
        elif DATE_LIKE_RE.match(heading):
            issues.append(f"log.md heading is not a YYYY-MM-DD date: {heading}")
            return issues, warnings
        else:
            warnings.append(f"log.md heading is not a YYYY-MM-DD date: {heading}")
    if dates != sorted(dates, reverse=True):
        issues.append("log.md dates must go newest first")
    return issues, warnings
