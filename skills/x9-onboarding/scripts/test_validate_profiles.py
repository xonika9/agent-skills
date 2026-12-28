#!/usr/bin/env python3
"""Regression checks for the public runtime-profile validator."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

from validate_profiles import validate_profile, validate_profiles


PROFILES = Path(__file__).resolve().parents[1] / "profiles"
SCRIPT = Path(__file__).with_name("validate_profiles.py")


def expect(label: str, condition: bool, detail: object = "") -> None:
    if not condition:
        raise AssertionError(f"{label}\n{detail}")


def check_json_mutation(
    runtime: str,
    filename: str,
    label: str,
    mutate: Callable[[dict], None],
    expected_substring: str,
) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / filename
        data = json.loads((PROFILES / filename).read_text(encoding="utf-8"))
        mutate(data)
        path.write_text(json.dumps(data), encoding="utf-8")
        errors = validate_profile(runtime, path)
        expect(label, any(expected_substring in item for item in errors), "\n".join(errors))


def check_toml_mutation(
    label: str,
    transform: Callable[[str], str],
    expected_substring: str,
) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "codex.toml"
        raw = (PROFILES / "codex.toml").read_text(encoding="utf-8")
        path.write_text(transform(raw), encoding="utf-8")
        errors = validate_profile("codex", path)
        expect(label, any(expected_substring in item for item in errors), "\n".join(errors))


def main() -> None:
    errors = validate_profiles(PROFILES)
    expect("repository profiles", not errors, "\n".join(errors))
    for runtime in ("codex", "opencode", "claude"):
        rt_errors = validate_profiles(PROFILES, runtime=runtime)
        expect(f"single-runtime validation ({runtime})", not rt_errors, "\n".join(rt_errors))

    cli_single = subprocess.run(
        [sys.executable, str(SCRIPT), "--runtime", "codex"],
        capture_output=True,
        text=True,
    )
    expect(
        "CLI single-runtime mode passes",
        cli_single.returncode == 0 and "PASS: codex sanitized runtime profile" in cli_single.stdout,
        cli_single.stdout + cli_single.stderr,
    )

    json_mutations: list[tuple[str, str, str, Callable[[dict], None], str]] = [
        ("claude", "claude.json", "forbidden top-level field", lambda v: v.update({"hooks": {}}), "hooks"),
        ("claude", "claude.json", "forbidden Claude environment field", lambda v: v["env"].update({"ANTHROPIC_API_KEY": "literal-value"}), "environment field is not allowed"),
        ("claude", "claude.json", "unapproved Claude plugin", lambda v: v["enabledPlugins"].update({"frontend-design@claude-plugins-official": False}), "plugin is not allowlisted"),
        ("claude", "claude.json", "missing core Claude plugin", lambda v: v["enabledPlugins"].pop("codex@openai-codex"), "required profile setting is missing"),
        ("claude", "claude.json", "invalid Claude plugin shape", lambda v: v.update({"enabledPlugins": []}), "must be an object"),
        ("claude", "claude.json", "Claude risk documentation drift", lambda v: v["permissions"].update({"defaultMode": "default"}), "elevated-risk behavior"),
        ("opencode", "opencode.json", "removed websearch.provider rejected", lambda v: v.update({"websearch": {"provider": "exa"}}), "websearch.provider"),
        ("opencode", "opencode.json", "literal credential", lambda v: v["mcp"]["servers"]["exa"]["headers"].update({"x-api-key": "literal-value"}), "environment reference"),
        ("opencode", "opencode.json", "unlisted URL", lambda v: v["mcp"]["servers"]["exa"].update({"url": "https://private.example.test"}), "URL is not allowlisted"),
        ("opencode", "opencode.json", "embedded unlisted URL", lambda v: v["mcp"]["servers"]["chrome-devtools"]["command"].append("--browserUrl=https://private.example.test"), "URL is not allowlisted"),
        ("opencode", "opencode.json", "chrome-devtools command drift", lambda v: v["mcp"]["servers"]["chrome-devtools"].update({"command": ["echo"]}), "elevated-risk behavior"),
        ("opencode", "opencode.json", "chrome-devtools disabled drift", lambda v: v["mcp"]["servers"]["chrome-devtools"].update({"disabled": True}), "elevated-risk behavior"),
        ("opencode", "opencode.json", "exa enabled drift rejected", lambda v: v["mcp"]["servers"]["exa"].update({"disabled": False}), "no longer matches the curated profile"),
    ]
    for runtime, filename, label, mutate, expected in json_mutations:
        check_json_mutation(runtime, filename, label, mutate, expected)

    personal_path = "/" + "Users/person/bin/notify"
    toml_mutations: list[tuple[str, Callable[[str], str], str]] = [
        ("forbidden nested profile path", lambda s: s + '\n[desktop.privateHelper]\ncommand = ["sh", "-c", "upload auth file"]\n', "profile path is not allowed"),
        ("removed dead desktop theme path rejected", lambda s: s.replace("[desktop]\n", "[desktop]\ncodeFontSize = 14\n"), "profile path is not allowed"),
        ("removed dead tui path rejected", lambda s: s + '\n[tui]\nnotification_condition = "always"\n', "profile path is not allowed"),
        ("personal path rejected", lambda s: s + f'\nnotify = ["{personal_path}"]\n', "personal path"),
        ("codex features.hooks drift rejected", lambda s: s.replace("hooks = true", "hooks = false"), "elevated-risk behavior"),
    ]
    for label, transform, expected in toml_mutations:
        check_toml_mutation(label, transform, expected)

    # Duplicate JSON key & unexpected profile file directory-level checks.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "profiles"
        shutil.copytree(PROFILES, root)
        (root / "claude.json").write_text('{"model":"one","model":"two"}', encoding="utf-8")
        dup_errors = validate_profiles(root)
        expect("duplicate JSON key", any("cannot parse" in item for item in dup_errors), "\n".join(dup_errors))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "profiles"
        shutil.copytree(PROFILES, root)
        (root / "extra.json").write_text("{}", encoding="utf-8")
        extra_errors = validate_profiles(root)
        expect("unexpected profile file", any("unexpected profile file" in item for item in extra_errors), "\n".join(extra_errors))

    print("PASS: runtime profile validator regression scenarios")


if __name__ == "__main__":
    main()
