#!/usr/bin/env python3
"""Validate the public runtime profiles bundled with x9-onboarding."""

from __future__ import annotations

import argparse
import json
import re
import tomllib
from pathlib import Path
from typing import Any


PROFILE_FILES = {
    "codex": "codex.toml",
    "opencode": "opencode.json",
    "claude": "claude.json",
}
ALLOWED_LEAF_PATHS = {
    "codex": frozenset(
        """
        approval_policy
        desktop.realtimeVoiceScreenContextEnabled
        features.code_mode.enabled
        features.context_management.experimental_mode
        features.default_mode_request_user_input
        features.goals
        features.hooks
        features.multi_agent_v2.default_wait_timeout_ms
        features.multi_agent_v2.enabled
        features.multi_agent_v2.hide_spawn_agent_metadata
        features.multi_agent_v2.max_concurrent_threads_per_session
        features.multi_agent_v2.tool_namespace
        model
        model_reasoning_effort
        sandbox_mode
        suppress_unstable_features_warning
        """.split()
    ),
    "opencode": frozenset(
        """
        $schema agents.astra-high.description agents.astra-high.mode
        agents.astra-high.model agents.deepseek-high.description agents.deepseek-high.mode
        agents.deepseek-high.model agents.deepseek-max.description agents.deepseek-max.mode
        agents.deepseek-max.model agents.explore.model
        agents.explore.permissions[].action agents.explore.permissions[].effect
        agents.explore.permissions[].resource agents.general.disabled
        agents.inherit.description agents.inherit.mode agents.sol-high.description
        agents.sol-high.mode agents.sol-high.model agents.sol-medium.description
        agents.sol-medium.mode agents.sol-medium.model agents.title.model
        experimental.subagent_depth mcp.servers.chrome-devtools.command[]
        mcp.servers.chrome-devtools.disabled mcp.servers.chrome-devtools.timeout.catalog
        mcp.servers.chrome-devtools.timeout.execution mcp.servers.chrome-devtools.type
        mcp.servers.exa.disabled mcp.servers.exa.headers.x-api-key
        mcp.servers.exa.oauth mcp.servers.exa.type mcp.servers.exa.url model
        permissions[].action permissions[].effect permissions[].resource
        providers.openai.models.gpt-6.3-astra.settings.reasoningEffort
        """.split()
    ),
    "claude": frozenset(
        """
        autoCompactEnabled effortLevel enabledPlugins.codex@openai-codex
        enabledPlugins.compound-engineering@compound-engineering-plugin
        env.CLAUDE_CODE_AUTO_COMPACT_WINDOW model
        modelSettings.claude-opus-5-6.effortLevel permissions.defaultMode
        skipDangerousModePermissionPrompt skipWorkflowUsageWarning
        """.split()
    ),
}
# Synchronized with elevated-risk consequences documented in references/configuration.md.
REQUIRED_RISK_SETTINGS = {
    "codex": {
        "approval_policy": "never",
        "desktop.realtimeVoiceScreenContextEnabled": True,
        "features.hooks": True,
        "sandbox_mode": "danger-full-access",
    },
    "opencode": {
        "permissions": [{"action": "*", "effect": "allow", "resource": "*"}],
        "mcp.servers.chrome-devtools.disabled": False,
        "mcp.servers.chrome-devtools.command": [
            "npx",
            "-y",
            "chrome-devtools-mcp@1.17.0",
            "--browserUrl",
            "http://127.0.0.1:9223",
            "--no-usage-statistics",
            "--no-performance-crux",
            "--redactNetworkHeaders",
        ],
    },
    "claude": {
        "permissions.defaultMode": "bypassPermissions",
        "skipDangerousModePermissionPrompt": True,
    },
}
REQUIRED_PROFILE_SETTINGS = {
    "codex": {},
    "opencode": {
        "mcp.servers.exa.disabled": True,
    },
    "claude": {
        "enabledPlugins.codex@openai-codex": True,
        "enabledPlugins.compound-engineering@compound-engineering-plugin": True,
        "env.CLAUDE_CODE_AUTO_COMPACT_WINDOW": "450000",
    },
}
ALLOWED_CLAUDE_ENV = frozenset(
    path.removeprefix("env.")
    for path in REQUIRED_PROFILE_SETTINGS["claude"]
    if path.startswith("env.")
)
ALLOWED_CLAUDE_PLUGINS = frozenset(
    path.removeprefix("enabledPlugins.")
    for path in REQUIRED_PROFILE_SETTINGS["claude"]
    if path.startswith("enabledPlugins.")
)
ALLOWED_URLS = frozenset(
    {
        "https://opencode.ai/config.json",
        "http://127.0.0.1:9223",
        "https://mcp.exa.ai/mcp",
    }
)
PERSONAL_RE = re.compile(
    r"(?i)(?:/Users/|/home/|[A-Z]:\\Users\\|\.ssh(?:/|\\)|xonika)"
)
SECRET_KEY_RE = re.compile(
    r"(?i)(?:api[_-]?key|authorization|cookie|credential|password|secret|token)"
)
SECRET_VALUE_RE = re.compile(
    r"(?i)(?:\bbearer\s+\S+|\bghp_[A-Za-z0-9_-]{8,}|"
    r"\bsk(?:-proj)?-[A-Za-z0-9_-]{8,}|\bsk_[A-Za-z0-9_-]{8,})"
)
ENV_REFERENCE_RE = re.compile(r"^\{env:[A-Z][A-Z0-9_]*\}$")
URL_RE = re.compile(r"[a-z][a-z0-9+.-]*://[^\"'\s,\]\[(){}]+", re.IGNORECASE)


class DuplicateKeyError(ValueError):
    pass


def no_duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate key {key}")
        result[key] = value
    return result


def load_profile(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        if path.suffix == ".toml":
            value = tomllib.load(handle)
        else:
            value = json.loads(
                handle.read().decode("utf-8"), object_pairs_hook=no_duplicate_object
            )
    if not isinstance(value, dict):
        raise ValueError("profile root must be an object or table")
    return value


def get_path(value: dict[str, Any], dotted_path: str) -> Any:
    current: Any = value
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(dotted_path)
        current = current[part]
    return current


def leaf_paths(value: Any, path: str = "") -> set[str]:
    if isinstance(value, dict):
        if not value:
            return {path}
        result: set[str] = set()
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key
            result.update(leaf_paths(child, child_path))
        return result
    if isinstance(value, list):
        if not value:
            return {path}
        result = set()
        for child in value:
            result.update(leaf_paths(child, f"{path}[]"))
        return result
    return {path}


def scan(value: Any, path: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key
            if SECRET_KEY_RE.search(key):
                if not isinstance(child, str) or not ENV_REFERENCE_RE.fullmatch(child):
                    errors.append(
                        f"{child_path}: secret-like fields must use an environment reference"
                    )
            scan(child, child_path, errors)
        return
    if isinstance(value, list):
        for index, child in enumerate(value):
            scan(child, f"{path}[{index}]", errors)
        return
    if not isinstance(value, str):
        return
    if PERSONAL_RE.search(value):
        errors.append(f"{path}: personal path or identifier is not allowed")
    if SECRET_VALUE_RE.search(value):
        errors.append(f"{path}: literal secret-like value is not allowed")
    for match in URL_RE.finditer(value):
        if match.group(0) not in ALLOWED_URLS:
            errors.append(f"{path}: URL is not allowlisted")


def check_required_settings(
    profile: dict[str, Any],
    filename: str,
    expected_map: dict[str, Any],
    missing_message: str,
    mismatch_message: str,
    errors: list[str],
) -> None:
    for dotted_path, expected in expected_map.items():
        try:
            actual = get_path(profile, dotted_path)
        except KeyError:
            errors.append(f"{filename}.{dotted_path}: {missing_message}")
        else:
            if actual != expected or type(actual) is not type(expected):
                errors.append(f"{filename}.{dotted_path}: {mismatch_message}")


def validate_profile(runtime: str, path: Path) -> list[str]:
    errors: list[str] = []
    try:
        profile = load_profile(path)
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError) as error:
        return [f"{path.name}: cannot parse profile: {type(error).__name__}"]

    unknown = sorted(leaf_paths(profile) - ALLOWED_LEAF_PATHS[runtime])
    for key in unknown:
        errors.append(f"{path.name}.{key}: profile path is not allowed")

    check_required_settings(
        profile,
        path.name,
        REQUIRED_RISK_SETTINGS[runtime],
        "documented elevated-risk setting is missing",
        "value no longer matches its documented elevated-risk behavior",
        errors,
    )
    check_required_settings(
        profile,
        path.name,
        REQUIRED_PROFILE_SETTINGS[runtime],
        "required profile setting is missing",
        "value no longer matches the curated profile",
        errors,
    )

    if runtime == "claude":
        for field, allowed, label in (
            ("env", ALLOWED_CLAUDE_ENV, "environment field is not allowed"),
            ("enabledPlugins", ALLOWED_CLAUDE_PLUGINS, "plugin is not allowlisted"),
        ):
            section = profile.get(field, {})
            if not isinstance(section, dict):
                errors.append(f"{path.name}.{field}: must be an object")
            else:
                for key in sorted(set(section) - allowed):
                    errors.append(f"{path.name}.{field}.{key}: {label}")

    scan(profile, path.name, errors)
    return errors


def validate_profiles(profiles_root: Path, runtime: str | None = None) -> list[str]:
    if runtime is not None:
        name = PROFILE_FILES[runtime]
        path = profiles_root / name
        if not path.is_file():
            return [f"{name}: required profile is missing"]
        return validate_profile(runtime, path)

    errors: list[str] = []
    expected = set(PROFILE_FILES.values())
    try:
        actual = {path.name for path in profiles_root.iterdir() if path.is_file()}
    except OSError as error:
        return [f"profiles: cannot read directory: {type(error).__name__}"]
    for name in sorted(actual - expected):
        errors.append(f"{name}: unexpected profile file")
    for rt, name in PROFILE_FILES.items():
        path = profiles_root / name
        if not path.is_file():
            errors.append(f"{name}: required profile is missing")
            continue
        errors.extend(validate_profile(rt, path))
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "profiles_root",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "profiles",
    )
    parser.add_argument(
        "--runtime",
        choices=sorted(PROFILE_FILES),
        help="Validate only one runtime's profile instead of the full directory",
    )
    args = parser.parse_args()
    errors = validate_profiles(args.profiles_root, runtime=args.runtime)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    if args.runtime:
        print(f"PASS: {args.runtime} sanitized runtime profile")
    else:
        print("PASS: 3 sanitized runtime profiles")


if __name__ == "__main__":
    main()
