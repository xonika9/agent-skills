#!/usr/bin/env python3
"""Regression tests for byte-exact shared-core extraction."""

import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import check_globals
from check_globals import (
    check_pointers,
    collect_unconditional_claude_rules,
    evaluate_budget,
    expand_antigravity_includes,
    expand_claude_imports,
    extract,
    load_limits,
)


START = b"<!-- BEGIN SHARED PERSONAL CORE -->"
END = b"<!-- END SHARED PERSONAL CORE -->"
SKILL_DIR = Path(__file__).resolve().parent.parent


class ExtractTests(unittest.TestCase):
    def write(self, directory: str, name: str, data: bytes) -> Path:
        path = Path(directory) / name
        path.write_bytes(data)
        return path

    def test_preserves_line_endings(self):
        with TemporaryDirectory() as directory:
            lf = self.write(directory, "lf.md", START + b"\nrule\n" + END)
            crlf = self.write(directory, "crlf.md", START + b"\r\nrule\r\n" + END)
            self.assertNotEqual(extract(lf), extract(crlf))

    def test_rejects_duplicate_marker_pairs(self):
        with TemporaryDirectory() as directory:
            path = self.write(directory, "duplicate.md", START + END + START + END)
            with self.assertRaises(ValueError):
                extract(path)


class SkillContractTests(unittest.TestCase):
    def test_required_references_are_linked(self):
        entry = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        for name in ("repository.md", "instruction-rubric.md", "global-instructions.md"):
            self.assertIn(f"(references/{name})", entry)
            self.assertTrue((SKILL_DIR / "references" / name).is_file())


class BudgetAndPointerTests(unittest.TestCase):
    def make_repo(self, root: Path, core_text: str = "Core rule.\n", extra: dict[str, str] | None = None) -> dict[str, Path]:
        extra = extra or {}
        files: dict[str, Path] = {}
        for rt, rel in check_globals.REPO_FILES.items():
            p = root / "global-files" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            body = f"<!-- BEGIN SHARED PERSONAL CORE -->\n{core_text}<!-- END SHARED PERSONAL CORE -->\n{extra.get(rt, '')}"
            p.write_text(body, encoding="utf-8")
            files[rt] = p
        return files

    def test_claude_import_expansion_preserves_fences_and_skips_fenced_imports(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "AGENTS.md").write_text("# Rules\n```md\n" + "@ignored.md\n```\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            expanded, imports = expand_claude_imports(root / "CLAUDE.md")
            self.assertEqual(len(imports), 1)
            self.assertIn("@ignored.md", expanded)

    def test_unconditional_claude_rules_counted_only_without_paths(self):
        with TemporaryDirectory() as directory:
            rules = Path(directory) / ".claude" / "rules"
            rules.mkdir(parents=True)
            (rules / "eager.md").write_text("# Always loaded\n", encoding="utf-8")
            (rules / "lazy.md").write_text("---\npaths:\n  - \"src/**/*.ts\"\n---\n# Scoped\n", encoding="utf-8")
            found = collect_unconditional_claude_rules(rules)
            self.assertEqual([p.name for p in found], ["eager.md"])

    def test_project_budget_without_root_instructions(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            rules = root / ".claude/rules"
            rules.mkdir(parents=True)
            (rules / "default.md").write_bytes(b"always load\n" * 250)
            (rules / "lazy.md").write_text("---\npaths: src/*\n---\nScoped\n")
            for entry, expected in ((None, (3000, 250)), ("One line", (3008, 251))):
                if entry:
                    (root / "CLAUDE.md").write_text(entry)
                result = evaluate_budget({}, root, None, load_limits())
                project = result["project"]
                self.assertTrue(result["ok"])
                self.assertEqual((project["claude_project_bytes"], project["claude_project_lines"]), expected)
                self.assertFalse(any("exceeds recommended" in w for w in result["warnings"]))
                self.assertFalse((root / "AGENTS.md").exists())

    def test_local_claude_file_suppresses_native_agents_but_allows_import(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "AGENTS.md").write_text("Shared")
            (root / "CLAUDE.local.md").write_text("Local")
            project = evaluate_budget({}, root, None, load_limits())["project"]
            self.assertEqual(project["claude_project_entries"], ["CLAUDE.local.md"])
            self.assertEqual(project["claude_project_bytes"], 5)
            (root / "CLAUDE.md").write_text("@AGENTS.md\n")
            project = evaluate_budget({}, root, None, load_limits())["project"]
            self.assertEqual(project["claude_project_entries"], ["CLAUDE.md", "CLAUDE.local.md"])
            self.assertEqual(project["claude_project_bytes"], 11)

    def test_personal_files_are_discovered_but_repo_requires_all(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "personal"
            home.mkdir()
            env = {**os.environ, "HOME": str(home)}
            for name in (None, ".pi/agent/AGENTS.md", ".codex/AGENTS.md"):
                if name:
                    target = home / name
                    target.parent.mkdir(parents=True)
                    target.write_bytes(START + b"\nshared\n" + END)
                result = subprocess.run([sys.executable, check_globals.__file__],
                                        env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            target.write_bytes(START + b"\ndifferent\n" + END)
            result = subprocess.run([sys.executable, check_globals.__file__],
                                    env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            files = self.make_repo(root)
            files["pi"].unlink()
            self.assertFalse(check_globals.check_parity(check_globals.resolve_global_files(root), True)[0])

    def test_project_ignores_personal_files_and_settings(self):
        with TemporaryDirectory() as directory:
            home = Path(directory) / "personal"
            (home / ".gemini").mkdir(parents=True)
            (home / ".gemini/AGENTS.md").write_text("x" * 25000)
            (home / ".codex").mkdir()
            (home / ".codex/config.toml").write_text("project_doc_max_bytes = 4\n")
            project = Path(directory) / "repo"
            project.mkdir()
            (project / "AGENTS.md").write_text("# Repo\n")
            result = subprocess.run(
                [sys.executable, check_globals.__file__, "--project", str(project), "--budget", "--pointers", "--json"],
                env={**os.environ, "HOME": str(home)}, text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            budget = json.loads(result.stdout)["budget"]
            self.assertEqual(budget["harnesses"], {})
            self.assertEqual(budget["project"]["codex_active_max_bytes"], 32768)
            self.assertNotIn(str(home), result.stdout)

    def test_headroom_is_advisory_and_directives_are_informational(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            files = self.make_repo(root, core_text="- detail\n" * 60)
            result = evaluate_budget(files, None, None, load_limits())
            self.assertEqual(result["warnings"], [])
            self.assertEqual(result["harnesses"]["pi"]["global_directives"], 60)
            files["antigravity"].write_text("a" * 21700)
            proj = root / "project"
            (proj / "nested").mkdir(parents=True)
            (proj / "AGENTS.md").write_text("b" * 21700)
            for size in (30000, 32768, 32769):
                (proj / "nested/AGENTS.md").write_text("c" * (size - 21700))
                result = evaluate_budget(files, proj, None, load_limits())
                self.assertEqual(result["ok"], size <= 32768, result)
                self.assertEqual(sum("antigravity" in w for w in result["warnings"]), 2)
                if size <= 32768:
                    self.assertTrue(any("codex" in w for w in result["warnings"]))

    def test_global_pointer_requires_full_path_in_right_runtime(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            files = self.make_repo(root)
            pol = root / "global-files/policies"
            pol.mkdir()
            (pol / "run.md").write_text("---\nwhen: running\nruntimes: [codex]\n---\nRun.\n")
            files["claude"].write_text("Read ~/.agents/policies/run.md")
            for pointer, valid in (("other/run.md", False), ("wrong/global-files/policies/run.md", False),
                                   ("~/.agents/policies/./run.md", True), ("global-files/policies/run.md", True)):
                files["codex"].write_text(f"Read {pointer}.")
                ok, errors, _ = check_pointers(files, root, None)
                self.assertEqual(ok, valid, errors)

    def test_project_policy_uses_declared_runtime_chain(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            pol = root / ".agents/policies"
            pol.mkdir(parents=True)
            policy = pol / "run.md"
            policy.write_text("---\nwhen: running\nruntimes: [codex]\n---\nRun.\n")
            pointer = "Read .agents/policies/run.md."
            (root / "CLAUDE.md").write_text(pointer)
            def check(valid, cwd=None):
                ok, errors, _ = check_pointers({}, None, root, check_global=False, cwd=cwd)
                self.assertEqual(ok, valid, errors)
            check(False)
            (root / "AGENTS.md").write_text("Read wrong/.agents/policies/run.md.")
            check(False)
            (root / "AGENTS.md").write_text(pointer)
            check(True)
            (root / "AGENTS.override.md").write_text("Override.")
            check(False)
            nested = root / "pkg"
            nested.mkdir()
            (nested / "AGENTS.md").write_text(pointer)
            check(False, root)
            check(True, nested)
            policy.write_text("---\nwhen: running\nruntimes: [claude, codex]\n---\nRun.\n")
            (root / "CLAUDE.md").write_text("No import.")
            check(False, nested)
            (root / "CLAUDE.md").write_text("@AGENTS.md\n")
            check(True, nested)

    def test_antigravity_per_file_cap_after_include_fails(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "big.md").write_text("x" * 24500, encoding="utf-8")
            files = self.make_repo(root, extra={"antigravity": f"\n@[big]({root / 'big.md'})\n"})
            res = evaluate_budget(files, None, None, load_limits())
            self.assertFalse(res["ok"])
            self.assertTrue(any("antigravity global file exceeds hard cap" in f for f in res["failures"]))
            self.assertGreater(len(expand_antigravity_includes(files["antigravity"]).encode("utf-8")), 24000)

    def test_codex_project_chain_overflow_fails_independently_of_global(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            files = self.make_repo(root, core_text="a" * 14000 + "\n")
            proj = root / "proj"
            (proj / ".codex").mkdir(parents=True)
            (proj / ".codex" / "config.toml").write_text("project_doc_max_bytes = 32768\n", encoding="utf-8")
            # 12,000 B root + 11,000 B nested (= 23,000 B project chain) + 14,000 B global must PASS
            (proj / "AGENTS.md").write_text("b" * 12000 + "\n", encoding="utf-8")
            (proj / "sub").mkdir()
            (proj / "sub" / "AGENTS.md").write_text("c" * 11000 + "\n", encoding="utf-8")
            ok_res = evaluate_budget(files, proj, None, load_limits())
            self.assertTrue(ok_res["ok"], ok_res["failures"])
            # 12,000 B root + 21,000 B nested (= 33,000 B project chain) must FAIL Codex limit
            (proj / "sub" / "AGENTS.md").write_text("c" * 21000 + "\n", encoding="utf-8")
            fail_res = evaluate_budget(files, proj, None, load_limits())
            self.assertFalse(fail_res["ok"])
            self.assertTrue(any("codex project chain" in f for f in fail_res["failures"]))

    def test_project_only_mode_passes_without_personal_global_files(self):
        with TemporaryDirectory() as directory:
            proj = Path(directory) / "proj"
            proj.mkdir()
            (proj / "AGENTS.md").write_text("# Small repo\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = check_globals.main(["--project", str(proj), "--cwd", str(proj), "--budget", "--pointers", "--json"])
            self.assertEqual(rc, 0, buf.getvalue())
            self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_cwd_outside_project_returns_json_error(self):
        with TemporaryDirectory() as directory:
            proj = Path(directory) / "proj"
            other = Path(directory) / "other"
            proj.mkdir()
            other.mkdir()
            (proj / "AGENTS.md").write_text("# Repo\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = check_globals.main(["--project", str(proj), "--cwd", str(other), "--json"])
            self.assertEqual(rc, 1)
            data = json.loads(buf.getvalue())
            self.assertFalse(data["ok"])
            self.assertIn("must be inside --project", data["error"])

    def test_pointers_ignore_fenced_examples_and_catch_dot_claude_eager_import(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            files = self.make_repo(root)
            proj = root / "proj"
            pol = proj / ".agents" / "policies"
            pol.mkdir(parents=True)
            (proj / ".claude").mkdir(parents=True)
            (pol / "only-in-fence.md").write_text("---\nwhen: testing\n---\nbody\n", encoding="utf-8")
            # Mentioning ~/.agents/policies/x.md must not trigger broken project pointer
            (proj / "AGENTS.md").write_text(
                "See `~/.agents/policies/personal.md`.\n```md\nRead .agents/policies/only-in-fence.md\n```\n",
                encoding="utf-8",
            )
            (proj / ".claude" / "CLAUDE.md").write_text("@.agents/policies/only-in-fence.md\n", encoding="utf-8")
            ok, errors, _ = check_pointers(files, root, proj, check_global=False)
            self.assertFalse(ok)
            self.assertTrue(any("eager @import" in e and ".claude/CLAUDE.md" in e for e in errors))
            self.assertFalse(any("personal.md" in e for e in errors))

    def test_inline_policy_import_is_eager_unless_it_is_code(self):
        with TemporaryDirectory() as directory:
            proj = Path(directory) / "proj"
            pol = proj / ".agents" / "policies"
            pol.mkdir(parents=True)
            (pol / "deploy.md").write_text("---\nwhen: deploying\n---\n" + "x" * 5000 + "\n", encoding="utf-8")
            (proj / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            for pointer, eager in (("@.agents/policies/deploy.md", True), ("`@.agents/policies/deploy.md`", False)):
                with self.subTest(pointer=pointer):
                    (proj / "AGENTS.md").write_text(f"- Before deploy, read {pointer} first.\n", encoding="utf-8")
                    _, errors, _ = check_pointers({}, None, proj, check_global=False)
                    self.assertEqual(any("eager @import" in e for e in errors), eager, errors)
                    text, _ = check_globals.expand_claude_imports(proj / "CLAUDE.md")
                    self.assertEqual(len(text) > 5000, eager)

    def test_nested_worktree_is_not_part_of_the_project_chain(self):
        with TemporaryDirectory() as directory:
            proj = Path(directory)
            (proj / ".git").mkdir()
            (proj / "AGENTS.md").write_text("# Root\n", encoding="utf-8")
            worktree = proj / ".claude" / "worktrees" / "w1"
            worktree.mkdir(parents=True)
            (worktree / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
            (worktree / "AGENTS.md").write_text("# Copy\n", encoding="utf-8")
            found = check_globals.discover_project_instruction_files(proj, ("AGENTS.md",))
            self.assertEqual(found, [proj / "AGENTS.md"])

    def test_zero_indent_yaml_paths_and_jsonc_url_and_gemini_md(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            rules = root / ".claude" / "rules"
            rules.mkdir(parents=True)
            (rules / "scoped.md").write_text("---\npaths:\n- \"src/**/*.ts\" # comment\n---\n# Scoped\n", encoding="utf-8")
            self.assertEqual(collect_unconditional_claude_rules(rules), [])
            (root / "opencode.jsonc").write_text(
                '{\n  // comment\n  "instructions": ["https://example.com/a.md", "docs/guide.md"]\n}\n',
                encoding="utf-8",
            )
            self.assertEqual(
                check_globals.collect_opencode_instructions(root),
                ["https://example.com/a.md", "docs/guide.md"],
            )
            proj = root / "proj"
            proj.mkdir()
            (proj / "GEMINI.md").write_text("g" * 24500, encoding="utf-8")
            res = evaluate_budget({}, proj, None, load_limits())
            self.assertFalse(res["ok"])
            self.assertTrue(any("GEMINI.md" in f for f in res["failures"]))

    def test_pointers_detect_orphan_broken_and_eager_import(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            files = self.make_repo(root)
            proj = root / "proj"
            pol = proj / ".agents" / "policies"
            pol.mkdir(parents=True)
            (pol / "orphan.md").write_text("---\nwhen: testing\n---\nbody\n", encoding="utf-8")
            (proj / "AGENTS.md").write_text(
                "- Before X, read `.agents/policies/missing.md`.\n@.agents/policies/orphan.md\n",
                encoding="utf-8",
            )
            ok, errors, _ = check_pointers(files, root, proj)
            self.assertFalse(ok)
            self.assertTrue(any("broken or empty" in e for e in errors))
            self.assertTrue(any("eager @import" in e for e in errors))

    def test_repo_mode_and_json_output(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_repo(root)
            pol = root / "global-files" / "policies"
            pol.mkdir(parents=True)
            (pol / "delegation.md").write_text("---\nwhen: delegating\nruntimes: [codex]\n---\nrules\n", encoding="utf-8")
            (root / "global-files" / "codex" / "AGENTS.md").write_text(
                (root / "global-files" / "codex" / "AGENTS.md").read_text(encoding="utf-8")
                + "\n- Before delegating, read `~/.agents/policies/delegation.md`.\n",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = check_globals.main(["--repo", str(root), "--budget", "--pointers", "--json"])
            self.assertEqual(rc, 0, buf.getvalue())
            data = json.loads(buf.getvalue())
            self.assertTrue(data["ok"])
            self.assertTrue(data["pointers"]["ok"])

    def test_nested_agents_warns_when_unlinked_unshimmed_or_shadowed_by_override(self):
        with TemporaryDirectory() as directory:
            proj = Path(directory) / "proj"
            pkg = proj / "packages" / "billing"
            pkg.mkdir(parents=True)
            (proj / "AGENTS.md").write_text("# Root\n", encoding="utf-8")
            (proj / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            (pkg / "AGENTS.md").write_text("# Billing\n", encoding="utf-8")
            (pkg / "AGENTS.override.md").write_text("# Override\n", encoding="utf-8")

            ok, errors, warnings = check_pointers({}, None, proj, check_global=False)
            self.assertTrue(ok, errors)
            self.assertTrue(
                any("packages/billing/AGENTS.md" in w and "not linked from root AGENTS.md" in w for w in warnings),
                warnings,
            )
            self.assertTrue(
                any("packages/billing/AGENTS.md" in w and "missing sibling CLAUDE.md shim" in w for w in warnings),
                warnings,
            )

            budget = evaluate_budget({}, proj, None, load_limits())
            self.assertTrue(
                any("committed/present packages/billing/AGENTS.override.md shadows AGENTS.md in Codex" in w for w in budget["warnings"]),
                budget["warnings"],
            )

            # Adding root link and sibling CLAUDE.md clears both nested pointer warnings
            (proj / "AGENTS.md").write_text(
                "# Root\n- When editing billing, read `packages/billing/AGENTS.md`.\n",
                encoding="utf-8",
            )
            (pkg / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            ok2, errors2, warnings2 = check_pointers({}, None, proj, check_global=False)
            self.assertTrue(ok2, errors2)
            self.assertEqual(warnings2, [])

    def test_skips_harness_global_files_and_audit_fixtures_but_keeps_real_modules(self):
        with TemporaryDirectory() as directory:
            proj = Path(directory) / "repo"
            proj.mkdir()
            (proj / "AGENTS.md").write_text("# Root\n", encoding="utf-8")
            (proj / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            # Harness global templates should be ignored in project mode
            self.make_repo(proj)
            # Audit artifacts and test fixtures should be ignored
            for rel_dir in (
                "docs/skill-audits/2026-10-12/artifacts/behavior/CASE-1/fixture/sample",
                "docs/skill-audits/2026-10-12/artifacts/behavior-outputs/_baseline/abc123",
                "tests/fixtures/sample-repo",
            ):
                d = proj / rel_dir
                d.mkdir(parents=True)
                (d / "AGENTS.md").write_text("# Fixture\n", encoding="utf-8")

            found = check_globals.discover_project_instruction_files(proj, ("AGENTS.md",))
            self.assertEqual(found, [proj / "AGENTS.md"])
            ok, errors, warnings = check_pointers({}, None, proj, check_global=False)
            self.assertTrue(ok, errors)
            self.assertEqual(warnings, [])

            # Genuine nested module (even one named artifacts under packages/ or docs/AGENTS.md) is still checked
            for real_dir in ("packages/artifacts", "docs"):
                d = proj / real_dir
                d.mkdir(parents=True, exist_ok=True)
                (d / "AGENTS.md").write_text("# Real nested module\n", encoding="utf-8")
            found_with_real = check_globals.discover_project_instruction_files(proj, ("AGENTS.md",))
            self.assertEqual(
                {p.relative_to(proj).as_posix() for p in found_with_real},
                {"AGENTS.md", "docs/AGENTS.md", "packages/artifacts/AGENTS.md"},
            )


if __name__ == "__main__":
    unittest.main()
