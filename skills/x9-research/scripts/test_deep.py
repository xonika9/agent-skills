"""Offline checks for the deep research installer and launch boundaries."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import deep


def packet():
    return {
        "question": "Which plan meets the deadline?",
        "subjects": ["Plan"],
        "scope": "packet",
        "materials": "A. One task is due Monday.",
        "project": "scratch",
        "models": {role: {"instanceId": "local", "model": role}
                   for role in ("collector", "verifier", "writer")},
    }


class DeepTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        sandbox = patch.dict(os.environ, T3CODE_WORKFLOWS=str(self.folder / "workflows"))
        sandbox.start()
        self.addCleanup(sandbox.stop)

    def test_installer_is_idempotent_and_preserves_local_edits(self):
        file = deep.install()
        original = file.stat().st_ino
        self.assertEqual(file.read_bytes(), deep.build())
        self.assertEqual(deep.install().stat().st_ino, original)
        page = (deep.ASSETS / "deep.html").read_text(encoding="utf-8")
        self.assertIn(json.dumps(page, ensure_ascii=False), file.read_text())
        self.assertNotIn("__DEEP_TEMPLATE__", file.read_text())
        file.write_text("// locally edited")
        with self.assertRaises(ValueError):
            deep.install()
        self.assertEqual(file.read_text(), "// locally edited")

    def test_symlink_is_not_replaced(self):
        target = deep.target()
        target.parent.mkdir()
        target.symlink_to(self.folder / "absent.ts")
        with self.assertRaises(ValueError):
            deep.install()
        self.assertTrue(target.is_symlink())

    def test_explicit_boundaries(self):
        for change in ({"minutes": 0}, {"minutes": True}, {"rounds": 31},
                       {"checkpoint": "false"}, {"scope": "auto"}, {"materials": " "},
                       {"models": {}}, {"project": ""}, {"question": ""}, {"extra": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                deep.validate({**packet(), **change})
        value = deep.validate(packet())
        self.assertFalse(value["checkpoint"])
        self.assertEqual((value["rounds"], value["minutes"]), (3, 120))

    def test_decision_and_prior_boundaries(self):
        check = {"premise": "cost", "next": "sum fees", "wouldChange": "over budget"}
        for change in ({"subjects": []}, {"subjects": ["A", " a "]}, {"subjects": [1]},
                       {"subjects": [" "]}, {"challenge": check},
                       {"initial": "A", "challenge": {**check, "next": ""}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                deep.validate({**packet(), **change})
        self.assertEqual(deep.validate({**packet(), "initial": "A", "challenge": check})["challenge"], check)

    def test_cli_in_t3_home(self):
        with patch.dict(os.environ, PATH="", T3CODE_HOME=str(self.folder)):
            with self.assertRaisesRegex(ValueError, "Missing t3"):
                deep.cli()
            binary = self.folder / "bin" / "t3"
            binary.parent.mkdir()
            binary.touch(mode=0o700)
            self.assertEqual(deep.cli(), str(binary))

    def test_unsafe_start_never_calls_t3(self):
        path = self.folder / "input.json"
        path.write_text(json.dumps(packet()))
        with patch.object(deep.subprocess, "run") as call:
            # Blank key fails
            with patch.object(sys, "argv", ["deep", "start", str(path), "--key", " "]):
                with self.assertRaises(ValueError):
                    deep.main()
            # --no-install fails when workflow is missing
            with patch.object(sys, "argv", ["deep", "start", str(path), "--key", "k1", "--no-install"]):
                with self.assertRaises(ValueError):
                    deep.main()
            # Locally edited workflow fails even without --no-install
            installed = deep.install()
            installed.write_text("// locally edited")
            with patch.object(sys, "argv", ["deep", "start", str(path), "--key", "k1"]):
                with self.assertRaises(ValueError):
                    deep.main()
            call.assert_not_called()

    def test_start_auto_installs_and_updates_generated_workflow(self):
        path = self.folder / "input.json"
        path.write_text(json.dumps(packet()))
        fake_res = subprocess.CompletedProcess(
            args=["t3"], returncode=0, stdout=json.dumps({"id": "run-123"}), stderr=""
        )
        # Auto-install when missing
        with patch.object(deep, "cli", return_value="/fake/t3"), \
             patch.object(deep.subprocess, "run", return_value=fake_res) as call, \
             patch.object(sys, "argv", ["deep", "start", str(path), "--key", "k-auto"]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                deep.main()
            self.assertEqual(deep.target().read_bytes(), deep.build())
            self.assertEqual(json.loads(buf.getvalue())["id"], "run-123")
            call.assert_called_once()

        # Auto-update when an older generated workflow is installed
        old_body = b"// older generated version\n"
        deep.target().write_bytes((deep.STAMP + deep.digest(old_body) + "\n").encode() + old_body)
        with patch.object(deep, "cli", return_value="/fake/t3"), \
             patch.object(deep.subprocess, "run", return_value=fake_res) as call, \
             patch.object(sys, "argv", ["deep", "start", str(path), "--key", "k-upd"]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                deep.main()
            self.assertEqual(deep.target().read_bytes(), deep.build())
            call.assert_called_once()

    def test_run_id_does_not_control_the_path(self):
        self.assertEqual(deep.output("../../etc").parent, deep.output("run").parent)
        self.assertNotEqual(deep.output("run"), deep.output("run-2"))


if __name__ == "__main__":
    unittest.main()
