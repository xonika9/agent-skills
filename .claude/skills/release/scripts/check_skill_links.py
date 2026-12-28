#!/usr/bin/env python3
"""Verify that every public skill is linked into the personal skill directories.

Run locally from the repository, or on another machine by piping this file to
`python3 -` with arguments generated from the local candidate via
`--print-remote-args` so both skill names and Claude exclusions come from the
verified candidate rather than a potentially stale remote copy.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
from pathlib import Path


def claude_excluded(root: Path, names: list[str]) -> dict[str, str]:
    """Skills whose onboarding declaration restricts them to runtimes other than Claude Code."""
    excluded: dict[str, str] = {}
    for name in names:
        declaration = root / name / "references" / "onboarding.json"
        if not declaration.is_file():
            continue
        try:
            supported = json.loads(declaration.read_text(encoding="utf-8")).get("supported_runtimes")
        except (OSError, json.JSONDecodeError) as error:
            raise SystemExit(f"FAIL: cannot read {declaration}: {error}")
        if isinstance(supported, list) and "claude" not in supported:
            excluded[name] = "declared for " + ", ".join(supported)
    return excluded


def repo_skills_root() -> Path:
    return Path(__file__).resolve().parents[4] / "skills"


def discover_root(agents_dir: Path) -> Path:
    """Infer the canonical skills root from existing x9-* links."""
    roots = {
        entry.resolve().parent
        for entry in agents_dir.glob("x9-*")
        if entry.is_symlink() and (entry.resolve() / "SKILL.md").is_file()
    }
    if len(roots) != 1:
        found = ", ".join(sorted(map(str, roots))) or "none"
        raise SystemExit(f"FAIL: cannot infer one skills root from {agents_dir} (found: {found})")
    return roots.pop()


def uses_relative_links(directory: Path) -> bool:
    for entry in directory.glob("x9-*"):
        if entry.is_symlink():
            return not os.path.isabs(os.readlink(entry))
    return True


def published_skill_names(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--names", nargs="+", help="Expected skill names; implies root discovery")
    parser.add_argument(
        "--exclude-claude",
        nargs="*",
        default=None,
        help="Authoritative Claude-excluded skill names from the local candidate",
    )
    parser.add_argument(
        "--print-remote-args",
        action="store_true",
        help="Print shell-safe --names and --exclude-claude flags derived from the candidate skills root",
    )
    parser.add_argument("--skills-root", type=Path, help="Canonical skills directory")
    parser.add_argument("--agents-dir", type=Path, help="Override ~/.agents/skills")
    parser.add_argument("--claude-dir", type=Path, help="Override ~/.claude/skills")
    parser.add_argument("--fix", action="store_true", help="Create missing links; never replace entries")
    args = parser.parse_args()

    agents_dir = (args.agents_dir or (Path.home() / ".agents/skills")).expanduser()
    claude_dir = (args.claude_dir or (Path.home() / ".claude/skills")).expanduser()

    if args.print_remote_args:
        root = args.skills_root.resolve() if args.skills_root else repo_skills_root()
        names = published_skill_names(root)
        excluded = sorted(claude_excluded(root, names))
        print(shlex.join(["--names", *names, "--exclude-claude", *excluded]))
        return

    if args.skills_root:
        root = args.skills_root.resolve()
    elif args.names:
        root = discover_root(agents_dir)
    else:
        root = repo_skills_root()

    names = sorted(args.names or published_skill_names(root))
    local_present = [name for name in names if (root / name / "SKILL.md").is_file()]
    local_excluded = claude_excluded(root, local_present)

    problems: list[str] = []
    created: list[str] = []
    mismatched_exclusions: set[str] = set()

    if args.exclude_claude is not None:
        excluded_from_claude = {
            name: local_excluded.get(name, "excluded by candidate")
            for name in sorted(set(args.exclude_claude))
        }
        for name in local_present:
            in_candidate = name in excluded_from_claude
            in_local = name in local_excluded
            if in_candidate != in_local:
                mismatched_exclusions.add(name)
                problems.append(
                    f"{root / name}: remote onboarding.json Claude exclusion disagrees with candidate (sync pending?)"
                )
    else:
        excluded_from_claude = local_excluded

    expected = {
        agents_dir: {name: root / name for name in names},
        claude_dir: {
            name: agents_dir / name for name in names if name not in excluded_from_claude
        },
    }

    for directory, targets in expected.items():
        relative = uses_relative_links(directory)
        for name, target in targets.items():
            entry = directory / name
            if os.path.lexists(entry):
                if entry.resolve() != (root / name).resolve() or not (entry / "SKILL.md").is_file():
                    problems.append(f"{entry}: does not resolve to {root / name}")
                continue
            if not (root / name / "SKILL.md").is_file():
                problems.append(f"{entry}: missing, and {root / name} is absent (sync pending?)")
            elif directory == claude_dir and name in mismatched_exclusions:
                problems.append(f"{entry}: missing (not created because remote exclusion disagrees with candidate)")
            elif args.fix:
                directory.mkdir(parents=True, exist_ok=True)
                link = os.path.relpath(target, directory) if relative else str(target)
                entry.symlink_to(link)
                created.append(f"{entry} -> {link}")
            else:
                problems.append(f"{entry}: missing")

        for entry in sorted(directory.glob("x9-*")):
            if directory == claude_dir and entry.name in excluded_from_claude:
                problems.append(
                    f"{entry}: excluded from Claude Code ({excluded_from_claude[entry.name]})"
                )
                continue
            if entry.name in targets or not entry.is_symlink():
                continue
            if not entry.exists():
                problems.append(f"{entry}: broken link")
            elif entry.resolve().parent == root and entry.name not in names:
                problems.append(f"{entry}: points to a skill that is no longer published")

    for line in created:
        print(f"CREATED: {line}")
    if problems:
        print("FAIL: personal skill links are incomplete:")
        for problem in problems:
            print(f"- {problem}")
        raise SystemExit(1)
    excluded_label = ", ".join(sorted(excluded_from_claude)) or "none"
    print(f"PASS: {len(names)} skills linked from {agents_dir} and {claude_dir} (Claude Code excludes: {excluded_label})")


if __name__ == "__main__":
    main()
