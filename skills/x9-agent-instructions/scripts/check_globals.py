#!/usr/bin/env python3
"""Verify shared personal core parity, harness byte budgets, and policy pointers."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python <3.11 fallback
    tomllib = None

START = b"<!-- BEGIN SHARED PERSONAL CORE -->"
END = b"<!-- END SHARED PERSONAL CORE -->"
LIMITS_PATH = Path(__file__).resolve().parent.parent / "references" / "harness-limits.json"

HOME_FILES = {
    "opencode": Path.home() / ".config/opencode/AGENTS.md",
    "claude": Path.home() / ".claude/CLAUDE.md",
    "codex": Path.home() / ".codex/AGENTS.md",
}
OPTIONAL_HOME_FILES = {
    "pi": Path.home() / ".pi/agent/AGENTS.md",
    "antigravity": Path.home() / ".gemini/AGENTS.md",
}
REPO_FILES = {
    "antigravity": "antigravity/AGENTS.md",
    "claude": "claude/CLAUDE.md",
    "codex": "codex/AGENTS.md",
    "opencode": "opencode/AGENTS.md",
    "pi": "pi/AGENTS.md",
}
SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".venv",
    "venv",
    "__pycache__",
    ".local",
    "vendor",
    "target",
    "fixtures",
    "__fixtures__",
    "testdata",
    "__snapshots__",
}
ARCHIVE_ROOT_DIRS = {"docs", "doc", "tests", "test", "evals", "audits", "artifacts"}
ARCHIVE_NESTED_DIRS = {"artifacts", "fixture"}

AT_IMPORT_RE = re.compile(r"(?<!\S)@((?:\\ |[^\s`<>\"'()])+)")
INLINE_CODE_RE = re.compile(r"(`+).+?\1")
AGY_INCLUDE_RE = re.compile(r"@\[[^\]]*\]\(([^)]+)\)")
GLOBAL_POLICY_REF_RE = re.compile(r"(?:~/\.agents/policies/|global-files/policies/)([A-Za-z0-9._/-]+\.md)")
PROJECT_POLICY_REF_RE = re.compile(r"(?<!~/)\.agents/policies/([A-Za-z0-9._/-]+\.md)")
BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\S")
MARKER_START_RE = re.compile(r"^<!-- (?:(\S+):start|BEGIN (.+?)) -->$")
MARKER_END_RE = re.compile(r"^<!-- (?:(\S+):end|END (.+?)) -->$")


def load_limits() -> dict:
    return json.loads(LIMITS_PATH.read_text(encoding="utf-8"))


def extract(path: Path) -> bytes:
    data = path.read_bytes()
    if data.count(START) != 1 or data.count(END) != 1:
        raise ValueError(f"{path}: expected exactly one shared-core marker pair")
    start = data.index(START)
    end = data.index(END, start) + len(END)
    return data[start:end]


def strip_fenced_code(text: str) -> str:
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        m = re.match(r"^(`{3,}|~{3,})", stripped)
        if m:
            tok = m.group(1)
            if fence is None:
                fence = tok[0] * len(tok)
                continue
            if stripped.startswith(fence) and stripped.strip(tok[0]).strip() == "":
                fence = None
                continue
        if fence is None:
            out.append(line)
    return "\n".join(out)


def _strip_yaml_comment(val: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(val):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double and (idx == 0 or val[idx - 1].isspace()):
            return val[:idx].strip()
    return val.strip()


def parse_frontmatter(text: str) -> dict[str, object]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}
    fm: dict[str, object] = {}
    current_list_key: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        # Support both indented (`  - item`) and zero-indent (`- item`) YAML lists
        if current_list_key and re.match(r"^\s*-\s+", raw):
            item = _strip_yaml_comment(re.sub(r"^\s*-\s+", "", raw)).strip("'\"")
            cast_list = fm.setdefault(current_list_key, [])
            if isinstance(cast_list, list) and item:
                cast_list.append(item)
            continue
        current_list_key = None
        if ":" in raw:
            key, val = raw.split(":", 1)
            key = key.strip()
            val = _strip_yaml_comment(val)
            if not val:
                fm[key] = []
                current_list_key = key
            elif val.lower() in ("null", "~"):
                fm[key] = None
            elif val.startswith("[") and val.endswith("]"):
                items = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
                fm[key] = items
            else:
                fm[key] = val.strip("'\"")
    return fm


def count_directives(text: str) -> int:
    clean = strip_fenced_code(text)
    return sum(1 for line in clean.splitlines() if BULLET_RE.match(line))


def claude_import_targets(line: str) -> list[str]:
    """Return `@path` imports anywhere in a line, ignoring code spans as Claude Code does."""
    found = AT_IMPORT_RE.findall(INLINE_CODE_RE.sub("", line))
    return [t.replace("\\ ", " ").rstrip(".,;:") for t in found]


def expand_claude_imports(path: Path, seen: set[Path] | None = None) -> tuple[str, list[Path]]:
    seen = seen if seen is not None else set()
    resolved = path.resolve()
    if resolved in seen or not path.exists():
        return "", []
    seen.add(resolved)
    text = path.read_text(encoding="utf-8")
    imported: list[Path] = []
    out_lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        fm = re.match(r"^(`{3,}|~{3,})", stripped)
        if fm:
            tok = fm.group(1)
            if fence is None:
                fence = tok[0] * len(tok)
            elif stripped.startswith(fence) and stripped.strip(tok[0]).strip() == "":
                fence = None
            out_lines.append(line)
            continue
        if fence is None:
            expanded: list[str] = []
            for raw_target in claude_import_targets(line):
                target = Path(raw_target).expanduser()
                if not target.is_absolute():
                    target = path.parent / target
                if target.is_file():
                    imported.append(target)
                    sub_text, sub_imports = expand_claude_imports(target, seen)
                    imported.extend(sub_imports)
                    expanded.append(sub_text)
            if expanded:
                if len(line.split()) > 1:
                    out_lines.append(line)
                out_lines.extend(expanded)
                continue
        out_lines.append(line)
    return "\n".join(out_lines), imported


def expand_antigravity_includes(path: Path, seen: set[Path] | None = None) -> str:
    seen = seen if seen is not None else set()
    resolved = path.resolve()
    if resolved in seen or not path.exists():
        return ""
    seen.add(resolved)
    text = path.read_text(encoding="utf-8")

    def repl(match: re.Match[str]) -> str:
        raw_target = match.group(1).strip()
        target = Path(raw_target).expanduser()
        if not target.is_absolute():
            target = path.parent / target
        if target.exists() and target.is_file():
            return expand_antigravity_includes(target, seen)
        return match.group(0)

    return AGY_INCLUDE_RE.sub(repl, text)


def read_codex_max_bytes(project_dir: Path | None = None, default_bytes: int = 32768) -> tuple[int, str]:
    candidates: list[Path] = []
    if project_dir is not None:
        candidates.append(project_dir / ".codex" / "config.toml")
    candidates.append(Path.home() / ".codex" / "config.toml")
    for cfg in candidates:
        if not cfg.exists():
            continue
        raw = cfg.read_text(encoding="utf-8")
        if tomllib is not None:
            try:
                parsed = tomllib.loads(raw)
                val = parsed.get("project_doc_max_bytes")
                if isinstance(val, int) and val > 0:
                    return val, str(cfg)
            except ValueError:
                pass
        else:
            m = re.search(r"^\s*project_doc_max_bytes\s*=\s*(\d+)", raw, re.MULTILINE)
            if m:
                return int(m.group(1)), str(cfg)
    return default_bytes, "default"


def collect_unconditional_claude_rules(rules_dir: Path) -> list[Path]:
    if not rules_dir.exists() or not rules_dir.is_dir():
        return []
    eager: list[Path] = []
    for md in sorted(rules_dir.rglob("*.md")):
        fm = parse_frontmatter(md.read_text(encoding="utf-8"))
        paths_val = fm.get("paths")
        if not paths_val:
            eager.append(md)
    return eager


def _strip_jsonc_comments(raw: str) -> str:
    out: list[str] = []
    in_str = False
    escape = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if in_str:
            out.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and raw[i + 1] == "/":
            i += 2
            while i < n and raw[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and raw[i + 1] == "*":
            i += 2
            while i + 1 < n and not (raw[i] == "*" and raw[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return re.sub(r",\s*([}\]])", r"\1", "".join(out))


def collect_opencode_instructions(config_dir: Path) -> list[str]:
    for name in ("opencode.json", "opencode.jsonc"):
        cfg = config_dir / name
        if not cfg.exists():
            continue
        raw = cfg.read_text(encoding="utf-8")
        try:
            data = json.loads(raw)
        except ValueError:
            try:
                data = json.loads(_strip_jsonc_comments(raw))
            except ValueError:
                return []
        inst = data.get("instructions")
        if isinstance(inst, list):
            return [str(x) for x in inst]
    return []


def breakdown_sections(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    items: list[dict[str, object]] = []
    active_marker: tuple[str, int] | None = None
    active_heading: tuple[str, int] | None = None
    buf: list[str] = []

    def flush(kind: str, name: str, start_line: int, chunks: list[str]) -> None:
        text = "".join(chunks)
        if not text.strip():
            return
        items.append(
            {
                "kind": kind,
                "name": name,
                "start_line": start_line,
                "bytes": len(text.encode("utf-8")),
                "lines": len(chunks),
                "directives": count_directives(text),
            }
        )

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if active_marker is not None:
            buf.append(line)
            m_end = MARKER_END_RE.match(stripped)
            if m_end and (m_end.group(1) or m_end.group(2)) == active_marker[0]:
                flush("block", active_marker[0], active_marker[1], buf)
                active_marker = None
                buf = []
            continue
        m_start = MARKER_START_RE.match(stripped)
        if m_start:
            if active_heading is not None:
                flush("section", active_heading[0], active_heading[1], buf)
                active_heading = None
                buf = []
            active_marker = (m_start.group(1) or m_start.group(2), idx)
            buf = [line]
            continue
        if line.startswith("## "):
            if active_heading is not None:
                flush("section", active_heading[0], active_heading[1], buf)
            active_heading = (line.strip(), idx)
            buf = [line]
            continue
        if active_heading is not None:
            buf.append(line)
    if active_marker is not None:
        flush("block", active_marker[0], active_marker[1], buf)
    elif active_heading is not None:
        flush("section", active_heading[0], active_heading[1], buf)
    return sorted(items, key=lambda x: int(x["bytes"]), reverse=True)


def resolve_global_files(repo_path: Path | None) -> dict[str, Path]:
    if repo_path is not None:
        base = repo_path / "global-files"
        return {name: base / rel for name, rel in REPO_FILES.items()}
    files = dict(HOME_FILES)
    for name, path in OPTIONAL_HOME_FILES.items():
        if path.exists() or path.is_symlink():
            files[name] = path
    return files


def check_parity(files: dict[str, Path], require_all: bool) -> tuple[bool, str, int]:
    missing = [f"{name} ({path})" for name, path in files.items() if not path.exists()]
    if missing:
        return False, f"missing global files: {', '.join(missing)}", 0
    if require_all and len(files) < len(REPO_FILES):
        return False, "not all 5 runtime global files are present", 0
    try:
        blocks = [extract(path) for path in files.values()]
    except (OSError, ValueError) as exc:
        return False, str(exc), 0
    if any(block != blocks[0] for block in blocks[1:]):
        return False, "shared personal core differs across the global instruction files", len(blocks[0])
    return True, "shared personal core is byte-identical", len(blocks[0])


def _is_harness_global_files_dir(project_dir: Path) -> bool:
    base = project_dir / "global-files"
    if not base.is_dir():
        return False
    return sum(1 for rel_file in REPO_FILES.values() if (base / rel_file).is_file()) >= 2


def discover_project_instruction_files(project_dir: Path, names: tuple[str, ...]) -> list[Path]:
    found: list[Path] = []
    skip_global_files = _is_harness_global_files_dir(project_dir)
    for path in sorted(project_dir.rglob("*.md")):
        if path.name not in names or not path.is_file():
            continue
        rel = path.relative_to(project_dir)
        parent_parts = rel.parts[:-1]
        if any(part in SKIP_DIRS for part in parent_parts):
            continue
        # Installable harness global-instruction templates live under global-files/,
        # checked via --repo rather than as nested project instructions.
        if skip_global_files and parent_parts and parent_parts[0] == "global-files":
            continue
        # Captured audit/eval/test artifacts and fixtures are data, not active project instructions.
        if (
            parent_parts
            and parent_parts[0] in ARCHIVE_ROOT_DIRS
            and any(part in ARCHIVE_NESTED_DIRS for part in parent_parts)
        ):
            continue
        # A nested worktree, submodule or clone is its own project root.
        if any((project_dir / parent / ".git").exists() for parent in rel.parents if parent.parts):
            continue
        found.append(path)
    return found


def find_nested_chains(project_dir: Path, cwd: Path | None = None) -> list[list[Path]]:
    root_res = project_dir.resolve()
    root_agents = root_res / "AGENTS.md"
    root_override = root_res / "AGENTS.override.md"
    root_file = root_override if root_override.exists() else (root_agents if root_agents.exists() else None)

    if cwd is not None:
        target = cwd.resolve()
        try:
            rel_parts = target.relative_to(root_res).parts if target != root_res else ()
        except ValueError as exc:
            raise ValueError(f"--cwd ({target}) must be inside --project ({root_res})") from exc
        chain: list[Path] = []
        cur = root_res
        for step in (None,) + rel_parts:
            if step is not None:
                cur = cur / step
            ov = cur / "AGENTS.override.md"
            ag = cur / "AGENTS.md"
            if ov.exists():
                chain.append(ov)
            elif ag.exists():
                chain.append(ag)
        return [chain] if chain else []

    leaf_files = discover_project_instruction_files(root_res, ("AGENTS.md", "AGENTS.override.md"))
    if not leaf_files:
        return [[root_file]] if root_file else []

    chains: list[list[Path]] = []
    seen_dirs: set[Path] = set()
    for leaf in leaf_files:
        d = leaf.parent
        if d in seen_dirs:
            continue
        seen_dirs.add(d)
        rel_parts = d.relative_to(root_res).parts
        cur = root_res
        chain = []
        for step in (None,) + rel_parts:
            if step is not None:
                cur = cur / step
            ov = cur / "AGENTS.override.md"
            ag = cur / "AGENTS.md"
            if ov.exists():
                chain.append(ov)
            elif ag.exists():
                chain.append(ag)
        if chain:
            chains.append(chain)
    return chains


def check_pointers(
    global_files: dict[str, Path],
    repo_path: Path | None,
    project_dir: Path | None,
    check_global: bool = True,
) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Check global policy modules (skipped in project-only mode unless requested)
    if check_global:
        global_policy_dir = (
            (repo_path / "global-files" / "policies") if repo_path else (Path.home() / ".agents" / "policies")
        )
        global_texts = {
            name: strip_fenced_code(path.read_text(encoding="utf-8"))
            for name, path in global_files.items()
            if path.exists()
        }
        if global_policy_dir.exists() and global_policy_dir.is_dir():
            for policy in sorted(global_policy_dir.glob("*.md")):
                fm = parse_frontmatter(policy.read_text(encoding="utf-8"))
                if not fm.get("when"):
                    warnings.append(f"{policy}: missing 'when:' frontmatter")
                runtimes = fm.get("runtimes")
                target_runtimes = (
                    [str(r) for r in runtimes]
                    if isinstance(runtimes, list) and runtimes
                    else list(global_texts.keys())
                )
                for rt in target_runtimes:
                    txt = global_texts.get(rt, "")
                    if policy.name not in txt:
                        errors.append(f"orphan global policy {policy.name}: no pointer in {rt}")

        for rt, path in global_files.items():
            if not path.exists():
                continue
            clean = strip_fenced_code(path.read_text(encoding="utf-8"))
            for line in clean.splitlines():
                for target in claude_import_targets(line):
                    if "policies/" in target:
                        errors.append(f"{rt} ({path}): eager @import points to policy module {target}")
            for ref in sorted(set(GLOBAL_POLICY_REF_RE.findall(clean))):
                candidate = global_policy_dir / ref
                if not candidate.exists() or candidate.stat().st_size == 0:
                    errors.append(f"{rt} ({path}): broken or empty policy pointer {ref}")

    # 2. Check project policy modules across root, .claude/CLAUDE.md, and nested AGENTS.md/CLAUDE.md
    if project_dir is not None:
        proj_res = project_dir.resolve()
        proj_policy_dir = proj_res / ".agents" / "policies"
        scan_files = discover_project_instruction_files(proj_res, ("AGENTS.md", "AGENTS.override.md", "CLAUDE.md"))
        dot_claude = proj_res / ".claude" / "CLAUDE.md"
        if dot_claude.exists() and dot_claude not in scan_files:
            scan_files.append(dot_claude)

        clean_texts = {
            fpath: strip_fenced_code(fpath.read_text(encoding="utf-8"))
            for fpath in scan_files
            if fpath.exists()
        }
        combined_clean = "\n".join(clean_texts.values())

        if proj_policy_dir.exists() and proj_policy_dir.is_dir():
            for policy in sorted(proj_policy_dir.glob("*.md")):
                fm = parse_frontmatter(policy.read_text(encoding="utf-8"))
                if not fm.get("when"):
                    warnings.append(f"{policy}: missing 'when:' frontmatter")
                rel_ref = f".agents/policies/{policy.name}"
                if rel_ref not in combined_clean:
                    errors.append(f"orphan project policy {rel_ref}: no live pointer in project instruction files")

        for fpath, clean in clean_texts.items():
            for line in clean.splitlines():
                for target in claude_import_targets(line):
                    if ".agents/policies/" in target:
                        errors.append(f"{fpath}: eager @import points to policy module {target}")
            for ref in sorted(set(PROJECT_POLICY_REF_RE.findall(clean))):
                candidate = proj_policy_dir / ref
                if not candidate.exists() or candidate.stat().st_size == 0:
                    errors.append(f"{fpath}: broken or empty project policy pointer .agents/policies/{ref}")

        nested_agents = [
            fpath
            for fpath in discover_project_instruction_files(proj_res, ("AGENTS.md",))
            if fpath.parent != proj_res
        ]
        if nested_agents:
            root_agents = proj_res / "AGENTS.md"
            root_clean = clean_texts.get(root_agents, "")
            root_claude_suppresses = any(
                (proj_res / rel).is_file()
                for rel in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
            )
            for nested in nested_agents:
                rel_nested = nested.relative_to(proj_res).as_posix()
                if not root_agents.is_file():
                    warnings.append(
                        f"nested {rel_nested}: no root AGENTS.md links to it (invisible to Codex from repo root)"
                    )
                elif rel_nested not in root_clean:
                    warnings.append(
                        f"nested {rel_nested}: not linked from root AGENTS.md (invisible to Codex from repo root)"
                    )
                if root_claude_suppresses and not (
                    (nested.parent / "CLAUDE.md").is_file()
                    or (nested.parent / ".claude" / "CLAUDE.md").is_file()
                ):
                    warnings.append(
                        f"nested {rel_nested}: missing sibling CLAUDE.md shim (root CLAUDE.md/CLAUDE.local.md suppresses native Claude Code AGENTS.md loading)"
                    )

    return len(errors) == 0, errors, warnings


def evaluate_budget(
    global_files: dict[str, Path],
    project_dir: Path | None,
    cwd: Path | None,
    limits: dict,
) -> dict[str, object]:
    findings_fail: list[str] = []
    findings_warn: list[str] = []
    harnesses: dict[str, dict[str, object]] = {}

    codex_lim = limits["harnesses"]["codex"]
    agy_lim = limits["harnesses"]["antigravity"]
    claude_lim = limits["harnesses"]["claude"]
    density_lim = limits["density_heuristics"]

    # Global per-file stats (only for existing global files)
    for rt, path in global_files.items():
        if not path.exists():
            continue
        raw_text = path.read_text(encoding="utf-8")
        raw_bytes = len(raw_text.encode("utf-8"))
        entry: dict[str, object] = {
            "global_file": str(path),
            "global_bytes": raw_bytes,
            "global_lines": len(raw_text.splitlines()),
            "global_directives": count_directives(raw_text),
        }
        if rt == "claude":
            expanded, imports = expand_claude_imports(path)
            eager_rules = collect_unconditional_claude_rules(Path.home() / ".claude" / "rules")
            eager_bytes = sum(p.stat().st_size for p in eager_rules)
            entry["effective_global_bytes"] = len(expanded.encode("utf-8")) + eager_bytes
            entry["unconditional_user_rules"] = [str(p) for p in eager_rules]
            entry["imports_count"] = len(imports)
        elif rt == "antigravity":
            expanded = expand_antigravity_includes(path)
            eff = len(expanded.encode("utf-8"))
            entry["effective_global_bytes"] = eff
            entry["per_file_limit_bytes"] = agy_lim["per_file_max_bytes"]
            entry["aggregate_token_budget"] = agy_lim["aggregate_rules_budget_tokens"]
            entry["aggregate_token_status"] = agy_lim["aggregate_token_status"]
            if eff > agy_lim["per_file_max_bytes"]:
                findings_fail.append(
                    f"antigravity global file exceeds hard cap ({eff} B > {agy_lim['per_file_max_bytes']} B)"
                )
            elif eff > agy_lim["per_file_fail_bytes"]:
                findings_fail.append(
                    f"antigravity global file exceeds fail margin ({eff} B > {agy_lim['per_file_fail_bytes']} B)"
                )
            elif eff > agy_lim["per_file_warn_bytes"]:
                findings_warn.append(
                    f"antigravity global file exceeds warn margin ({eff} B > {agy_lim['per_file_warn_bytes']} B)"
                )
        elif rt == "opencode":
            inst = collect_opencode_instructions(Path.home() / ".config" / "opencode")
            entry["configured_instructions"] = inst
        elif rt == "pi":
            pi_extra = [
                p for p in (Path.home() / ".pi/agent/SYSTEM.md", Path.home() / ".pi/agent/APPEND_SYSTEM.md")
                if p.exists()
            ]
            entry["extra_system_files"] = [str(p) for p in pi_extra]
            entry["effective_global_bytes"] = raw_bytes + sum(p.stat().st_size for p in pi_extra)
        if int(entry["global_directives"]) > density_lim["warn_directives"]:
            findings_warn.append(
                f"{rt} global directives ({entry['global_directives']}) exceed heuristic warn threshold ({density_lim['warn_directives']})"
            )
        harnesses[rt] = entry

    codex_active_max, codex_cfg_source = read_codex_max_bytes(project_dir, codex_lim["default_max_bytes"])
    codex_global_bytes = int(harnesses.get("codex", {}).get("global_bytes", 0))
    codex_default = codex_lim["default_max_bytes"]

    project_report: dict[str, object] | None = None
    if project_dir is not None:
        proj_res = project_dir.resolve()
        chains = find_nested_chains(proj_res, cwd)
        deepest_chain: list[Path] = []
        deepest_bytes = 0
        for ch in chains:
            # Codex project_doc_max_bytes applies to project-doc bytes along root-to-CWD chain
            b = sum(p.stat().st_size for p in ch)
            if b >= deepest_bytes:
                deepest_bytes = b
                deepest_chain = ch

        if deepest_bytes > codex_active_max:
            findings_fail.append(
                f"codex project chain ({deepest_bytes} B) exceeds active project_doc_max_bytes ({codex_active_max} B from {codex_cfg_source})"
            )
        elif deepest_bytes > int(codex_active_max * codex_lim["fail_ratio"]):
            findings_fail.append(
                f"codex project chain ({deepest_bytes} B) exceeds 90% fail margin of active limit ({codex_active_max} B)"
            )
        elif deepest_bytes > codex_default:
            findings_warn.append(
                f"codex project chain ({deepest_bytes} B) exceeds stock default 32,768 B (fits active {codex_active_max} B)"
            )
        elif deepest_bytes > int(codex_default * codex_lim["warn_ratio"]):
            findings_warn.append(
                f"codex project chain ({deepest_bytes} B) exceeds 75% of stock default 32,768 B"
            )

        # Antigravity per-file check on ALL discovered AGENTS.md / AGENTS.override.md / GEMINI.md files
        root_agents = proj_res / "AGENTS.md"
        root_claude = proj_res / "CLAUDE.md"
        agy_files = discover_project_instruction_files(proj_res, ("AGENTS.md", "AGENTS.override.md", "GEMINI.md"))
        for pf in agy_files:
            exp_bytes = len(expand_antigravity_includes(pf).encode("utf-8"))
            rel_pf = pf.relative_to(proj_res)
            if exp_bytes > agy_lim["per_file_max_bytes"]:
                findings_fail.append(
                    f"antigravity per-file cap exceeded on {rel_pf} ({exp_bytes} B > {agy_lim['per_file_max_bytes']} B)"
                )
            elif exp_bytes > agy_lim["per_file_fail_bytes"]:
                findings_fail.append(
                    f"antigravity fail margin exceeded on {rel_pf} ({exp_bytes} B > {agy_lim['per_file_fail_bytes']} B)"
                )
            elif exp_bytes > agy_lim["per_file_warn_bytes"]:
                findings_warn.append(
                    f"antigravity warn margin exceeded on {rel_pf} ({exp_bytes} B > {agy_lim['per_file_warn_bytes']} B)"
                )

        # Estimate repository-root launch under claude-md-or-agents-md.
        dot = proj_res / ".claude"
        entries = [p for p in (root_claude, dot / "CLAUDE.md", proj_res / "CLAUDE.local.md") if p.is_file()]
        if not entries:
            entries = [p for p in (root_agents, dot / "AGENTS.md") if p.is_file()]
        claude_eager_rules = collect_unconditional_claude_rules(dot / "rules")
        claude_proj_lines = sum(len(p.read_bytes().splitlines()) for p in claude_eager_rules)
        claude_proj_bytes = sum(p.stat().st_size for p in claude_eager_rules)
        seen: set[Path] = set()
        for entry_path in entries:
            c_exp, _ = expand_claude_imports(entry_path, seen)
            lines = len(c_exp.splitlines())
            claude_proj_lines += lines
            claude_proj_bytes += len(c_exp.encode("utf-8"))
            if lines > claude_lim["launch_recommended_max_lines"]:
                findings_warn.append(
                    f"claude {entry_path.relative_to(proj_res)} ({lines} expanded lines) exceeds recommended {claude_lim['launch_recommended_max_lines']} lines"
                )
        if claude_eager_rules:
            findings_warn.append(
                f"unconditional .claude/rules files without paths: frontmatter ({len(claude_eager_rules)} file(s))"
            )

        for ov in discover_project_instruction_files(proj_res, ("AGENTS.override.md",)):
            rel_ov = ov.relative_to(proj_res).as_posix()
            findings_warn.append(f"committed/present {rel_ov} shadows AGENTS.md in Codex")

        project_report = {
            "project_dir": str(proj_res),
            "root_agents_bytes": root_agents.stat().st_size if root_agents.exists() else 0,
            "root_agents_lines": len(root_agents.read_text(encoding="utf-8").splitlines()) if root_agents.exists() else 0,
            "codex_deepest_chain": [str(p.relative_to(proj_res)) for p in deepest_chain],
            "codex_project_chain_bytes": deepest_bytes,
            "codex_global_plus_project_bytes": codex_global_bytes + deepest_bytes,
            "codex_active_max_bytes": codex_active_max,
            "codex_config_source": codex_cfg_source,
            "codex_default_max_bytes": codex_default,
            "claude_project_entries": [str(p.relative_to(proj_res)) for p in entries],
            "claude_project_lines": claude_proj_lines,
            "claude_project_bytes": claude_proj_bytes,
            "claude_unconditional_rules": [str(p.relative_to(proj_res)) for p in claude_eager_rules],
            "sections": breakdown_sections(root_agents),
        }

    return {
        "ok": len(findings_fail) == 0,
        "harnesses": harnesses,
        "project": project_report,
        "warnings": findings_warn,
        "failures": findings_fail,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="check all 5 files under <repo>/global-files/")
    parser.add_argument("--budget", action="store_true", help="evaluate per-harness UTF-8 byte and density budgets")
    parser.add_argument("--pointers", action="store_true", help="verify policy module pointers, targets, and no eager @imports")
    parser.add_argument("--project", type=Path, help="evaluate a repository's AGENTS.md/CLAUDE.md chain against harness limits")
    parser.add_argument("--cwd", type=Path, help="optional working directory inside --project for single-chain check")
    parser.add_argument("--json", action="store_true", dest="as_json", help="emit machine-readable JSON")
    args = parser.parse_args(argv)

    # Preserve exact legacy behavior when invoked with no flags
    if not (args.repo or args.budget or args.pointers or args.project or args.as_json):
        files = resolve_global_files(None)
        ok, msg, _ = check_parity(files, require_all=False)
        print(f"{'PASS' if ok else 'FAIL'}: {msg}")
        return 0 if ok else 1

    limits = load_limits()
    global_files = resolve_global_files(args.repo)
    project_only = bool(args.project) and not bool(args.repo)

    if project_only:
        parity_ok, parity_msg, core_bytes = True, "skipped in project-only mode", 0
    else:
        parity_ok, parity_msg, core_bytes = check_parity(global_files, require_all=bool(args.repo))

    budget_res = None
    try:
        if args.budget or args.project:
            budget_res = evaluate_budget(global_files, args.project, args.cwd, limits)
    except ValueError as exc:
        if args.as_json:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"FAIL: {exc}")
        return 1

    pointers_ok, pointer_errors, pointer_warnings = (True, [], [])
    if args.pointers:
        pointers_ok, pointer_errors, pointer_warnings = check_pointers(
            global_files, args.repo, args.project, check_global=not project_only
        )

    overall_ok = parity_ok and pointers_ok and (budget_res["ok"] if budget_res is not None else True)

    payload = {
        "ok": overall_ok,
        "parity": {"ok": parity_ok, "message": parity_msg, "shared_core_bytes": core_bytes},
        "budget": budget_res,
        "pointers": {"ok": pointers_ok, "errors": pointer_errors, "warnings": pointer_warnings} if args.pointers else None,
    }

    if args.as_json:
        if args.project:
            # Only measurements, thresholds and repository-relative paths may cross providers.
            project = budget_res["project"]
            payload["review_budget"] = {
                "harnesses": {
                    rt: {k: info[k] for k in ("global_bytes", "global_lines", "effective_global_bytes") if k in info}
                    for rt, info in budget_res["harnesses"].items()
                },
                "project": {k: project[k] for k in (
                    "root_agents_bytes", "root_agents_lines", "codex_deepest_chain", "codex_project_chain_bytes",
                    "codex_active_max_bytes", "codex_default_max_bytes", "claude_project_entries",
                    "claude_project_lines", "claude_project_bytes", "claude_unconditional_rules",
                )},
                "claude_recommended_lines": limits["harnesses"]["claude"]["launch_recommended_max_lines"],
                "antigravity_max_bytes": limits["harnesses"]["antigravity"]["per_file_max_bytes"],
            }
        print(json.dumps(payload, indent=2))
        return 0 if overall_ok else 1

    if not project_only:
        print(f"{'PASS' if parity_ok else 'FAIL'} [parity]: {parity_msg} (shared core: {core_bytes} B)")
    if budget_res is not None:
        print(f"{'PASS' if budget_res['ok'] else 'FAIL'} [budget]:")
        for rt, info in budget_res["harnesses"].items():
            extra = ""
            if "effective_global_bytes" in info and info["effective_global_bytes"] != info["global_bytes"]:
                extra = f", effective={info['effective_global_bytes']} B"
            print(
                f"  - {rt}: global={info['global_bytes']} B{extra}, "
                f"lines={info['global_lines']}, directives={info['global_directives']}"
            )
        if budget_res["project"] is not None:
            pr = budget_res["project"]
            print(
                f"  - project root AGENTS.md: {pr['root_agents_bytes']} B ({pr['root_agents_lines']} lines); "
                f"codex project chain={pr['codex_project_chain_bytes']} B / active {pr['codex_active_max_bytes']} B "
                f"(stock default {pr['codex_default_max_bytes']} B)"
            )
            print(
                f"  - claude project estimate={pr['claude_project_bytes']} B ({pr['claude_project_lines']} lines), "
                f"entries={', '.join(pr['claude_project_entries']) or 'none'}, "
                f"unconditional rules={len(pr['claude_unconditional_rules'])}"
            )
            if pr["sections"]:
                print("  - top sections/blocks by bytes:")
                for sec in pr["sections"][:10]:
                    print(f"      * [{sec['kind']}] {sec['name']}: {sec['bytes']} B ({sec['lines']} lines, {sec['directives']} directives)")
        for w in budget_res["warnings"]:
            print(f"  WARN: {w}")
        for f in budget_res["failures"]:
            print(f"  FAIL: {f}")
    if args.pointers:
        print(f"{'PASS' if pointers_ok else 'FAIL'} [pointers]:")
        for w in pointer_warnings:
            print(f"  WARN: {w}")
        for e in pointer_errors:
            print(f"  FAIL: {e}")

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
