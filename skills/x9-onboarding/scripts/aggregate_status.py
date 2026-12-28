#!/usr/bin/env python3
"""Inspect selected skills' onboarding contracts, probe safe local checks, and aggregate statuses.

Usage:
  aggregate_status.py --runtime <runtime> --probe [--catalog s1,s2] [--feature id=state]... [--component [kind:]id=state]... <skill>...
  aggregate_status.py [--skills-root <dir>] --runtime <runtime> <skill>...
  aggregate_status.py [--skills-root <dir>] --runtime <runtime> --facts <file|-> <skill>...

Without --probe or --facts, print the applicable requirements per skill.
With --probe, run safe local passive checks (shutil.which, allowlisted `<cmd> --version`,
manual -> EXPLICIT/USER_ACTION, and active-catalog matching), combine them with live
runtime facts supplied via --feature and --component, and print aggregated statuses.
With --facts, read a JSON object {skill: {requirement-id: {"coverage": ..., "readiness": ...}}}
holding one individual status per applicable requirement (other ids are ignored), and print
group and skill statuses.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

from validate_onboarding import (
    COMPONENT_ID_RE,
    FEATURE_IDS,
    RUNTIMES,
    TARGET_SKILL_RE,
    VERSION_COMMANDS,
    inspect_declaration,
    load_declaration,
)


DEFAULT_SKILLS_ROOT = Path(__file__).resolve().parents[2]
# Individual requirement statuses: coverage maps to the readiness values it can carry.
PAIRS = {
    "COMPLETE": {"READY", "NEEDS_SETUP", "PENDING_RESTART"},
    "PARTIAL": {"BLOCKED"},
    "EXPLICIT": {"USER_ACTION"},
}
# Group readiness when no member is READY, most significant first.
GROUP_READINESS_ORDER = ("PENDING_RESTART", "NEEDS_SETUP", "USER_ACTION", "BLOCKED")
# Skill base readiness, most significant first.
SKILL_READINESS_ORDER = ("BLOCKED", "USER_ACTION", "PENDING_RESTART", "NEEDS_SETUP", "READY")
LIVE_STATES = {
    "present": ("COMPLETE", "READY"),
    "absent": ("COMPLETE", "NEEDS_SETUP"),
    "pending-restart": ("COMPLETE", "PENDING_RESTART"),
    "unavailable": ("PARTIAL", "BLOCKED"),
}
VERSION_RE = re.compile(r"(\d+(?:\.\d+){1,2})")


def group_status(members: list[dict[str, str]]) -> dict[str, str]:
    if any(m["coverage"] == "COMPLETE" and m["readiness"] == "READY" for m in members):
        return {"coverage": "COMPLETE", "readiness": "READY"}
    readiness = next(r for r in GROUP_READINESS_ORDER if any(m["readiness"] == r for m in members))
    coverages = {m["coverage"] for m in members}
    coverage = "PARTIAL" if "PARTIAL" in coverages else "EXPLICIT" if "EXPLICIT" in coverages else "COMPLETE"
    return {"coverage": coverage, "readiness": readiness}


def skill_status(required_units: list[dict[str, str]], all_units: list[dict[str, str]]) -> dict[str, Any]:
    """Coverage spans every unit; base readiness spans required units only."""
    coverages = {u["coverage"] for u in all_units}
    coverage = "PARTIAL" if "PARTIAL" in coverages else "EXPLICIT" if "EXPLICIT" in coverages else "COMPLETE"
    readinesses = {u["readiness"] for u in required_units}
    readiness = next((r for r in SKILL_READINESS_ORDER if r in readinesses), "READY")
    return {"coverage": coverage, "readiness": readiness, "overall_ready": readiness == "READY" and coverage == "COMPLETE"}


def inspect_skill_dir(skills_root: Path, skill: str) -> tuple[Path | None, str | None]:
    """Resolve a skill directory (allowing top-level catalog symlinks) and require a regular SKILL.md."""
    skill_dir = skills_root / skill
    if skill_dir.is_symlink():
        try:
            target_dir = skill_dir.resolve(strict=True)
        except OSError:
            return None, f"{skill}: skill directory symlink is broken"
        if not target_dir.is_dir():
            return None, f"{skill}: skill directory symlink does not point to a directory"
    else:
        if not skill_dir.is_dir():
            return None, f"{skill}: skill does not exist below the skills root"
        target_dir = skill_dir

    skill_md = target_dir / "SKILL.md"
    try:
        skill_md_mode = skill_md.lstat().st_mode
    except OSError:
        return None, f"{skill}: SKILL.md is missing below the skills root"
    if stat.S_ISLNK(skill_md_mode):
        return None, f"{skill}/SKILL.md: file must not be a symbolic link"
    if not stat.S_ISREG(skill_md_mode):
        return None, f"{skill}/SKILL.md: must be a regular file"
    return target_dir, None


def resolve_skill(skills_root: Path, skill: str, runtime: str) -> dict[str, Any]:
    """Resolve a skill to a fixed outcome, or to the requirements applicable in the runtime."""
    result: dict[str, Any] = {"skill": skill}
    _, problem = inspect_skill_dir(skills_root, skill)
    if problem is not None:
        return {**result, "declaration": "invalid", "coverage": "PARTIAL", "readiness": "BLOCKED", "errors": [problem]}
    declaration, problem = inspect_declaration(skills_root / skill, allow_skill_symlink=True)
    if problem is not None:
        return {**result, "declaration": "invalid", "coverage": "PARTIAL", "readiness": "BLOCKED", "errors": [problem]}
    if declaration is None:
        return {**result, "declaration": "missing", "coverage": "COMPLETE", "readiness": "READY"}
    data, errors = load_declaration(declaration, skills_root, check_target_skills_exist=False)
    if data is None:
        return {**result, "declaration": "invalid", "coverage": "PARTIAL", "readiness": "BLOCKED", "errors": errors}
    supported = data.get("supported_runtimes")
    if supported is not None and runtime not in supported:
        return {**result, "declaration": "restricted", "coverage": "COMPLETE", "readiness": "BLOCKED"}
    applicable = [r for r in data["requirements"] if runtime in r.get("runtimes", RUNTIMES)]
    return {**result, "declaration": "checked", "requirements": applicable}


def parse_version_tuple(raw: str) -> tuple[int, ...]:
    return tuple(int(part) for part in raw.split("."))


def version_meets(detected: str, minimum: str) -> bool:
    left = parse_version_tuple(detected)
    right = parse_version_tuple(minimum)
    width = max(len(left), len(right))
    return left + (0,) * (width - len(left)) >= right + (0,) * (width - len(right))


class LocalProber:
    """Memoized passive local checks combined with caller-supplied live runtime facts."""

    def __init__(
        self,
        skills_root: Path,
        catalog: set[str] | None = None,
        features: dict[str, str] | None = None,
        components: dict[tuple[str | None, str], str] | None = None,
    ) -> None:
        self.skills_root = skills_root
        self.catalog = catalog
        self.features = features or {}
        self.components = components or {}
        self._which_cache: dict[str, str | None] = {}
        self._version_cache: dict[str, str | None] = {}

    def _which(self, command: str) -> str | None:
        if command not in self._which_cache:
            self._which_cache[command] = shutil.which(command)
        return self._which_cache[command]

    def _command_version(self, command: str) -> str | None:
        if command not in VERSION_COMMANDS:
            return None
        if command not in self._version_cache:
            resolved = self._which(command)
            if resolved is None:
                self._version_cache[command] = None
                return None
            try:
                proc = subprocess.run(
                    [resolved, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError):
                self._version_cache[command] = None
                return None
            if proc.returncode != 0:
                self._version_cache[command] = None
                return None
            match = VERSION_RE.search(proc.stdout or proc.stderr or "")
            self._version_cache[command] = match.group(1) if match else None
        return self._version_cache[command]

    def probe_requirement(self, requirement: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
        """Return (status_pair, safe_evidence) for one validated requirement."""
        check = requirement["check"]
        check_type = check["type"]

        if check_type == "manual":
            return (
                {"coverage": "EXPLICIT", "readiness": "USER_ACTION"},
                {"surface": "manual", "fact": "user-action"},
            )

        if check_type == "command-present":
            command = check["command"]
            present = self._which(command) is not None
            return (
                {"coverage": "COMPLETE", "readiness": "READY" if present else "NEEDS_SETUP"},
                {"surface": "PATH", "fact": "present" if present else "absent"},
            )

        if check_type == "command-version":
            command = check["command"]
            min_version = check["min_version"]
            if self._which(command) is None:
                return (
                    {"coverage": "COMPLETE", "readiness": "NEEDS_SETUP"},
                    {"surface": "PATH", "fact": "absent"},
                )
            detected = self._command_version(command)
            if detected is None:
                return (
                    {"coverage": "PARTIAL", "readiness": "BLOCKED"},
                    {"surface": "command-version", "fact": "unavailable"},
                )
            meets = version_meets(detected, min_version)
            return (
                {"coverage": "COMPLETE", "readiness": "READY" if meets else "NEEDS_SETUP"},
                {"surface": "command-version", "fact": "present" if meets else "absent", "version": detected},
            )

        if check_type == "skill-present":
            target = check["target_skill"]
            if self.catalog is None:
                return (
                    {"coverage": "PARTIAL", "readiness": "BLOCKED"},
                    {"surface": "active-skill-catalog", "fact": "unavailable"},
                )
            if target not in self.catalog:
                return (
                    {"coverage": "COMPLETE", "readiness": "NEEDS_SETUP"},
                    {"surface": "active-skill-catalog", "fact": "absent"},
                )
            _, problem = inspect_skill_dir(self.skills_root, target)
            if problem is not None:
                return (
                    {"coverage": "PARTIAL", "readiness": "BLOCKED"},
                    {"surface": "active-skill-catalog", "fact": "unavailable"},
                )
            return (
                {"coverage": "COMPLETE", "readiness": "READY"},
                {"surface": "active-skill-catalog", "fact": "present"},
            )

        if check_type == "runtime-feature":
            feature_id = check["feature_id"]
            state = self.features.get(feature_id, "unavailable")
            coverage, readiness = LIVE_STATES[state]
            return (
                {"coverage": coverage, "readiness": readiness},
                {"surface": "live-runtime", "fact": state},
            )

        if check_type == "runtime-component":
            component_id = check["component_id"]
            kind = requirement["kind"]
            state = self.components.get((kind, component_id))
            if state is None:
                state = self.components.get((None, component_id), "unavailable")
            coverage, readiness = LIVE_STATES[state]
            return (
                {"coverage": coverage, "readiness": readiness},
                {"surface": f"live-{kind}-catalog", "fact": state},
            )

        return (
            {"coverage": "PARTIAL", "readiness": "BLOCKED"},
            {"surface": "unknown", "fact": "unavailable"},
        )


def aggregate(
    resolved: dict[str, Any],
    facts: dict[str, Any],
    *,
    evidence_by_id: dict[str, dict[str, str]] | None = None,
    include_details: bool = False,
    full_details: bool = False,
) -> dict[str, Any]:
    requirements = resolved["requirements"]
    units: dict[str, dict[str, str]] = {}
    for requirement in requirements:
        fact = facts.get(requirement["id"])
        if not isinstance(fact, dict) or set(fact) != {"coverage", "readiness"}:
            raise ValueError(f"{resolved['skill']}: {requirement['id']}: fact must hold exactly coverage and readiness")
        coverage, readiness = fact["coverage"], fact["readiness"]
        if not (isinstance(coverage, str) and isinstance(readiness, str) and readiness in PAIRS.get(coverage, ())):
            raise ValueError(f"{resolved['skill']}: {requirement['id']}: unsupported coverage and readiness pair")
        if requirement["check"]["type"] == "manual" and (coverage, readiness) != ("EXPLICIT", "USER_ACTION"):
            raise ValueError(
                f"{resolved['skill']}: {requirement['id']}: manual requirements must be EXPLICIT and USER_ACTION"
            )
        units[requirement["id"]] = {"coverage": coverage, "readiness": readiness}

    members_by_group: dict[str, list[str]] = {}
    for requirement in requirements:
        if "group" in requirement:
            members_by_group.setdefault(requirement["group"], []).append(requirement["id"])
    groups = {g: group_status([units[i] for i in ids]) for g, ids in members_by_group.items()}

    rows = []
    ready_ids = []
    for requirement in requirements:
        req_id = requirement["id"]
        unit = units[req_id]
        group = requirement.get("group")
        group_ready = group is not None and groups[group]["readiness"] == "READY"
        needs_guidance = unit["readiness"] != "READY" and not group_ready
        if include_details and not full_details and not needs_guidance:
            ready_ids.append(req_id)
            continue
        row: dict[str, Any] = {
            "id": req_id,
            "level": requirement["level"],
            **({"group": group} if group else {}),
            **unit,
            "needs_guidance": needs_guidance,
        }
        if include_details:
            row["kind"] = requirement["kind"]
            if evidence_by_id and req_id in evidence_by_id:
                row["evidence"] = evidence_by_id[req_id]
            row["needed_for"] = requirement["needed_for"]
            row["check"] = requirement["check"]
            row["guidance_id"] = requirement["guidance_id"]
        rows.append(row)

    ungrouped = [units[r["id"]] for r in requirements if "group" not in r]
    group_units = list(groups.values())
    required_ungrouped = [units[r["id"]] for r in requirements if "group" not in r and r["level"] == "required"]
    summary = skill_status(required_ungrouped + group_units, ungrouped + group_units)
    result: dict[str, Any] = {
        "skill": resolved["skill"],
        "declaration": "checked",
        **summary,
    }
    if groups or not include_details:
        result["groups"] = [{"group": g, **status} for g, status in groups.items()]
    if include_details and not full_details:
        result["ready_requirements"] = ready_ids
    result["requirements"] = rows
    return result


def parse_catalog(raw_entries: list[str] | None) -> set[str] | None:
    if raw_entries is None:
        return None
    catalog: set[str] = set()
    for entry in raw_entries:
        for item in entry.split(","):
            name = item.strip()
            if not name:
                continue
            if not TARGET_SKILL_RE.fullmatch(name):
                raise ValueError(f"invalid catalog skill name: {name}")
            catalog.add(name)
    return catalog


def parse_features(raw_entries: list[str] | None) -> dict[str, str]:
    features: dict[str, str] = {}
    for entry in raw_entries or ():
        feature_id, sep, state = entry.partition("=")
        if not sep or feature_id not in FEATURE_IDS or state not in LIVE_STATES:
            raise ValueError(f"invalid --feature value: {entry}")
        features[feature_id] = state
    return features


def parse_components(raw_entries: list[str] | None) -> dict[tuple[str | None, str], str]:
    components: dict[tuple[str | None, str], str] = {}
    for entry in raw_entries or ():
        key, sep, state = entry.rpartition("=")
        if not sep or state not in LIVE_STATES or not key:
            raise ValueError(f"invalid --component value: {entry}")
        kind: str | None = None
        component_id = key
        if key.startswith(("agent:", "mcp:")):
            kind, component_id = key.split(":", 1)
        if not COMPONENT_ID_RE.fullmatch(component_id):
            raise ValueError(f"invalid --component identifier: {entry}")
        components[(kind, component_id)] = state
    return components


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--skills-root",
        type=Path,
        default=DEFAULT_SKILLS_ROOT,
        help="package or installed skills root (defaults to this loaded package's skills/ root)",
    )
    parser.add_argument("--runtime", choices=sorted(RUNTIMES), required=True)
    parser.add_argument("--facts", help="JSON file with individual statuses, or - for stdin")
    parser.add_argument(
        "--probe",
        action="store_true",
        help="Run safe local passive checks and combine with --catalog/--feature/--component facts",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="With --probe, include needed_for, check, and guidance_id on READY rows too",
    )
    parser.add_argument(
        "--catalog",
        action="append",
        help="Comma-separated or repeated active x9-* skill names from the live runtime catalog (with --probe)",
    )
    parser.add_argument(
        "--feature",
        action="append",
        help="Live runtime feature fact <feature_id>=<present|absent|pending-restart|unavailable> (with --probe)",
    )
    parser.add_argument(
        "--component",
        action="append",
        help="Live runtime component fact [agent:|mcp:]<component_id>=<present|absent|pending-restart|unavailable> (with --probe)",
    )
    parser.add_argument("skills", nargs="+")
    args = parser.parse_args()

    if args.probe and args.facts is not None:
        print("ERROR: --probe and --facts cannot be used together", file=sys.stderr)
        return 2
    if not args.probe and (args.catalog is not None or args.feature or args.component or args.full):
        print("ERROR: --catalog, --feature, --component, and --full require --probe", file=sys.stderr)
        return 2

    skills_root = args.skills_root.resolve()
    if not skills_root.is_dir():
        print("ERROR: skills root is not a directory", file=sys.stderr)
        return 2
    if any(not TARGET_SKILL_RE.fullmatch(name) for name in args.skills):
        print("ERROR: skill names must use x9- lowercase hyphen-case", file=sys.stderr)
        return 2

    prober: LocalProber | None = None
    if args.probe:
        try:
            prober = LocalProber(
                skills_root=skills_root,
                catalog=parse_catalog(args.catalog),
                features=parse_features(args.feature),
                components=parse_components(args.component),
            )
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    facts_by_skill: dict[str, Any] | None = None
    if args.facts is not None:
        try:
            raw = sys.stdin.read() if args.facts == "-" else Path(args.facts).read_text(encoding="utf-8")
            facts_by_skill = json.loads(raw)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            print("ERROR: facts are not readable JSON", file=sys.stderr)
            return 2
        if not isinstance(facts_by_skill, dict):
            print("ERROR: facts must be a JSON object keyed by skill", file=sys.stderr)
            return 2

    output = []
    for skill in args.skills:
        resolved = resolve_skill(skills_root, skill, args.runtime)
        if resolved["declaration"] != "checked":
            output.append(resolved)
            continue
        if prober is not None:
            skill_facts: dict[str, dict[str, str]] = {}
            evidence_by_id: dict[str, dict[str, str]] = {}
            for req in resolved["requirements"]:
                status, evidence = prober.probe_requirement(req)
                skill_facts[req["id"]] = status
                evidence_by_id[req["id"]] = evidence
            output.append(
                aggregate(
                    resolved,
                    skill_facts,
                    evidence_by_id=evidence_by_id,
                    include_details=True,
                    full_details=args.full,
                )
            )
            continue
        if facts_by_skill is None:
            output.append(resolved)
            continue
        try:
            skill_facts_input = facts_by_skill.get(skill)
            if not isinstance(skill_facts_input, dict):
                raise ValueError(f"{skill}: facts are missing for this skill")
            output.append(aggregate(resolved, skill_facts_input))
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    json.dump(output, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
