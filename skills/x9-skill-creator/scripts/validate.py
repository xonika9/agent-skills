#!/usr/bin/env python3
"""Strict structural validator for Agent Skills.

Usage: validate.py [--runtime portable|claude|codex] [--supply-chain] <skill-directory>
Behavioral quality is evaluated separately with references/evals.md.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from collections import defaultdict, deque
from pathlib import Path

MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_BODY_LINES = 500
MAX_BODY_WORDS = 5000
TOC_THRESHOLD = 250

RUNTIMES = ("portable", "claude", "codex")
OS_JUNK = {
    ".DS_Store",
    "Thumbs.db",
    "desktop.ini",
}
DOC_JUNK = {
    "README.md",
    "CHANGELOG.md",
    "INSTALLATION_GUIDE.md",
    "QUICK_REFERENCE.md",
}
RESOURCE_DIRS = {"references", "scripts", "assets", "agents"}
PORTABLE_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
CLAUDE_KEYS = PORTABLE_KEYS | {
    "version",
    "when_to_use",
    "argument-hint",
    "arguments",
    "disable-model-invocation",
    "user-invocable",
    "allowed-tools",
    "disallowed-tools",
    "model",
    "effort",
    "context",
    "agent",
    "background",
    "hooks",
    "paths",
    "shell",
}
CODEX_KEYS = PORTABLE_KEYS
RUNTIME_KEYS = {
    "portable": PORTABLE_KEYS,
    "claude": CLAUDE_KEYS,
    "codex": CODEX_KEYS,
}
RUNTIME_REQUIRED = {
    "portable": {"name", "description"},
    "claude": set(),
    "codex": {"description"},
}
BOOL_KEYS = {"disable-model-invocation", "user-invocable", "background"}
STRING_KEYS = {
    "name",
    "description",
    "license",
    "version",
    "compatibility",
    "when_to_use",
    "argument-hint",
    "model",
    "effort",
    "context",
    "agent",
    "shell",
}
REF_USE_RE = re.compile(r"!?\[([^\]]+)\]\[([^\]]*)\]")
REF_DEF_RE = re.compile(r"(?m)^\s*\[([^\]]+)\]:\s*(\S+)")
HTML_LINK_RE = re.compile(r"(?i)(?:href|src)\s*=\s*[\"']([^\"']+)[\"']")
FENCE_RE = re.compile(r"(?s)```.*?```|~~~.*?~~~")
INLINE_CODE_RE = re.compile(r"`+[^`\n]*`+")
HEADING_RE = re.compile(r"(?m)^#{1,6}\s+(.+?)\s*$")
TOC_RE = re.compile(r"(?im)^#{1,3}\s+(contents|table of contents|оглавление|содержание)\b")
SECRET_RE = re.compile(
    r"""(?ix)(?:api[_-]?key|token|secret|password)["']?\s*[:=]\s*
        (?:["']([A-Za-z0-9_+./=-]{16,})["']|
           (?!(?-i:[a-z]+(?:_[a-z]+)+)\b)([A-Za-z0-9_+./-]{16,}={0,2})(?![\w+./=-]|\s*\())"""
)
PLACEHOLDER_SECRET_RE = re.compile(
    r"(?i)^(?:replace[_-]?with|dummy|fake|example|placeholder|sample|changeme|your[_-]|test[_-]|mock[_-])"
)
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
BROAD_SHELL_RE = re.compile(r"\bBash\(\s*(?:(?:curl|wget)\s*:\s*\*|\*)\s*\)")
EAGER_AT_IMPORT_RE = re.compile(
    r"(?<!\S)@(?:\.{0,2}/)?(?:(?:references|scripts|assets|agents|skills)/[A-Za-z0-9._/-]+|[A-Za-z0-9._/-]+\.md)\b"
)
SHELL_FENCE_RE = re.compile(r"(?s)```([A-Za-z0-9_-]*)\n(.*?)```|~~~([A-Za-z0-9_-]*)\n(.*?)~~~")
SHELL_LANGS = {"", "sh", "bash", "zsh", "shell", "console"}
BARE_SCRIPT_RE = re.compile(
    r"(?m)^\s*(?:\$\s+)?((?:\./)?scripts/[A-Za-z0-9._/-]+\.(?:py|sh|js|ts|rb))\b"
)
STUB_MARKER_RE = re.compile(
    r"(?:raise\s+NotImplementedError\b|(?:^|\s)(?:#|//)\s*TO"
    + r"DO\b|YOUR_[A-Z0-9_]+_HERE|REPLACE_"
    + r"THIS)"
)
INVISIBLE_UNICODE_RE = re.compile(r"[\u200b\u200c\u200d\u202a-\u202e\u2066-\u2069]")
PUNYCODE_URL_RE = re.compile(r"(?i)https?://[^\s]*xn--")
PIPE_TO_SHELL_RE = re.compile(r"(?i)\b(?:curl|wget)\b[^|\n]*\|\s*(?:ba)?sh\b")
UNPINNED_RUNNER_RE = re.compile(
    r"(?m)(?:^|[;&|(\s`])(?:npx|bunx|uvx|pipx\s+run)\s+(?:-[A-Za-z0-9-]+\s+)*([A-Za-z0-9@._/-]+)"
)
PINNED_PKG_RE = re.compile(r"@\d+(?:\.\d+)*")
GLOBAL_INST_RE = re.compile(
    r"~/(?:\.claude/CLAUDE\.md|\.codex/AGENTS\.md|\.gemini/AGENTS\.md|\.config/opencode/AGENTS\.md)"
)
SECURITY_BYPASS_RE = re.compile(
    r"(?:--dangerously-"
    + r"skip-permissions|\bbypass"
    + r"Permissions\b|\bcsrutil\s+"
    + r"disable\b)"
)
LOAD_TIME_SHELL_RE = re.compile(r"!`[^`\n]+`")

RUBY_YAML = r'''
require "psych"
require "json"

def check_duplicates(node, path = [])
  if node.is_a?(Psych::Nodes::Mapping)
    seen = {}
    node.children.each_slice(2) do |key_node, value_node|
      key = key_node.respond_to?(:value) ? key_node.value.to_s : key_node.to_yaml
      location = (path + [key]).join(".")
      raise "duplicate YAML key: #{location}" if seen.key?(key)
      seen[key] = true
      check_duplicates(value_node, path + [key])
    end
  elsif node.respond_to?(:children)
    Array(node.children).each { |child| check_duplicates(child, path) }
  end
end

begin
  source = STDIN.read
  stream = Psych.parse_stream(source)
  check_duplicates(stream)
  value = Psych.safe_load(source, permitted_classes: [], permitted_symbols: [], aliases: false)
  STDOUT.write(JSON.generate({"ok" => true, "value" => value}))
rescue => e
  STDOUT.write(JSON.generate({"ok" => false, "error" => e.message}))
  exit 1
end
'''


def all_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        yield path


def parse_with_pyyaml(raw: str, label: str):
    try:
        import yaml
    except ImportError:
        return None, "strict YAML validation requires Ruby with Psych or PyYAML"

    class StrictLoader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                raise yaml.YAMLError("YAML aliases are disabled")
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            keys = set()
            for key_node, _ in node.value:
                key = self.construct_object(key_node, deep=deep)
                if key in keys:
                    raise yaml.YAMLError(f"duplicate YAML key: {key} at {key_node.start_mark}")
                keys.add(key)
            return super().construct_mapping(node, deep=deep)

    try:
        value = yaml.load(raw, Loader=StrictLoader)
    except (yaml.YAMLError, TypeError, ValueError) as exc:
        return None, f"invalid {label}: {exc}"
    if not isinstance(value, dict):
        return None, f"{label} must be a YAML mapping"
    return value, None


def parse_yaml_mapping(raw: str, label: str = "YAML"):
    try:
        proc = subprocess.run(
            ["ruby", "-e", RUBY_YAML], input=raw, text=True, capture_output=True
        )
    except FileNotFoundError:
        return parse_with_pyyaml(raw, label)
    if proc.returncode and "cannot load such file -- psych" in proc.stderr:
        return parse_with_pyyaml(raw, label)
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None, "Ruby/Psych returned invalid output"
    if not result.get("ok"):
        return None, f"invalid YAML: {result.get('error', 'unknown parser error')}"
    if not isinstance(result.get("value"), dict):
        return None, f"{label} must be a YAML mapping"
    return result["value"], None


def parse_frontmatter(data: bytes):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, None, "SKILL.md must be valid UTF-8"
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, None, "frontmatter must start on line 1 with ---"
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        return None, None, "frontmatter closing --- is missing"
    raw = "".join(lines[1:end])
    value, err = parse_yaml_mapping(raw, "frontmatter")
    return value, "".join(lines[end + 1 :]), err


def slug(text: str):
    value = re.sub(r"[^\w\s-]", "", text.strip().lower(), flags=re.UNICODE)
    return re.sub(r"\s", "-", value)


def heading_slugs(text: str):
    seen = defaultdict(int)
    out = set()
    for heading in HEADING_RE.findall(FENCE_RE.sub("", text)):
        base = slug(heading)
        if base:
            suffix = seen[base]
            out.add(base if suffix == 0 else f"{base}-{suffix}")
            seen[base] += 1
    return out


def clean_markdown(text: str):
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))


def inline_link_targets(text: str):
    """Extract inline Markdown destinations while allowing balanced parentheses."""
    out = []
    cursor = 0
    while True:
        start = text.find("](", cursor)
        if start < 0:
            break
        i, depth, escaped = start + 2, 1, False
        while i < len(text) and depth:
            char = text[i]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            i += 1
        if depth == 0:
            raw = text[start + 2 : i - 1].strip()
            if raw.startswith("<") and ">" in raw:
                out.append(raw[1 : raw.index(">")])
            elif raw:
                out.append(raw.split()[0])
        cursor = max(i, start + 2)
    return out


def local_targets(path: Path, text: str):
    clean = clean_markdown(text)
    definitions = {key.casefold(): target for key, target in REF_DEF_RE.findall(clean)}
    raw_targets = inline_link_targets(clean)
    raw_targets += HTML_LINK_RE.findall(clean)
    for label, ref in REF_USE_RE.findall(clean):
        key = (ref or label).casefold()
        if key in definitions:
            raw_targets.append(definitions[key])
    return raw_targets


def is_external(target: str):
    return target.startswith(("http://", "https://", "mailto:", "data:")) or "://" in target


def mentions_resource(rel: Path, text: str) -> bool:
    names = [rel.as_posix()]
    if rel.parts[0] == "assets":
        names.extend(p.as_posix() + "/" for p in rel.parents if len(p.parts) > 1)
    return any(
        re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w/-]|\.\w)", text)
        for name in names
    )


def imported_modules(source: str) -> set[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()  # The syntax check reports the error separately.
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(alias.name.split(".")[-1] for alias in node.names)
            if isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module.split(".")[-1])
    return names


def validate(root: Path, runtimes=("portable",), supply_chain: bool = False):
    errors, warnings = [], []
    if not root.is_dir():
        return [f"not a directory: {root}"], []
    skill = root / "SKILL.md"
    if not skill.is_file():
        return ["SKILL.md not found"], []

    data = skill.read_bytes()
    fm, body, fm_error = parse_frontmatter(data)
    if fm_error:
        errors.append(f"frontmatter: {fm_error}")
        fm, body = {}, body or ""

    for runtime in (() if fm_error else runtimes):
        unsupported = sorted(map(str, set(fm) - RUNTIME_KEYS[runtime]))
        if unsupported:
            errors.append(
                f"frontmatter: unsupported for {runtime}: {', '.join(unsupported)}"
            )
        missing = sorted(RUNTIME_REQUIRED[runtime] - set(fm))
        if missing:
            errors.append(
                f"frontmatter: required for {runtime}: {', '.join(missing)}"
            )

    portable_or_codex = any(runtime in {"portable", "codex"} for runtime in runtimes)
    name = fm.get("name")
    if "name" in fm:
        if not isinstance(name, str) or not name.strip():
            errors.append("frontmatter: name must be a non-empty string")
        elif portable_or_codex and not re.fullmatch(
            r"[a-z0-9]+(?:-[a-z0-9]+)*", name
        ):
            errors.append("frontmatter: name must be hyphen-case")
        elif portable_or_codex and len(name) > MAX_NAME:
            errors.append(f"frontmatter: name exceeds {MAX_NAME} characters")
        elif "portable" in runtimes and name != root.name:
            errors.append(f"frontmatter: name '{name}' does not match folder '{root.name}'")

    description = fm.get("description")
    if "description" in fm:
        if not isinstance(description, str) or not description.strip():
            errors.append("frontmatter: description must be a non-empty string")
        else:
            if portable_or_codex and len(description) > MAX_DESCRIPTION:
                errors.append(f"frontmatter: description exceeds {MAX_DESCRIPTION} characters")
            if "codex" in runtimes and ("<" in description or ">" in description):
                errors.append("frontmatter: description must not contain angle brackets")
            elif XML_TAG_RE.search(description):
                errors.append("frontmatter: description must not contain XML-like tags")

    compatibility = fm.get("compatibility")
    if "compatibility" in fm:
        if not isinstance(compatibility, str) or not compatibility.strip():
            errors.append("frontmatter: compatibility must be a non-empty string")
        elif len(compatibility) > 500:
            errors.append("frontmatter: compatibility exceeds 500 characters")

    metadata = fm.get("metadata")
    if "metadata" in fm:
        if not isinstance(metadata, dict):
            errors.append("frontmatter: metadata must be a mapping")
        else:
            for key, value in metadata.items():
                if not isinstance(key, str) or (
                    ("portable" in runtimes or key != "internal") and not isinstance(value, str)
                ):
                    errors.append("frontmatter: metadata keys and values must be strings")
                elif key == "internal" and any(runtime != "portable" for runtime in runtimes) and type(value) is not bool:
                    errors.append("frontmatter: metadata.internal must be boolean")

    hooks = fm.get("hooks")
    if "hooks" in fm and not isinstance(hooks, dict):
        errors.append("frontmatter: hooks must be a mapping")

    for key in BOOL_KEYS:
        if key in fm and not isinstance(fm[key], bool):
            errors.append(f"frontmatter: {key} must be boolean")

    for key in STRING_KEYS - {"name", "description", "compatibility"}:
        if key in fm and not isinstance(fm[key], str):
            errors.append(f"frontmatter: {key} must be a string")

    if "allowed-tools" in fm:
        allowed_tools = fm["allowed-tools"]
        if portable_or_codex and not isinstance(allowed_tools, str):
            errors.append(
                "frontmatter: allowed-tools must be a string for portable and codex"
            )
        elif not isinstance(allowed_tools, (str, list)):
            errors.append("frontmatter: allowed-tools must be a string or list")
        elif isinstance(allowed_tools, list) and any(
            not isinstance(item, str) for item in allowed_tools
        ):
            errors.append("frontmatter: allowed-tools list items must be strings")
        tools = allowed_tools if isinstance(allowed_tools, list) else [allowed_tools]
        if any(isinstance(item, str) and BROAD_SHELL_RE.search(item) for item in tools):
            warnings.append(
                "frontmatter: allowed-tools grants overly broad shell wildcard (prefer scoped commands)"
            )

    for key in {"disallowed-tools", "paths", "arguments"}:
        if key not in fm:
            continue
        value = fm[key]
        if not isinstance(value, (str, list)):
            errors.append(f"frontmatter: {key} must be a string or list")
        elif isinstance(value, list) and any(not isinstance(item, str) for item in value):
            errors.append(f"frontmatter: {key} list items must be strings")

    if "context" in fm and fm["context"] != "fork":
        errors.append("frontmatter: context must be 'fork'")
    if "shell" in fm and fm["shell"] not in ("bash", "powershell"):
        errors.append("frontmatter: shell must be 'bash' or 'powershell'")
    if (
        any(key in fm for key in {"agent", "background"})
        and fm.get("context") != "fork"
    ):
        warnings.append("frontmatter: agent/background has no effect without context: fork")
    if "when_to_use" in fm and isinstance(description, str):
        combined = f"{description} {fm['when_to_use']}"
        if len(combined) > 1536:
            warnings.append(
                "frontmatter: description + when_to_use exceeds Claude's "
                "1536-character listing budget"
            )

    if not fm_error and not body.strip():
        errors.append("SKILL.md body is empty")

    for entry in sorted(root.rglob("*")):
        if "__pycache__" in entry.parts:
            continue
        if entry.is_symlink():
            resolved_entry = entry.resolve()
            try:
                resolved_entry.relative_to(root)
            except ValueError:
                rel_entry = entry.relative_to(root).as_posix()
                errors.append(f"symlink escapes skill root: {rel_entry} -> {resolved_entry}")

    files = list(all_files(root))
    for path in files:
        rel = path.relative_to(root)
        if path.name in OS_JUNK or (path.name in DOC_JUNK and rel.parts[0] != "assets"):
            errors.append(f"junk file not allowed: {rel.as_posix()}")
        if path.name == "SKILL.md" and path != skill:
            errors.append(
                f"nested SKILL.md not allowed (rename templates to SKILL.template.md): {rel.as_posix()}"
            )
        if path.suffix in {".md", ".py", ".sh", ".toml", ".yaml", ".yml", ".json"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            if ("[" + "TODO") in text:
                errors.append(f"template placeholder remains: {rel.as_posix()}")
            for lineno, line in enumerate(text.splitlines(), 1):
                if any(
                    not PLACEHOLDER_SECRET_RE.match(m.group(1) or m.group(2))
                    for m in SECRET_RE.finditer(line)
                ):
                    errors.append(f"possible embedded secret: {rel.as_posix()}:{lineno}")
                    break

    openai_yaml = root / "agents" / "openai.yaml"
    if "codex" in runtimes and openai_yaml.is_file():
        oy_data, oy_err = parse_yaml_mapping(
            openai_yaml.read_text(encoding="utf-8", errors="replace"),
            "agents/openai.yaml",
        )
        if oy_err:
            errors.append(f"agents/openai.yaml: {oy_err}")
        elif oy_data is not None:
            interface = oy_data.get("interface")
            if interface is not None:
                if not isinstance(interface, dict):
                    errors.append("agents/openai.yaml: interface must be a mapping")
                else:
                    for icon_key in ("icon_small", "icon_large"):
                        icon_val = interface.get(icon_key)
                        if isinstance(icon_val, str) and icon_val.strip():
                            resolved_icon = (root / icon_val).resolve()
                            try:
                                resolved_icon.relative_to(root)
                            except ValueError:
                                errors.append(f"agents/openai.yaml: interface.{icon_key} escapes skill root: {icon_val}")
                            else:
                                if not resolved_icon.is_file():
                                    errors.append(f"agents/openai.yaml: interface.{icon_key} not found: {icon_val}")
                    default_prompt = interface.get("default_prompt")
                    codex_name = name.strip() if isinstance(name, str) and name.strip() else root.name
                    if (
                        isinstance(default_prompt, str)
                        and default_prompt.strip()
                        and f"${codex_name}" not in default_prompt
                    ):
                        warnings.append(
                            f"agents/openai.yaml: interface.default_prompt does not mention ${codex_name}"
                        )
            policy = oy_data.get("policy")
            if policy is not None:
                if not isinstance(policy, dict):
                    errors.append("agents/openai.yaml: policy must be a mapping")
                elif "allow_implicit_invocation" in policy and type(policy["allow_implicit_invocation"]) is not bool:
                    errors.append("agents/openai.yaml: policy.allow_implicit_invocation must be boolean")

    for dirname in RESOURCE_DIRS:
        directory = root / dirname
        if directory.exists() and not any(all_files(directory)):
            errors.append(f"empty resource directory: {dirname}/")

    md_files = [p for p in files if p.suffix.lower() == ".md"]
    texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in md_files}
    slugs = {p: heading_slugs(text) for p, text in texts.items()}
    graph = defaultdict(set)
    direct_targets = defaultdict(set)
    for path, text in texts.items():
        rel = path.relative_to(root).as_posix()
        clean = clean_markdown(text)
        definitions = {key.casefold(): target for key, target in REF_DEF_RE.findall(clean)}
        for label, ref in REF_USE_RE.findall(clean):
            if (ref or label).casefold() not in definitions:
                errors.append(f"undefined reference-style link in {rel}: [{ref or label}]")
        for target in local_targets(path, text):
            if is_external(target):
                continue
            path_part, _, fragment = target.partition("#")
            resolved = path if not path_part else (path.parent / path_part).resolve()
            try:
                resolved.relative_to(root)
            except ValueError:
                errors.append(f"local link escapes skill root in {rel}: {target}")
                continue
            if not resolved.exists():
                errors.append(f"broken local link in {rel}: {target}")
                continue
            if resolved.is_file():
                direct_targets[path].add(resolved)
            if resolved.is_file() and resolved.suffix.lower() == ".md":
                graph[path].add(resolved)
                if fragment and fragment not in slugs.get(resolved, set()):
                    warnings.append(f"anchor not found from {rel}: {target}")

    reachable = {skill}
    queue = deque([skill])
    while queue:
        for linked in graph.get(queue.popleft(), set()):
            if linked not in reachable:
                reachable.add(linked)
                queue.append(linked)
    ref_dir = root / "references"
    if ref_dir.exists():
        for ref in (p for p in md_files if ref_dir in p.parents):
            if ref not in reachable:
                errors.append(f"orphan reference not reachable from SKILL.md: {ref.relative_to(root).as_posix()}")
            lines = len(texts[ref].splitlines())
            if lines > TOC_THRESHOLD:
                head = "\n".join(texts[ref].splitlines()[:60])
                if not TOC_RE.search(head):
                    warnings.append(f"long reference lacks TOC: {ref.relative_to(root).as_posix()} ({lines} lines)")

    reachable_text = "\n".join(texts[path] for path in reachable)
    for path in reachable:
        rel = path.relative_to(root).as_posix()
        text = texts[path]
        clean = clean_markdown(text)
        for match in EAGER_AT_IMPORT_RE.findall(clean):
            warnings.append(
                f"eager @-import in {rel} may force-load context (use a Markdown link instead): {match}"
            )
        for m in SHELL_FENCE_RE.finditer(text):
            lang = (m.group(1) if m.group(2) is not None else m.group(3) or "").lower()
            block = m.group(2) if m.group(2) is not None else (m.group(4) or "")
            if lang in SHELL_LANGS:
                for cmd in BARE_SCRIPT_RE.findall(block):
                    warnings.append(
                        f"bare-path script invocation in {rel} (invoke via interpreter in case +x is stripped): {cmd}"
                    )
    linked_resources = set()
    for path in reachable:
        linked_resources.update(direct_targets.get(path, set()))
    resources = {
        path
        for path in files
        if path.relative_to(root).parts[0] in RESOURCE_DIRS
        and not (path.suffix.lower() == ".md" and ref_dir in path.parents)
    }
    linked_resources.update(
        resource for resource in resources
        if mentions_resource(resource.relative_to(root), reachable_text)
    )
    if openai_yaml in resources:
        linked_resources.add(openai_yaml)
    pending = list(linked_resources & resources)
    while pending:
        source = pending.pop()
        if source.suffix.lower() not in {".py", ".sh", ".md", ".toml", ".yaml", ".yml", ".json"}:
            continue
        source_text = source.read_text(encoding="utf-8", errors="replace")
        imports = imported_modules(source_text) if source.suffix == ".py" else set()
        for candidate in resources - linked_resources:
            rel = candidate.relative_to(root)
            if (mentions_resource(rel, source_text)
                    or (source != openai_yaml and mentions_resource(Path(candidate.name), source_text))
                    or (candidate.suffix == ".py" and candidate.stem in imports)):
                linked_resources.add(candidate)
                pending.append(candidate)

    for resource in resources - linked_resources:
        rel = resource.relative_to(root)
        if rel.parts[:2] == ("scripts", "tests") or (
            rel.parent == Path("scripts") and rel.name.startswith("test_")
        ):
            continue
        errors.append(f"orphan resource not reachable from SKILL.md: {rel.as_posix()}")

    for script in (p for p in files if p.parts and "scripts" in p.parts):
        rel = script.relative_to(root).as_posix()
        if script.suffix == ".py":
            env = {**os.environ, "PYTHONPYCACHEPREFIX": "/tmp/agent-skill-validator-pycache"}
            proc = subprocess.run([sys.executable, "-m", "py_compile", str(script)], capture_output=True, text=True, env=env)
            if proc.returncode:
                errors.append(f"Python syntax error in {rel}: {proc.stderr.strip().splitlines()[-1]}")
        elif script.suffix == ".sh":
            proc = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
            if proc.returncode:
                errors.append(f"shell syntax error in {rel}: {proc.stderr.strip()}")
        if (
            script.suffix in {".py", ".sh", ".js", ".ts", ".rb"}
            and not script.name.startswith("test_")
        ):
            script_text = script.read_text(encoding="utf-8", errors="replace")
            if STUB_MARKER_RE.search(script_text):
                warnings.append(f"stub or placeholder marker in script: {rel}")

    if supply_chain:
        if hooks is not None:
            warnings.append(
                "supply-chain: frontmatter hooks execute commands while the skill is active"
            )
        if LOAD_TIME_SHELL_RE.search(FENCE_RE.sub("", body)):
            warnings.append("supply-chain: Claude Code load-time shell expansion in SKILL.md")
        for path in files:
            if path.suffix not in {".md", ".py", ".sh", ".js", ".ts", ".rb", ".toml", ".yaml", ".yml", ".json"}:
                continue
            rel = path.relative_to(root).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            body_text = text[1:] if text.startswith("\ufeff") else text
            if INVISIBLE_UNICODE_RE.search(text) or "\ufeff" in body_text:
                warnings.append(f"supply-chain: invisible or bidi Unicode character in {rel}")
            if PUNYCODE_URL_RE.search(text):
                warnings.append(f"supply-chain: punycode URL in {rel}")
            if GLOBAL_INST_RE.search(text):
                warnings.append(f"supply-chain: references global instruction file in {rel}")
            if SECURITY_BYPASS_RE.search(text):
                warnings.append(f"supply-chain: security-bypass flag in {rel}")
            if path.suffix == ".md":
                code_spans = [m.group(0) for m in FENCE_RE.finditer(text)] + [
                    m.group(0) for m in INLINE_CODE_RE.finditer(FENCE_RE.sub("", text))
                ]
                exec_text = "\n".join(code_spans)
            else:
                exec_text = text
            if PIPE_TO_SHELL_RE.search(exec_text):
                warnings.append(f"supply-chain: pipe-to-shell command in {rel}")
            for pkg in UNPINNED_RUNNER_RE.findall(exec_text):
                if pkg in {".", "./"} or pkg.startswith(("./", "../")):
                    continue
                if not PINNED_PKG_RE.search(pkg):
                    warnings.append(f"supply-chain: unpinned package runner in {rel}: {pkg}")

    line_count = body.count("\n") + 1
    word_count = len(body.split())
    if line_count > MAX_BODY_LINES:
        warnings.append(f"SKILL.md exceeds line budget: {line_count}>{MAX_BODY_LINES}")
    if word_count > MAX_BODY_WORDS:
        warnings.append(f"SKILL.md exceeds word budget: {word_count}>{MAX_BODY_WORDS}")
    return sorted(set(errors)), sorted(set(warnings))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--runtime",
        action="append",
        choices=RUNTIMES,
        dest="runtimes",
        help="validation profile; repeat to require compatibility with several runtimes",
    )
    parser.add_argument(
        "--supply-chain",
        action="store_true",
        help="enable opt-in supply-chain and security-hygiene warnings",
    )
    parser.add_argument("skill", type=Path)
    args = parser.parse_args()
    runtimes = tuple(dict.fromkeys(args.runtimes or ("portable",)))
    errors, warnings = validate(args.skill.resolve(), runtimes, supply_chain=args.supply_chain)
    for warning in warnings:
        print(f"[WARN] {warning}")
    for error in errors:
        print(f"[ERROR] {error}")
    if errors:
        print(f"FAIL — {len(errors)} error(s), {len(warnings)} warning(s)")
        raise SystemExit(1)
    print(f"PASS — 0 errors, {len(warnings)} warning(s)")


if __name__ == "__main__":
    main()
