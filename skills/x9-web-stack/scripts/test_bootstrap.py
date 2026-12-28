#!/usr/bin/env python3
"""Bootstrap precondition, catalog-conflict, and idempotent-resume regressions."""

import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import bootstrap


class PrerequisiteTests(unittest.TestCase):
    def test_bun_check_requires_supported_local_and_pinned_bun(self):
        for local, pinned in (("1.4.5", "1.5.0"), ("1.5.0", "1.4.5")):
            with self.subTest(local=local, pinned=pinned), tempfile.TemporaryDirectory() as directory:
                target = Path(directory) / "project"
                stderr = io.StringIO()
                commands = [subprocess.CompletedProcess([], 128), subprocess.CompletedProcess([], 0, stdout=local)]
                with patch.object(sys, "argv", ["bootstrap.py", str(target), "--bun-version", pinned]), \
                     patch.object(bootstrap.shutil, "which", side_effect=lambda name: name), \
                     patch.object(bootstrap.subprocess, "run", side_effect=commands), contextlib.redirect_stderr(stderr):
                    self.assertEqual(bootstrap.main(), 2)
                self.assertIn("Bun 1.5+", stderr.getvalue())
                self.assertFalse(target.exists())

    def test_bun_version_defaults_to_local_bun_and_rejects_old_local(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "project"
            stderr = io.StringIO()
            commands = [subprocess.CompletedProcess([], 128), subprocess.CompletedProcess([], 0, stdout="1.4.9\n")]
            with patch.object(sys, "argv", ["bootstrap.py", str(target)]), \
                 patch.object(bootstrap.shutil, "which", side_effect=lambda name: name), \
                 patch.object(bootstrap.subprocess, "run", side_effect=commands), contextlib.redirect_stderr(stderr):
                self.assertEqual(bootstrap.main(), 2)
            self.assertIn("Bun 1.5+", stderr.getvalue())
            self.assertFalse(target.exists())

    def test_bun_version_defaults_to_detected_local_when_omitted(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo-app"
            commands = [subprocess.CompletedProcess([], 128), subprocess.CompletedProcess([], 0, stdout="1.5.3\n")]
            ran: list[list[str]] = []

            def fake_run(cmd, cwd):
                ran.append(cmd)
                if cmd[:2] == ["bun", "add"]:
                    pkg_path = Path(cwd) / "package.json"
                    data = json.loads(pkg_path.read_text(encoding="utf-8"))
                    section = "devDependencies" if "-d" in cmd else "dependencies"
                    specs = [c for c in cmd[2:] if c != "-d"]
                    data.setdefault(section, {})
                    for spec in specs:
                        pkg_name = bootstrap.package_name_from_spec(spec)
                        data[section][pkg_name] = "workspace:*" if "@workspace:*" in spec else "^1.0.0"
                    pkg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            with patch.object(sys, "argv", ["bootstrap.py", str(target)]), \
                 patch.object(bootstrap.shutil, "which", side_effect=lambda name: name), \
                 patch.object(bootstrap.subprocess, "run", side_effect=commands), \
                 patch.object(bootstrap, "run", side_effect=fake_run), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bootstrap.main(), 0)
            root_pkg = json.loads((target / "package.json").read_text(encoding="utf-8"))
            self.assertEqual(root_pkg["packageManager"], "bun@1.5.3")
            self.assertFalse((target / bootstrap.MARKER).exists())

    def test_missing_node_rejects_before_commands_or_project_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "project"
            stderr = io.StringIO()
            available = {"bun": "/tools/bun", "git": "/tools/git"}
            with patch.object(sys, "argv", ["bootstrap.py", str(target), "--bun-version", "1.5.0"]), \
                 patch.object(bootstrap.shutil, "which", side_effect=available.get), \
                 patch.object(bootstrap.subprocess, "run", side_effect=AssertionError(
                     "Missing Node must be rejected before invoking external commands"
                 )) as commands, contextlib.redirect_stderr(stderr):
                self.assertEqual(bootstrap.main(), 2)
            self.assertIn("node", stderr.getvalue().lower())
            self.assertFalse(target.exists(), "Missing Node must not leave a partial project")
            commands.assert_not_called()


@unittest.skipUnless(shutil.which("git"), "git is required")
class NestedRepositoryTests(unittest.TestCase):
    def test_target_inside_another_repository_is_rejected_before_creating_files(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            subprocess.run(["git", "init", "-q", str(parent)], check=True)
            target = parent / "missing" / "project"
            stderr = io.StringIO()
            available = {"bun": "/tools/bun", "node": "/tools/node", "git": shutil.which("git")}
            with patch.object(sys, "argv", ["bootstrap.py", str(target), "--bun-version", "1.5.0"]), \
                 patch.object(bootstrap.shutil, "which", side_effect=available.get), \
                 contextlib.redirect_stderr(stderr):
                self.assertEqual(bootstrap.main(), 2)
            self.assertIn(str(parent), stderr.getvalue())
            self.assertFalse((parent / "missing").exists(), "Nothing may be created inside the parent repository")


class CopyAssetsTests(unittest.TestCase):
    def test_substitutes_app_name_in_identity_files(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "acme-app"
            target.mkdir()
            bootstrap.check_assets()
            bootstrap.copy_assets(target, "acme-app", "1.5.0")
            self.assertIn('"name": "acme-app"', (target / "package.json").read_text(encoding="utf-8"))
            self.assertIn("<title>acme-app</title>", (target / "apps/web/index.html").read_text(encoding="utf-8"))
            self.assertIn('title: "acme-app API"', (target / "apps/api/src/app.ts").read_text(encoding="utf-8"))


class CatalogConflictTests(unittest.TestCase):
    def _write_manifests(self, target: Path, root_catalog: dict, api_deps: dict, web_deps: dict) -> None:
        (target / "apps/api").mkdir(parents=True)
        (target / "apps/web").mkdir(parents=True)
        (target / "package.json").write_text(
            json.dumps({"name": "demo", "workspaces": {"packages": ["apps/*"], "catalog": root_catalog}}, indent=2) + "\n",
            encoding="utf-8",
        )
        (target / "apps/api/package.json").write_text(
            json.dumps({"name": "api", "dependencies": api_deps}, indent=2) + "\n",
            encoding="utf-8",
        )
        (target / "apps/web/package.json").write_text(
            json.dumps({"name": "web", "dependencies": web_deps}, indent=2) + "\n",
            encoding="utf-8",
        )

    def test_conflicting_api_and_web_versions_fail_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self._write_manifests(target, {}, {"demo-shared": "^1.0.0"}, {"demo-shared": "^2.0.0"})
            root_before = (target / "package.json").read_text(encoding="utf-8")
            api_before = (target / "apps/api/package.json").read_text(encoding="utf-8")
            web_before = (target / "apps/web/package.json").read_text(encoding="utf-8")

            with self.assertRaises(SystemExit) as ctx:
                bootstrap.move_shared_to_catalog(target)
            self.assertIn("demo-shared", str(ctx.exception))
            self.assertIn("conflict", str(ctx.exception).lower())
            self.assertEqual((target / "package.json").read_text(encoding="utf-8"), root_before)
            self.assertEqual((target / "apps/api/package.json").read_text(encoding="utf-8"), api_before)
            self.assertEqual((target / "apps/web/package.json").read_text(encoding="utf-8"), web_before)

    def test_conflicting_existing_catalog_entry_fails_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self._write_manifests(target, {"zod": "^3.0.0"}, {"zod": "catalog:"}, {"zod": "^4.0.0"})
            web_before = (target / "apps/web/package.json").read_text(encoding="utf-8")

            with self.assertRaises(SystemExit) as ctx:
                bootstrap.move_shared_to_catalog(target)
            self.assertIn("zod", str(ctx.exception))
            self.assertEqual((target / "apps/web/package.json").read_text(encoding="utf-8"), web_before)

    def test_matching_catalog_and_workspace_versions_succeed(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self._write_manifests(
                target,
                {"zod": "^4.0.0"},
                {"zod": "catalog:", "hono": "^4.8.0"},
                {"zod": "^4.0.0", "hono": "^4.8.0"},
            )
            shared = bootstrap.move_shared_to_catalog(target)
            self.assertEqual(shared, ["hono", "zod"])
            root = json.loads((target / "package.json").read_text(encoding="utf-8"))
            self.assertEqual(root["workspaces"]["catalog"], {"zod": "^4.0.0", "hono": "^4.8.0"})
            self.assertEqual(
                json.loads((target / "apps/web/package.json").read_text(encoding="utf-8"))["dependencies"]["zod"],
                "catalog:",
            )


class ResumeIdempotencyTests(unittest.TestCase):
    def test_resume_rejects_mismatched_identity_or_bun_version(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "acme-app"
            target.mkdir()
            (target / bootstrap.MARKER).write_text(
                json.dumps({"name": "acme-app", "bun_version": "1.5.0"}) + "\n",
                encoding="utf-8",
            )
            for argv, expected_msg in (
                (["bootstrap.py", str(target), "--name", "other-app", "--bun-version", "1.5.0"], "identity mismatch"),
                (["bootstrap.py", str(target), "--bun-version", "1.5.2"], "Bun version mismatch"),
            ):
                with self.subTest(argv=argv):
                    stderr = io.StringIO()
                    commands = [subprocess.CompletedProcess([], 128), subprocess.CompletedProcess([], 0, stdout="1.5.2")]
                    with patch.object(sys, "argv", argv), \
                         patch.object(bootstrap.shutil, "which", side_effect=lambda name: name), \
                         patch.object(bootstrap.subprocess, "run", side_effect=commands), \
                         contextlib.redirect_stderr(stderr):
                        self.assertEqual(bootstrap.main(), 2)
                    self.assertIn(expected_msg, stderr.getvalue())
                    self.assertTrue((target / bootstrap.MARKER).exists())

    def test_resume_preserves_manual_edit_skips_installed_deps_and_existing_migration(self):
        with tempfile.TemporaryDirectory() as directory:
            target = (Path(directory) / "acme-app").resolve()
            target.mkdir()
            bootstrap.check_assets()
            bootstrap.copy_assets(target, "acme-app", "1.5.0")
            (target / ".git").mkdir()
            (target / bootstrap.MARKER).write_text(
                json.dumps({"name": "acme-app", "bun_version": "1.5.0"}) + "\n",
                encoding="utf-8",
            )

            # Simulate a partial run: root + api already have deps (with catalog entries),
            # web still lacks react-dom, an initial migration already exists, and the user
            # manually edited apps/api/src/app.ts to fix a local issue before resuming.
            custom_marker = "// manual user edit preserved on resume\n"
            app_ts = target / "apps/api/src/app.ts"
            app_ts.write_text(custom_marker + app_ts.read_text(encoding="utf-8"), encoding="utf-8")

            root_pkg = json.loads((target / "package.json").read_text(encoding="utf-8"))
            root_pkg["devDependencies"] = {"@biomejs/biome": "^2.5.0", "knip": "^5.0.0"}
            root_pkg["workspaces"]["catalog"] = {"hono": "^4.8.0", "zod": "^4.0.0", "typescript": "^7.0.0", "vitest": "^5.0.0"}
            (target / "package.json").write_text(json.dumps(root_pkg, indent=2) + "\n", encoding="utf-8")

            api_pkg = json.loads((target / "apps/api/package.json").read_text(encoding="utf-8"))
            api_pkg["dependencies"] = {
                "hono": "catalog:",
                "@hono/zod-openapi": "^0.19.0",
                "zod": "catalog:",
                "drizzle-orm": "^0.45.0",
                "postgres": "^3.4.0",
            }
            api_pkg["devDependencies"] = {
                "drizzle-kit": "^0.31.0",
                "vitest": "catalog:",
                "typescript": "catalog:",
                "@types/bun": "^1.2.0",
                "@types/node": "^22.0.0",
            }
            (target / "apps/api/package.json").write_text(json.dumps(api_pkg, indent=2) + "\n", encoding="utf-8")

            web_pkg = json.loads((target / "apps/web/package.json").read_text(encoding="utf-8"))
            web_pkg["dependencies"] = {
                "react": "^19.0.0",
                "@tanstack/react-router": "^1.120.0",
                "@tanstack/react-query": "^5.80.0",
                "@tanstack/react-form": "^1.0.0",
                "zod": "catalog:",
                "hono": "catalog:",
                "api": "workspace:*",
            }
            web_pkg["devDependencies"] = {
                bootstrap.package_name_from_spec(spec): (
                    "catalog:" if bootstrap.package_name_from_spec(spec) in {"typescript", "vitest"} else "^1.0.0"
                )
                for spec in bootstrap.DEPENDENCIES["apps/web"]["dev"]
            }
            (target / "apps/web/package.json").write_text(json.dumps(web_pkg, indent=2) + "\n", encoding="utf-8")

            migrations = target / "apps/api/migrations"
            migrations.mkdir(parents=True)
            (migrations / "0000_init.sql").write_text("-- existing init migration\n", encoding="utf-8")

            ran: list[tuple[list[str], str]] = []

            def fake_run(cmd, cwd):
                ran.append((cmd, Path(cwd).relative_to(target).as_posix() if Path(cwd) != target else "."))
                if cmd[:2] == ["bun", "add"]:
                    pkg_path = Path(cwd) / "package.json"
                    data = json.loads(pkg_path.read_text(encoding="utf-8"))
                    for spec in cmd[2:]:
                        data.setdefault("dependencies", {})[bootstrap.package_name_from_spec(spec)] = "^19.0.0"
                    pkg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            commands = [subprocess.CompletedProcess([], 128), subprocess.CompletedProcess([], 0, stdout="1.5.0\n")]
            with patch.object(sys, "argv", ["bootstrap.py", str(target)]), \
                 patch.object(bootstrap.shutil, "which", side_effect=lambda name: name), \
                 patch.object(bootstrap.subprocess, "run", side_effect=commands), \
                 patch.object(bootstrap, "run", side_effect=fake_run), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bootstrap.main(), 0)

            # Manual edit preserved and not passed to biome.
            self.assertTrue(app_ts.read_text(encoding="utf-8").startswith(custom_marker))
            add_calls = [(cmd, rel) for cmd, rel in ran if cmd[:2] == ["bun", "add"]]
            self.assertEqual(add_calls, [(["bun", "add", "react-dom"], "apps/web")])
            # Existing migration was not regenerated.
            self.assertFalse(any("db:generate" in cmd for cmd, _ in ran))
            # Biome only touched the manifest modified during resume, never '.' or apps/api/src/app.ts.
            biome_calls = [cmd for cmd, _ in ran if cmd and cmd[0].endswith("biome")]
            self.assertEqual(len(biome_calls), 1)
            self.assertNotIn(".", biome_calls[0])
            self.assertNotIn("apps/api/src/app.ts", biome_calls[0])
            self.assertIn("apps/web/package.json", biome_calls[0])
            self.assertNotIn("apps/web/src/routeTree.gen.ts", biome_calls[0])
            self.assertIn("--no-errors-on-unmatched", biome_calls[0])
            self.assertFalse((target / bootstrap.MARKER).exists())

    def test_resume_after_all_deps_installed_skips_biome_when_only_route_tree_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = (Path(tmp) / "resume-clean").resolve()
            target.mkdir()
            bootstrap.check_assets()
            bootstrap.copy_assets(target, "resume-clean", "1.5.0")
            (target / ".git").mkdir()
            (target / bootstrap.MARKER).write_text(
                json.dumps({"name": "resume-clean", "bun_version": "1.5.0"}) + "\n",
                encoding="utf-8",
            )
            (target / "apps/web/src/routeTree.gen.ts").write_text("// generated\n", encoding="utf-8")
            (target / "apps/api/migrations").mkdir(parents=True)
            (target / "apps/api/migrations/0000_init.sql").write_text("-- init\n", encoding="utf-8")

            root_pkg = json.loads((target / "package.json").read_text(encoding="utf-8"))
            root_pkg["devDependencies"] = {
                bootstrap.package_name_from_spec(spec): "^1.0.0"
                for spec in bootstrap.DEPENDENCIES["."]["dev"]
            }
            root_pkg["workspaces"] = {"packages": ["apps/*"], "catalog": {"hono": "^4.0.0", "zod": "^4.0.0", "typescript": "^5.0.0", "vitest": "^4.0.0"}}
            (target / "package.json").write_text(json.dumps(root_pkg, indent=2) + "\n", encoding="utf-8")
            for rel_dir, groups in (("apps/api", bootstrap.DEPENDENCIES["apps/api"]), ("apps/web", bootstrap.DEPENDENCIES["apps/web"])):
                pkg = json.loads((target / rel_dir / "package.json").read_text(encoding="utf-8"))
                for key, specs in (("dependencies", groups["prod"]), ("devDependencies", groups["dev"])):
                    section = pkg.setdefault(key, {})
                    for spec in specs:
                        name = bootstrap.package_name_from_spec(spec)
                        section.setdefault(name, "catalog:" if name in {"hono", "zod", "typescript", "vitest"} else "^1.0.0")
                (target / rel_dir / "package.json").write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")

            ran: list[list[str]] = []
            commands = [subprocess.CompletedProcess([], 128), subprocess.CompletedProcess([], 0, stdout="1.5.0\n")]
            with patch.object(sys, "argv", ["bootstrap.py", str(target)]), \
                 patch.object(bootstrap.shutil, "which", side_effect=lambda name: name), \
                 patch.object(bootstrap.subprocess, "run", side_effect=commands), \
                 patch.object(bootstrap, "run", side_effect=lambda cmd, cwd: ran.append(cmd)), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bootstrap.main(), 0)

            self.assertFalse(any(cmd and cmd[0].endswith("biome") for cmd in ran))
            self.assertFalse((target / bootstrap.MARKER).exists())

    def test_biome_suffixes_include_yaml_templates(self) -> None:
        self.assertIn(".yml", bootstrap.BIOME_SUFFIXES)
        self.assertIn(".yaml", bootstrap.BIOME_SUFFIXES)


if __name__ == "__main__":
    unittest.main()
