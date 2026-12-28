#!/usr/bin/env python3
"""Regression checks for personal skill link verification and candidate exclusion parity."""

from __future__ import annotations

import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path


SCRIPT = Path(__file__).with_name("check_skill_links.py")


def make_skill(root: Path, name: str, supported_runtimes: list[str] | None = None) -> None:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
    if supported_runtimes is not None:
        decl = skill_dir / "references" / "onboarding.json"
        decl.parent.mkdir(parents=True, exist_ok=True)
        decl.write_text(
            json.dumps({"version": 1, "supported_runtimes": supported_runtimes, "requirements": []}),
            encoding="utf-8",
        )


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def expect(label: str, condition: bool, output: str = "") -> None:
    if not condition:
        raise AssertionError(f"{label}\n{output}")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        candidate = base / "candidate-skills"
        make_skill(candidate, "x9-alpha")
        make_skill(candidate, "x9-codex-only", supported_runtimes=["codex"])
        # Non-skill directory without SKILL.md must be ignored.
        (candidate / "x9-not-a-skill").mkdir()

        # 1. --print-remote-args emits both SKILL.md-backed names and Claude exclusions.
        spec = run(["--skills-root", str(candidate), "--print-remote-args"])
        expect("print-remote-args succeeds", spec.returncode == 0, spec.stdout + spec.stderr)
        tokens = shlex.split(spec.stdout.strip())
        expect(
            "remote args match candidate names and exclusions",
            tokens == ["--names", "x9-alpha", "x9-codex-only", "--exclude-claude", "x9-codex-only"],
            spec.stdout,
        )

        # 2. Read-only check reports missing links without mutating; --fix creates them cleanly.
        agents = base / "agents"
        claude = base / "claude"
        agents.mkdir()
        claude.mkdir()
        ro = run(["--skills-root", str(candidate), "--agents-dir", str(agents), "--claude-dir", str(claude)])
        expect("read-only check fails on missing links", ro.returncode == 1 and not list(agents.iterdir()), ro.stdout + ro.stderr)

        fixed = run(["--skills-root", str(candidate), "--agents-dir", str(agents), "--claude-dir", str(claude), "--fix"])
        expect("fix creates expected links", fixed.returncode == 0, fixed.stdout + fixed.stderr)
        expect("agents links both skills", {p.name for p in agents.iterdir()} == {"x9-alpha", "x9-codex-only"})
        expect("claude excludes codex-only skill", {p.name for p in claude.iterdir()} == {"x9-alpha"})

        # 3. Remote stale exclusion mismatch: remote excludes claude, candidate allows claude.
        remote = base / "remote-skills"
        make_skill(remote, "x9-alpha", supported_runtimes=["codex"])
        remote_agents = base / "remote-agents"
        remote_claude = base / "remote-claude"
        remote_agents.mkdir()
        remote_claude.mkdir()
        (remote_agents / "x9-alpha").symlink_to(remote / "x9-alpha")
        stale = run([
            "--skills-root", str(remote),
            "--agents-dir", str(remote_agents),
            "--claude-dir", str(remote_claude),
            "--names", "x9-alpha",
            "--exclude-claude",
        ])
        expect(
            "stale remote exclusion fails instead of silently passing",
            stale.returncode == 1 and "disagrees with candidate" in stale.stdout,
            stale.stdout + stale.stderr,
        )

        # Even with --fix, mismatched exclusion does not create a Claude link.
        stale_fix = run([
            "--skills-root", str(remote),
            "--agents-dir", str(remote_agents),
            "--claude-dir", str(remote_claude),
            "--names", "x9-alpha",
            "--exclude-claude",
            "--fix",
        ])
        expect(
            "fix refuses to create link while remote exclusion disagrees",
            stale_fix.returncode == 1 and not (remote_claude / "x9-alpha").exists(),
            stale_fix.stdout + stale_fix.stderr,
        )

        # 4. Reverse mismatch: remote allows claude, candidate excludes claude, and stale claude link exists.
        remote2 = base / "remote2-skills"
        make_skill(remote2, "x9-beta")
        r2_agents = base / "r2-agents"
        r2_claude = base / "r2-claude"
        r2_agents.mkdir()
        r2_claude.mkdir()
        (r2_agents / "x9-beta").symlink_to(remote2 / "x9-beta")
        (r2_claude / "x9-beta").symlink_to(r2_agents / "x9-beta")
        rev = run([
            "--skills-root", str(remote2),
            "--agents-dir", str(r2_agents),
            "--claude-dir", str(r2_claude),
            "--names", "x9-beta",
            "--exclude-claude", "x9-beta",
        ])
        expect(
            "reverse exclusion mismatch flags both stale onboarding.json and excluded claude link",
            rev.returncode == 1 and "disagrees with candidate" in rev.stdout and "excluded from Claude Code" in rev.stdout,
            rev.stdout + rev.stderr,
        )

    print("PASS: personal skill link checker regression scenarios")


if __name__ == "__main__":
    main()
