#!/usr/bin/env python3
"""Regression checks for onboarding status aggregation and local probing."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from aggregate_status import aggregate as aggregate_in_process


SCRIPT = Path(__file__).with_name("aggregate_status.py")

READY = {"coverage": "COMPLETE", "readiness": "READY"}
SETUP = {"coverage": "COMPLETE", "readiness": "NEEDS_SETUP"}
RESTART = {"coverage": "COMPLETE", "readiness": "PENDING_RESTART"}
BLOCKED = {"coverage": "PARTIAL", "readiness": "BLOCKED"}
USER = {"coverage": "EXPLICIT", "readiness": "USER_ACTION"}


def requirement(
    identifier: str,
    level: str = "required",
    group: str | None = None,
    runtimes: list[str] | None = None,
    *,
    kind: str = "command",
    check: dict[str, object] | None = None,
    guidance_id: str = "install-command",
) -> dict[str, object]:
    data: dict[str, object] = {
        "id": identifier,
        "kind": kind,
        "level": level,
        "needed_for": "Checking the local requirement.",
        "check": check or {"type": "command-present", "command": "toolctl"},
        "guidance_id": guidance_id,
    }
    if group:
        data["group"] = group
    if runtimes:
        data["runtimes"] = runtimes
    return data


def make_root(tmp: str, declarations: dict[str, object], *, bare_skills: list[str] | None = None) -> Path:
    root = Path(tmp) / "skills"
    root.mkdir()
    for name, data in declarations.items():
        skill_dir = root / name
        (skill_dir / "references").mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
        (skill_dir / "references" / "onboarding.json").write_text(
            data if isinstance(data, str) else json.dumps(data), encoding="utf-8"
        )
    for name in bare_skills or ():
        skill_dir = root / name
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
    return root


def run(
    root: Path | None,
    skills: list[str],
    facts: object | None = None,
    runtime: str = "claude",
    extra_args: list[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, str(SCRIPT), "--runtime", runtime]
    if root is not None:
        command += ["--skills-root", str(root)]
    if facts is not None:
        command += ["--facts", "-"]
    if extra_args:
        command += extra_args
    return subprocess.run(
        command + skills,
        input=json.dumps(facts) if facts is not None else None,
        capture_output=True,
        text=True,
    )


def expect(label: str, condition: bool, output: str = "") -> None:
    if not condition:
        raise AssertionError(f"{label}\n{output}")


def aggregate_direct(requirements: list[object], facts: dict[str, object]) -> dict[str, object]:
    resolved = {"skill": "x9-demo", "declaration": "checked", "requirements": requirements}
    return aggregate_in_process(resolved, facts)


def check_status(
    label: str,
    requirements: list[object],
    facts: dict[str, object],
    coverage: str,
    readiness: str,
    overall: bool,
) -> dict[str, object]:
    out = aggregate_direct(requirements, facts)
    expect(
        label,
        (out["coverage"], out["readiness"], out["overall_ready"]) == (coverage, readiness, overall),
        json.dumps(out),
    )
    return out


def test_group_collapsing() -> None:
    group = [requirement("a", group="g"), requirement("b", group="g"), requirement("c", group="g")]
    out = check_status(
        "ready member hides unresolved alternatives",
        group,
        {"a": READY, "b": BLOCKED, "c": USER},
        "COMPLETE",
        "READY",
        True,
    )
    expect("unused alternatives need no guidance", not any(r["needs_guidance"] for r in out["requirements"]), json.dumps(out))
    expect("group row is reported", out["groups"] == [{"group": "g", **READY}], json.dumps(out))

    cases = [
        ("pending restart outranks setup", {"a": SETUP, "b": RESTART, "c": BLOCKED}, "PENDING_RESTART"),
        ("setup outranks user action", {"a": SETUP, "b": USER, "c": BLOCKED}, "NEEDS_SETUP"),
        ("user action outranks blocked", {"a": USER, "b": BLOCKED, "c": BLOCKED}, "USER_ACTION"),
        ("blocked alone", {"a": BLOCKED, "b": BLOCKED, "c": BLOCKED}, "BLOCKED"),
    ]
    for label, facts, readiness in cases:
        out = aggregate_direct(group, facts)
        expect(label, out["groups"][0]["readiness"] == readiness, json.dumps(out))

    coverage_cases = [
        ("partial member makes group partial", {"a": SETUP, "b": USER, "c": BLOCKED}, "PARTIAL"),
        ("explicit member without partial", {"a": SETUP, "b": USER, "c": SETUP}, "EXPLICIT"),
        ("all complete", {"a": SETUP, "b": RESTART, "c": SETUP}, "COMPLETE"),
    ]
    for label, facts, coverage in coverage_cases:
        out = aggregate_direct(group, facts)
        expect(label, out["groups"][0]["coverage"] == coverage, json.dumps(out))

    out = aggregate_direct(group, {"a": SETUP, "b": BLOCKED, "c": BLOCKED})
    expect("members of an unready group keep guidance", all(r["needs_guidance"] for r in out["requirements"]), json.dumps(out))


def test_skill_precedence() -> None:
    reqs = [requirement("a"), requirement("b")]
    check_status("blocked outranks everything", reqs, {"a": BLOCKED, "b": USER}, "PARTIAL", "BLOCKED", False)
    check_status("user action outranks restart", reqs, {"a": USER, "b": RESTART}, "EXPLICIT", "USER_ACTION", False)
    check_status("restart outranks setup", reqs, {"a": RESTART, "b": SETUP}, "COMPLETE", "PENDING_RESTART", False)
    check_status("setup outranks ready", reqs, {"a": SETUP, "b": READY}, "COMPLETE", "NEEDS_SETUP", False)
    check_status("all ready", reqs, {"a": READY, "b": READY}, "COMPLETE", "READY", True)
    check_status(
        "partial coverage is never overall ready",
        [requirement("a"), requirement("b", level="optional")],
        {"a": READY, "b": BLOCKED},
        "PARTIAL",
        "READY",
        False,
    )
    check_status(
        "explicit coverage is never overall ready",
        [requirement("a"), requirement("b", level="optional")],
        {"a": READY, "b": USER},
        "EXPLICIT",
        "READY",
        False,
    )


def test_optional_and_groups_together() -> None:
    reqs = [requirement("opt", level="optional"), requirement("a", group="g"), requirement("b", group="g")]
    out = check_status(
        "optional rows affect coverage only",
        reqs,
        {"opt": SETUP, "a": READY, "b": USER},
        "COMPLETE",
        "READY",
        True,
    )
    expect("optional row keeps its guidance", out["requirements"][0]["needs_guidance"], json.dumps(out))
    check_status(
        "group coverage reaches the skill",
        reqs,
        {"opt": READY, "a": SETUP, "b": USER},
        "EXPLICIT",
        "NEEDS_SETUP",
        False,
    )


def test_runtime_filtering_and_skill_outcomes() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = make_root(
            tmp,
            {
                "x9-plain": {"version": 1, "requirements": [requirement("a"), requirement("only-codex", runtimes=["codex"])]},
                "x9-limited": {"version": 1, "supported_runtimes": ["codex"], "requirements": []},
                "x9-broken": "{",
            },
            bare_skills=["x9-nodecl"],
        )
        # Empty directory without SKILL.md must NEVER be reported COMPLETE/READY.
        (root / "x9-empty").mkdir()
        result = run(root, ["x9-plain", "x9-limited", "x9-broken", "x9-nodecl", "x9-empty"])
        expect("plan runs", result.returncode == 0, result.stdout + result.stderr)
        plain, limited, broken, nodecl, empty = json.loads(result.stdout)
        expect("requirements are filtered by runtime", [r["id"] for r in plain["requirements"]] == ["a"], result.stdout)
        expect(
            "excluded runtime is complete and blocked",
            (limited["coverage"], limited["readiness"]) == ("COMPLETE", "BLOCKED"),
            result.stdout,
        )
        expect(
            "invalid declaration is partial and blocked",
            (broken["coverage"], broken["readiness"]) == ("PARTIAL", "BLOCKED") and broken["declaration"] == "invalid",
            result.stdout,
        )
        expect(
            "missing declaration with SKILL.md is complete and ready",
            (nodecl["coverage"], nodecl["readiness"]) == ("COMPLETE", "READY") and nodecl["declaration"] == "missing",
            result.stdout,
        )
        expect(
            "empty directory without SKILL.md is invalid and blocked",
            (empty["declaration"], empty["coverage"], empty["readiness"]) == ("invalid", "PARTIAL", "BLOCKED"),
            json.dumps(empty),
        )

        absent = json.loads(run(root, ["x9-absent"]).stdout)[0]
        expect(
            "nonexistent skill is partial and blocked",
            (absent["coverage"], absent["readiness"]) == ("PARTIAL", "BLOCKED"),
            json.dumps(absent),
        )

        result = run(
            root,
            ["x9-plain", "x9-limited", "x9-broken", "x9-nodecl"],
            {"x9-plain": {"a": READY, "only-codex": BLOCKED}},
            runtime="claude",
        )
        expect("facts for other runtimes are ignored", result.returncode == 0 and json.loads(result.stdout)[0]["overall_ready"], result.stdout + result.stderr)
        codex = run(root, ["x9-plain"], {"x9-plain": {"a": READY, "only-codex": SETUP}}, runtime="codex")
        expect("runtime-specific requirement applies", json.loads(codex.stdout)[0]["readiness"] == "NEEDS_SETUP", codex.stdout + codex.stderr)


def test_partial_install_and_symlinks() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        # Partial install: x9-app references companion x9-missing which is NOT installed.
        companion_opt = requirement(
            "opt-companion",
            level="optional",
            kind="skill",
            check={"type": "skill-present", "target_skill": "x9-missing"},
            guidance_id="install-skill",
        )
        companion_req = requirement(
            "req-companion",
            level="required",
            kind="skill",
            check={"type": "skill-present", "target_skill": "x9-missing"},
            guidance_id="install-skill",
        )
        root = make_root(
            tmp,
            {
                "x9-opt": {"version": 1, "requirements": [companion_opt]},
                "x9-req": {"version": 1, "requirements": [companion_req]},
            },
        )
        # Must NOT fail with declaration: invalid; probe reports NEEDS_SETUP with install-skill.
        result = run(root, ["x9-opt", "x9-req"], extra_args=["--probe", "--catalog", "x9-opt,x9-req"])
        expect("partial install probe runs", result.returncode == 0, result.stdout + result.stderr)
        opt_out, req_out = json.loads(result.stdout)
        expect(
            "optional missing companion is checked and READY with NEEDS_SETUP guidance",
            opt_out["declaration"] == "checked"
            and opt_out["readiness"] == "READY"
            and opt_out["requirements"][0]["readiness"] == "NEEDS_SETUP"
            and opt_out["requirements"][0]["guidance_id"] == "install-skill",
            json.dumps(opt_out),
        )
        expect(
            "required missing companion is checked and NEEDS_SETUP",
            req_out["declaration"] == "checked"
            and req_out["readiness"] == "NEEDS_SETUP"
            and req_out["requirements"][0]["readiness"] == "NEEDS_SETUP",
            json.dumps(req_out),
        )

        # Symlinked skill catalog (like ~/.agents/skills) works cleanly.
        catalog_dir = Path(tmp) / "agents-skills"
        catalog_dir.mkdir()
        (catalog_dir / "x9-opt").symlink_to(root / "x9-opt", target_is_directory=True)
        (catalog_dir / "x9-req").symlink_to(root / "x9-req", target_is_directory=True)
        res_link = run(catalog_dir, ["x9-opt"], extra_args=["--probe", "--catalog", "x9-opt"])
        expect(
            "symlinked skill directory resolves cleanly",
            res_link.returncode == 0 and json.loads(res_link.stdout)[0]["declaration"] == "checked",
            res_link.stdout + res_link.stderr,
        )

        # Symlinked references/ or onboarding.json inside resolved skill dir is STILL blocked.
        tricky = root / "x9-tricky"
        tricky.mkdir()
        (tricky / "SKILL.md").write_text("---\nname: x9-tricky\n---\n", encoding="utf-8")
        (tricky / "references").symlink_to(root / "x9-opt" / "references")
        (catalog_dir / "x9-tricky").symlink_to(tricky, target_is_directory=True)
        out = json.loads(run(catalog_dir, ["x9-tricky"]).stdout)[0]
        expect("symlinked references inside symlinked skill are blocked", (out["coverage"], out["readiness"]) == ("PARTIAL", "BLOCKED"), json.dumps(out))

        # Symlinked SKILL.md is also rejected.
        symlink_md = root / "x9-symmd"
        symlink_md.mkdir()
        (symlink_md / "SKILL.md").symlink_to(root / "x9-opt" / "SKILL.md")
        out_md = json.loads(run(root, ["x9-symmd"]).stdout)[0]
        expect("symlinked SKILL.md is blocked", (out_md["declaration"], out_md["readiness"]) == ("invalid", "BLOCKED"), json.dumps(out_md))


def test_single_pass_probe() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        reqs = [
            requirement("has-python", kind="command", check={"type": "command-present", "command": "python3"}),
            requirement("no-cmd", level="optional", kind="command", check={"type": "command-present", "command": "definitely-not-installed-xyz987"}),
            requirement("py-ver-ok", kind="command", check={"type": "command-version", "command": "python3", "min_version": "3.11"}),
            requirement("py-ver-high", level="optional", kind="command", check={"type": "command-version", "command": "python3", "min_version": "99.0"}),
            requirement("manual-step", level="optional", kind="user-action", check={"type": "manual"}, guidance_id="complete-user-action"),
            requirement("companion-ok", kind="skill", check={"type": "skill-present", "target_skill": "x9-companion"}, guidance_id="install-skill"),
            requirement("feat-ok", kind="runtime-feature", check={"type": "runtime-feature", "feature_id": "native-subagents"}, guidance_id="enable-runtime-feature"),
            requirement("feat-missing", level="optional", kind="runtime-feature", check={"type": "runtime-feature", "feature_id": "browser-control"}, guidance_id="enable-runtime-feature"),
            requirement("mcp-restart", level="optional", kind="mcp", check={"type": "runtime-component", "component_id": "chrome-devtools"}, guidance_id="configure-mcp"),
            requirement("agent-absent", level="optional", kind="agent", check={"type": "runtime-component", "component_id": "chrome-devtools"}, guidance_id="create-agent"),
        ]
        root = make_root(tmp, {"x9-demo": {"version": 1, "requirements": reqs}}, bare_skills=["x9-companion"])
        result = run(
            root,
            ["x9-demo"],
            extra_args=[
                "--probe",
                "--catalog",
                "x9-demo,x9-companion",
                "--feature",
                "native-subagents=present",
                "--component",
                "mcp:chrome-devtools=pending-restart",
                "--component",
                "agent:chrome-devtools=absent",
            ],
        )
        expect("probe succeeds", result.returncode == 0, result.stdout + result.stderr)
        out = json.loads(result.stdout)[0]
        by_id = {row["id"]: row for row in out["requirements"]}
        expect(
            "satisfied requirements summarized compactly in ready_requirements",
            set(out["ready_requirements"]) == {"has-python", "py-ver-ok", "companion-ok", "feat-ok"},
            json.dumps(out),
        )
        expect("missing command needs setup", by_id["no-cmd"]["readiness"] == "NEEDS_SETUP" and by_id["no-cmd"]["guidance_id"] == "install-command", json.dumps(by_id["no-cmd"]))
        expect("python3 >= 99.0 needs setup", by_id["py-ver-high"]["readiness"] == "NEEDS_SETUP" and "version" in by_id["py-ver-high"]["evidence"], json.dumps(by_id["py-ver-high"]))
        expect("manual is EXPLICIT/USER_ACTION", (by_id["manual-step"]["coverage"], by_id["manual-step"]["readiness"]) == ("EXPLICIT", "USER_ACTION"), json.dumps(by_id["manual-step"]))
        expect("omitted feature is PARTIAL/BLOCKED", (by_id["feat-missing"]["coverage"], by_id["feat-missing"]["readiness"]) == ("PARTIAL", "BLOCKED"), json.dumps(by_id["feat-missing"]))
        expect("namespaced mcp pending-restart", by_id["mcp-restart"]["readiness"] == "PENDING_RESTART", json.dumps(by_id["mcp-restart"]))
        expect("namespaced agent absent", by_id["agent-absent"]["readiness"] == "NEEDS_SETUP", json.dumps(by_id["agent-absent"]))

        # --full includes READY rows with full details too.
        res_full = run(
            root,
            ["x9-demo"],
            extra_args=[
                "--probe",
                "--full",
                "--catalog",
                "x9-demo,x9-companion",
                "--feature",
                "native-subagents=present",
            ],
        )
        full_by_id = {row["id"]: row for row in json.loads(res_full.stdout)[0]["requirements"]}
        expect("--full includes READY rows with evidence and check", full_by_id["has-python"]["readiness"] == "READY" and "check" in full_by_id["has-python"], json.dumps(full_by_id["has-python"]))
        expect("--full includes python3 detected version", full_by_id["py-ver-ok"]["readiness"] == "READY" and "version" in full_by_id["py-ver-ok"]["evidence"], json.dumps(full_by_id["py-ver-ok"]))
        expect("--full includes companion-ok READY", full_by_id["companion-ok"]["readiness"] == "READY", json.dumps(full_by_id["companion-ok"]))
        expect("--full includes feat-ok READY", full_by_id["feat-ok"]["readiness"] == "READY", json.dumps(full_by_id["feat-ok"]))

        # Without --catalog, skill-present is PARTIAL/BLOCKED (no live catalog evidence).
        res_nocat = run(root, ["x9-demo"], extra_args=["--probe"])
        nocat_by_id = {row["id"]: row for row in json.loads(res_nocat.stdout)[0]["requirements"]}
        expect("missing catalog makes skill-present PARTIAL/BLOCKED", (nocat_by_id["companion-ok"]["coverage"], nocat_by_id["companion-ok"]["readiness"]) == ("PARTIAL", "BLOCKED"), json.dumps(nocat_by_id["companion-ok"]))


def test_bad_input_and_manual_contradiction_rejected() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = make_root(
            tmp,
            {
                "x9-demo": {"version": 1, "requirements": [requirement("a")]},
                "x9-manual": {
                    "version": 1,
                    "requirements": [
                        requirement("m", kind="user-action", check={"type": "manual"}, guidance_id="complete-user-action")
                    ],
                },
            },
        )
        bad = [
            ("missing fact", ["x9-demo"], {"x9-demo": {}}),
            ("missing skill", ["x9-demo"], {}),
            ("extra field", ["x9-demo"], {"x9-demo": {"a": {**READY, "note": "x"}}}),
            ("inconsistent pair", ["x9-demo"], {"x9-demo": {"a": {"coverage": "COMPLETE", "readiness": "BLOCKED"}}}),
            ("unknown value", ["x9-demo"], {"x9-demo": {"a": {"coverage": "SOME", "readiness": "READY"}}}),
            ("unhashable coverage", ["x9-demo"], {"x9-demo": {"a": {"coverage": ["COMPLETE"], "readiness": "READY"}}}),
            ("unhashable readiness", ["x9-demo"], {"x9-demo": {"a": {"coverage": "COMPLETE", "readiness": ["READY"]}}}),
            ("manual row contradicting READY", ["x9-manual"], {"x9-manual": {"m": READY}}),
            ("manual row contradicting BLOCKED", ["x9-manual"], {"x9-manual": {"m": BLOCKED}}),
        ]
        for label, skills, facts in bad:
            result = run(root, skills, facts)
            expect(label, result.returncode == 2 and not result.stdout, result.stdout + result.stderr)
        expect("unsafe skill name", run(root, ["../x9-demo"]).returncode == 2)
        expect("--probe and --facts mutually exclusive", run(root, ["x9-demo"], {"x9-demo": {"a": READY}}, extra_args=["--probe"]).returncode == 2)
        expect("--feature requires --probe", run(root, ["x9-demo"], extra_args=["--feature", "native-subagents=present"]).returncode == 2)


def test_repository_default_root_and_probe() -> None:
    # Default --skills-root (omitted) resolves to the package skills/ root.
    result = run(None, ["x9-onboarding"])
    out = json.loads(result.stdout)[0]
    expect(
        "default skills-root resolves repository skill plan",
        result.returncode == 0 and [r["id"] for r in out["requirements"]] == ["python-runtime"],
        result.stdout + result.stderr,
    )
    probed = run(None, ["x9-onboarding"], extra_args=["--probe"])
    probed_out = json.loads(probed.stdout)[0]
    expect(
        "default skills-root probe checks python-runtime",
        probed.returncode == 0 and probed_out["overall_ready"] is True,
        probed.stdout + probed.stderr,
    )


def main() -> None:
    test_group_collapsing()
    test_skill_precedence()
    test_optional_and_groups_together()
    test_runtime_filtering_and_skill_outcomes()
    test_partial_install_and_symlinks()
    test_single_pass_probe()
    test_bad_input_and_manual_contradiction_rejected()
    test_repository_default_root_and_probe()
    print("PASS: onboarding status aggregation regression scenarios")


if __name__ == "__main__":
    main()
