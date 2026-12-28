#!/usr/bin/env python3
"""Regression tests for apply_plan.py."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apply_plan  # noqa: E402


class ApplyPlanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(os.path.realpath(self.tmp.name))
        self.vault = root / "vault"
        self.outside = root / "other"
        self.vault.mkdir()
        (self.outside / "Сценарии").mkdir(parents=True)
        (self.outside / "Сценарии" / "кофе.md").write_text("сценарий", encoding="utf-8")
        (self.outside / "Сценарии" / "вложено").mkdir()
        (self.outside / "Сценарии" / "вложено" / "заметка.txt").write_text("x", encoding="utf-8")
        (self.vault / "старое.md").write_text("старая заметка", encoding="utf-8")
        self.manifest_path = root / "manifest.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = apply_plan.main([str(a) for a in args])
        return code, json.loads(out.getvalue())

    def manifest(self, operations):
        self.manifest_path.write_text(
            json.dumps({"vault": str(self.vault), "operations": operations}, ensure_ascii=False),
            encoding="utf-8",
        )
        return self.manifest_path

    def standard_ops(self):
        return [
            {"op": "mkdir", "path": "Темы/Видеоблог"},
            {"op": "copy", "from": str(self.outside / "Сценарии"), "to": "Темы/Видеоблог/Сценарии"},
            {"op": "move", "from": "старое.md", "to": "Темы/Видеоблог/старое.md"},
            {"op": "symlink", "target": "/Volumes/Missing/Проекты", "path": "Темы/Видеоблог/Проекты"},
        ]

    def test_dry_run_changes_nothing(self):
        code, result = self.run_main(self.manifest(self.standard_ops()))
        self.assertEqual(code, 0)
        self.assertEqual(len(result["would_apply"]), 4)
        self.assertFalse((self.vault / "Темы").exists())
        self.assertTrue((self.vault / "старое.md").exists())

    def test_dry_run_registers_ancestors_and_requires_link_parent(self):
        link = {"op": "symlink", "target": "/absent", "path": "A/B/link"}
        code, result = self.run_main(self.manifest([link]))
        self.assertEqual(code, 1)
        self.assertIn("destination folder missing", result["error"])
        ops = [{"op": "mkdir", "path": "A/B/C"}, link,
               {"op": "move", "from": "старое.md", "to": "A/file"}]
        self.assertEqual(self.run_main(self.manifest(ops), "--apply")[0], 0)
        self.assertTrue((self.vault / "A/B/link").is_symlink())

    def test_dry_run_report_exclusive_outside(self):
        out = self.outside / "dry.json"
        ops = [{"op": "mkdir", "path": f"dir{i}"} for i in range(200)]
        manifest = self.manifest(ops)
        code, result = self.run_main(manifest, "--out", out)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["would_apply_count"], len(ops))
        self.assertNotIn("would_apply", result)
        before = out.read_bytes()
        self.assertEqual(json.loads(before), self.run_main(manifest)[1])
        link = self.outside / "link"
        link.symlink_to(self.outside / "missing")
        for invalid in (out, link, self.vault / "report.json"):
            self.assertEqual(self.run_main(manifest, "--out", invalid)[0], 1)
        self.assertEqual(out.read_bytes(), before)
        self.assertFalse(link.exists())

    def test_undo_copy_requires_independent_original(self):
        for change in ("remove", "edit", "link", "hardlink"):
            with self.subTest(change=change):
                src, dst = self.outside / change, self.vault / change
                src.write_bytes(b"original")
                code, result = self.run_main(self.manifest([
                    {"op": "copy", "from": str(src), "to": change}]), "--apply")
                self.assertEqual(code, 0, result)
                if change == "remove":
                    self.assertEqual(self.run_main(self.manifest([
                        {"op": "remove", "path": str(src), "verified_copy": change}]), "--apply")[0], 0)
                elif change == "edit":
                    src.write_bytes(b"edited")
                else:
                    src.unlink()
                    if change == "link":
                        src.symlink_to(dst)
                    else:
                        os.link(dst, src)
                code, undo = self.run_main("--undo", result["journal"])
                self.assertEqual(code, 2, undo)
                self.assertTrue(undo["skipped"])
                self.assertEqual(dst.read_bytes(), b"original")

    def test_undo_keeps_tree_when_original_lost_empty_dir_or_parent_changed(self):
        for change in ("lost", "linked"):
            parent = self.outside / change
            src, dst = parent / "source", self.vault / change
            (src / "empty").mkdir(parents=True)
            (src / "note").write_bytes(b"original")
            code, result = self.run_main(self.manifest([
                {"op": "copy", "from": str(src), "to": change}]), "--apply")
            self.assertEqual(code, 0, result)
            if change == "lost":
                (src / "empty").rmdir()
            else:
                saved = parent.with_name("saved")
                parent.rename(saved)
                parent.symlink_to(saved)
            code, undo = self.run_main("--undo", result["journal"])
            self.assertEqual(code, 2, undo)
            self.assertTrue((dst / "empty").is_dir())
            self.assertEqual((dst / "note").read_bytes(), b"original")

    def test_undo_move_checks_kind_and_vacant_original_path(self):
        for change in ("kind_mismatch", "occupied"):
            src, dst = self.outside / change, self.vault / change
            src.write_bytes(b"original")
            code, result = self.run_main(self.manifest([
                {"op": "move", "from": str(src), "to": change}]), "--apply")
            self.assertEqual(code, 0, result)
            if change == "kind_mismatch":
                dst.unlink()
                dst.mkdir()
            else:
                src.write_bytes(b"new")
            code, undo = self.run_main("--undo", result["journal"])
            self.assertEqual(code, 2, undo)
            if change == "occupied":
                self.assertEqual(src.read_bytes(), b"new")
                self.assertEqual(dst.read_bytes(), b"original")
            else:
                self.assertTrue(dst.is_dir())
                self.assertFalse(src.exists())

    def test_undo_move_succeeds_after_atomic_replace_okf_edit_added_child_and_legacy_journal(self):
        src_file, dst_file = self.outside / "note.md", self.vault / "note.md"
        src_file.write_text("# Note\n", encoding="utf-8")
        src_dir, dst_dir = self.outside / "folder", self.vault / "folder"
        src_dir.mkdir()
        (src_dir / "a.md").write_text("a\n", encoding="utf-8")
        src_legacy, dst_legacy = self.outside / "legacy.md", self.vault / "legacy.md"
        src_legacy.write_text("legacy\n", encoding="utf-8")
        code, result = self.run_main(self.manifest([
            {"op": "move", "from": str(src_file), "to": "note.md"},
            {"op": "move", "from": str(src_dir), "to": "folder"},
            {"op": "move", "from": str(src_legacy), "to": "legacy.md"},
        ]), "--apply")
        self.assertEqual(code, 0, result)
        # Simulate atomic os.replace edit (insert_frontmatter.py / Obsidian / VS Code), new child in moved dir,
        # and a legacy journal entry lacking `kind`.
        tmp_edit = self.vault / ".note.md.tmp"
        tmp_edit.write_text("---\ntype: note\n---\n# Note\n", encoding="utf-8")
        os.replace(tmp_edit, dst_file)
        (dst_dir / "b.md").write_text("b\n", encoding="utf-8")
        journal = Path(result["journal"])
        entries = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()]
        entries[-1].pop("kind", None)
        journal.write_text("".join(json.dumps(row) + "\n" for row in entries), encoding="utf-8")
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undo)
        self.assertEqual(undo["reversed"], 3)
        self.assertTrue(src_file.read_text(encoding="utf-8").startswith("---\ntype: note"))
        self.assertTrue((src_dir / "b.md").is_file())
        self.assertEqual(src_legacy.read_text(encoding="utf-8"), "legacy\n")
        self.assertFalse(dst_file.exists())
        self.assertFalse(dst_dir.exists())
        self.assertFalse(dst_legacy.exists())

    def test_apply_then_undo_restores_original_state(self):
        code, result = self.run_main(self.manifest(self.standard_ops()), "--apply")
        self.assertEqual(code, 0, result)
        area = self.vault / "Темы" / "Видеоблог"
        self.assertEqual((area / "Сценарии" / "кофе.md").read_text(encoding="utf-8"), "сценарий")
        self.assertTrue((area / "Сценарии" / "вложено" / "заметка.txt").is_file())
        self.assertFalse((self.vault / "старое.md").exists())
        self.assertTrue((area / "Проекты").is_symlink())
        self.assertTrue((self.outside / "Сценарии" / "кофе.md").exists(), "copy keeps the original")

        code, undone = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undone)
        self.assertFalse((self.vault / "Темы").exists())
        self.assertEqual((self.vault / "старое.md").read_text(encoding="utf-8"), "старая заметка")

    def test_move_across_devices_verifies_and_undoes(self):
        source = self.outside / "Сценарии"
        with mock.patch.object(apply_plan, "same_device", return_value=False):
            code, result = self.run_main(
                self.manifest([{"op": "move", "from": str(source), "to": "Сценарии"}]), "--apply"
            )
        self.assertEqual(code, 0, result)
        self.assertFalse(source.exists())
        self.assertTrue((self.vault / "Сценарии" / "вложено" / "заметка.txt").is_file())

        code, undone = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undone)
        self.assertEqual((source / "кофе.md").read_text(encoding="utf-8"), "сценарий")
        self.assertFalse((self.vault / "Сценарии").exists())

    def test_unreadable_subtree_aborts_cross_device_move(self):
        source = self.outside / "Сценарии"
        nested = source / "вложено"
        scandir = os.scandir
        walk = os.walk
        for phase in ("walk_files", "copy", "metadata", "walk_entries"):
            with self.subTest(phase=phase):
                target = f"copy-{phase}"

                def fail_nested(path):
                    if path == nested or path == str(nested):
                        raise PermissionError(13, "access denied", str(path))
                    return scandir(path)

                def phased_walk(root, **kwargs):
                    stage = "metadata" if not kwargs.get("topdown", True) else "copy"
                    if root == source and phase == stage:
                        with mock.patch.object(os, "scandir", side_effect=fail_nested):
                            yield from walk(root, **kwargs)
                    else:
                        yield from walk(root, **kwargs)

                def fail_walk(root):
                    with mock.patch.object(os, "scandir", side_effect=fail_nested):
                        yield from original(root)

                if phase in ("copy", "metadata"):
                    fault = mock.patch.object(os, "walk", side_effect=phased_walk)
                else:
                    original = getattr(apply_plan, phase)
                    fault = mock.patch.object(apply_plan, phase, side_effect=fail_walk)

                manifest = self.manifest([{"op": "move", "from": str(source), "to": target}])
                with mock.patch.object(apply_plan, "same_device", return_value=False), \
                        fault, \
                        mock.patch.object(apply_plan, "remove_tree") as remove:
                    code, result = self.run_main(manifest, "--apply")
                self.assertEqual(code, 1, result)
                self.assertIn("access denied", result["error"])
                remove.assert_not_called()
                self.assertEqual((nested / "заметка.txt").read_bytes(), b"x")
                self.assertFalse((self.vault / target).exists())

    def test_cross_device_undo_refuses_replaced_source_directories_before_writing(self):
        for replaced in (".", "nested", "nested/deeper"):
            with self.subTest(replaced=replaced):
                fixture = self.outside / replaced.replace("/", "-")
                source = fixture / "source"
                (source / "nested" / "deeper").mkdir(parents=True)
                (source / "private.md").write_bytes(b"private root")
                (source / "nested" / "private.md").write_bytes(b"private nested")
                (source / "nested" / "deeper" / "private.md").write_bytes(b"private deep")
                target = fixture / "unrelated"
                target.mkdir()
                (target / "user.md").write_bytes(b"unrelated user data")
                destination = "moved-" + replaced.replace("/", "-")
                with mock.patch.object(apply_plan, "same_device", return_value=False):
                    code, result = self.run_main(self.manifest([
                        {"op": "move", "from": str(source), "to": destination}
                    ]), "--apply")
                self.assertEqual(code, 0, result)
                link = source if replaced == "." else source / replaced
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(target, target_is_directory=True)

                code, undone = self.run_main("--undo", result["journal"])

                self.assertEqual(sorted(path.name for path in target.iterdir()), ["user.md"])
                self.assertEqual((target / "user.md").read_bytes(), b"unrelated user data")
                self.assertTrue(link.is_symlink())
                self.assertFalse((source / "private.md").exists(), "preflight must precede every restore write")
                self.assertEqual(code, 2, undone)
                self.assertIn("link", undone["skipped"][0])
                recovery = self.vault / destination
                self.assertEqual((recovery / "private.md").read_bytes(), b"private root")
                self.assertEqual((recovery / "nested" / "private.md").read_bytes(), b"private nested")
                self.assertEqual((recovery / "nested" / "deeper" / "private.md").read_bytes(), b"private deep")

    def test_refuses_existing_destination(self):
        (self.vault / "занято.md").write_text("моё", encoding="utf-8")
        code, result = self.run_main(
            self.manifest([{"op": "move", "from": "старое.md", "to": "занято.md"}]), "--apply"
        )
        self.assertEqual(code, 1)
        self.assertIn("already exists", result["error"])
        self.assertEqual((self.vault / "занято.md").read_text(encoding="utf-8"), "моё")

    def test_refuses_destination_outside_vault(self):
        code, result = self.run_main(
            self.manifest([{"op": "copy", "from": "старое.md", "to": "../утечка.md"}]), "--apply"
        )
        self.assertEqual(code, 1)
        self.assertIn("leaves the vault", result["error"])

    def test_refuses_source_inside_an_earlier_move(self):
        (self.vault / "старое").mkdir()
        (self.vault / "старое" / "b.txt").write_text("b", encoding="utf-8")
        folder = {"op": "move", "from": "старое", "to": "А"}
        file = {"op": "move", "from": "старое/b.txt", "to": "b.txt"}
        code, _ = self.run_main(self.manifest([folder, file]))
        self.assertNotEqual(code, 0)
        code, result = self.run_main(self.manifest([file, folder]), "--apply")
        self.assertEqual(code, 0, result)
        self.assertTrue((self.vault / "b.txt").is_file())

    def test_validation_failure_changes_nothing(self):
        ops = self.standard_ops() + [{"op": "move", "from": "нет-такого.md", "to": "x.md"}]
        code, result = self.run_main(self.manifest(ops), "--apply")
        self.assertEqual(code, 1)
        self.assertFalse((self.vault / "Темы").exists())
        self.assertFalse((self.vault / apply_plan.JOURNAL_DIR).exists())

    def test_refuses_cloud_placeholder(self):
        with mock.patch.object(apply_plan, "is_placeholder", return_value=True):
            code, result = self.run_main(
                self.manifest([{"op": "copy", "from": str(self.outside / "Сценарии"), "to": "Сценарии"}])
            )
        self.assertEqual(code, 1)
        self.assertIn("cloud placeholder", result["error"])

    def test_remove_requires_identical_copy(self):
        source = self.outside / "Сценарии"
        self.run_main(self.manifest([{"op": "copy", "from": str(source), "to": "Сценарии"}]), "--apply")
        (self.vault / "Сценарии" / "кофе.md").write_text("изменено", encoding="utf-8")
        remove = [{"op": "remove", "path": str(source), "verified_copy": "Сценарии"}]
        code, result = self.run_main(self.manifest(remove), "--apply")
        self.assertEqual(code, 1)
        self.assertIn("differs", result["error"])
        self.assertTrue(source.exists())

        (self.vault / "Сценарии" / "кофе.md").write_text("сценарий", encoding="utf-8")
        code, result = self.run_main(self.manifest(remove), "--apply")
        self.assertEqual(code, 0, result)
        self.assertFalse(source.exists())

        code, undone = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 2)
        self.assertIn("cannot be restored", undone["skipped"][0])

    def test_undo_keeps_copy_changed_after_apply(self):
        code, result = self.run_main(
            self.manifest([{"op": "copy", "from": str(self.outside / "Сценарии"), "to": "Сценарии"}]), "--apply"
        )
        (self.vault / "Сценарии" / "новое.md").write_text("добавлено позже", encoding="utf-8")
        code, undone = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 2)
        self.assertTrue((self.vault / "Сценарии" / "новое.md").exists())

    def test_failed_copy_leaves_no_partial_destination(self):
        original = apply_plan.copy_tree
        calls = {"n": 0}

        def flaky(src, dst, created):
            calls["n"] += 1
            if calls["n"] == 3:
                raise OSError("disk full")
            return original(src, dst, created)

        with mock.patch.object(apply_plan, "copy_tree", side_effect=flaky):
            code, result = self.run_main(
                self.manifest([{"op": "copy", "from": str(self.outside / "Сценарии"), "to": "Сценарии"}]), "--apply"
            )
        self.assertEqual(code, 1)
        self.assertIn("undo with --undo", result["error"])
        self.assertFalse((self.vault / "Сценарии").exists())

    # Regression scenarios from the 2026-10-11 audit.

    def test_case_variant_destinations_in_one_manifest_are_refused(self):
        (self.vault / "two.md").write_text("second", encoding="utf-8")
        ops = [
            {"op": "move", "from": "старое.md", "to": "Note.md"},
            {"op": "move", "from": "two.md", "to": "note.md"},
        ]
        code, result = self.run_main(self.manifest(ops), "--apply")
        self.assertEqual(code, 1)
        self.assertIn("already exists", result["error"])
        self.assertTrue((self.vault / "старое.md").exists())

    def test_existing_case_or_unicode_variant_is_refused(self):
        import unicodedata

        (self.vault / "Заметка.md").write_text("моё", encoding="utf-8")
        nfd = unicodedata.normalize("NFD", "й.md")
        (self.vault / nfd).write_text("нфд", encoding="utf-8")
        for target in ("заметка.md", unicodedata.normalize("NFC", "й.md")):
            code, result = self.run_main(
                self.manifest([{"op": "copy", "from": "старое.md", "to": target}]), "--apply"
            )
            self.assertEqual(code, 1, target)
            self.assertIn("already exists", result["error"])
        self.assertEqual((self.vault / "Заметка.md").read_text(encoding="utf-8"), "моё")

    def test_remove_refuses_same_object_or_dependent_copy(self):
        (self.vault / "ценное.md").write_text("ценное", encoding="utf-8")
        os.symlink(self.vault / "ценное.md", self.vault / "ссылка.md")
        for copy in ("ценное.md", "Ценное.md", "ссылка.md"):
            code, result = self.run_main(
                self.manifest([{"op": "remove", "path": "ценное.md", "verified_copy": copy}]), "--apply"
            )
            self.assertEqual(code, 1, copy)
        self.assertTrue((self.vault / "ценное.md").exists())

    def test_remove_refuses_cross_removal_and_mixed_manifest(self):
        (self.vault / "A").mkdir()
        (self.vault / "A" / "f.md").write_text("x", encoding="utf-8")
        (self.vault / "B").mkdir()
        (self.vault / "B" / "f.md").write_text("x", encoding="utf-8")
        cross = [
            {"op": "remove", "path": "A", "verified_copy": "B"},
            {"op": "remove", "path": "B", "verified_copy": "A"},
        ]
        code, result = self.run_main(self.manifest(cross), "--apply")
        self.assertEqual(code, 1)
        self.assertIn("verified copy", result["error"])
        mixed = [{"op": "mkdir", "path": "C"}, {"op": "remove", "path": "A", "verified_copy": "B"}]
        code, result = self.run_main(self.manifest(mixed), "--apply")
        self.assertEqual(code, 1)
        self.assertIn("manifest of their own", result["error"])
        self.assertTrue((self.vault / "A" / "f.md").exists() and (self.vault / "B" / "f.md").exists())

    def test_nothing_is_written_through_a_link(self):
        external = self.outside / "disk"
        external.mkdir()
        ops = [
            {"op": "symlink", "target": str(external), "path": "Проекты"},
            {"op": "move", "from": "старое.md", "to": "Проекты/старое.md"},
        ]
        code, result = self.run_main(self.manifest(ops), "--apply")
        self.assertEqual(code, 1)
        self.assertIn("link", result["error"])
        os.symlink(external, self.vault / "Диск")
        (external / "проект.txt").write_text("p", encoding="utf-8")
        for ops in (
            [{"op": "mkdir", "path": "Диск/новое"}],
            [{"op": "move", "from": "Диск/проект.txt", "to": "проект.txt"}],
        ):
            code, result = self.run_main(self.manifest(ops), "--apply")
            self.assertEqual(code, 1, ops)
            self.assertIn("link", result["error"])
        self.assertEqual(sorted(p.name for p in external.iterdir()), ["проект.txt"])

    def test_interrupted_cross_device_move_is_restored(self):
        source = self.outside / "Сценарии"
        original_link = source / "original-link"
        original_link.symlink_to(self.vault / "старое.md")
        original_remove = apply_plan.remove_tree

        def half_remove(path):
            (Path(path) / "кофе.md").unlink()
            raise OSError("interrupted")

        with mock.patch.object(apply_plan, "same_device", return_value=False), \
                mock.patch.object(apply_plan, "remove_tree", side_effect=half_remove):
            code, result = self.run_main(
                self.manifest([{"op": "move", "from": str(source), "to": "Сценарии"}]), "--apply"
            )
        self.assertEqual(code, 1)
        journal = result["error"].split("--undo ")[-1]
        self.assertFalse((source / "кофе.md").exists())
        with mock.patch.object(apply_plan, "remove_tree", side_effect=original_remove):
            code, undone = self.run_main("--undo", journal)
        self.assertEqual(code, 0, undone)
        self.assertEqual((source / "кофе.md").read_text(encoding="utf-8"), "сценарий")
        self.assertTrue(original_link.is_symlink(), "an original leaf link is restored without traversing it")
        self.assertEqual(os.readlink(original_link), str(self.vault / "старое.md"))
        self.assertFalse((self.vault / "Сценарии").exists())
        code, again = self.run_main("--undo", journal)
        self.assertEqual(code, 1)
        self.assertIn("already undone", again["error"])

    @unittest.skipUnless(sys.platform == "darwin", "Finder metadata exists on macOS only")
    def test_copy_keeps_finder_metadata(self):
        import subprocess

        note = self.outside / "Сценарии" / "кофе.md"
        subprocess.run(["xattr", "-w", "com.apple.metadata:kMDItemComment", "важно", str(note)], check=True)
        code, result = self.run_main(
            self.manifest([{"op": "copy", "from": str(note), "to": "кофе.md"}]), "--apply"
        )
        self.assertEqual(code, 0, result)
        names = subprocess.run(["xattr", str(self.vault / "кофе.md")], capture_output=True, text=True).stdout
        self.assertIn("kMDItemComment", names)

    def test_dataless_flag_marks_placeholder(self):
        from types import SimpleNamespace

        with mock.patch.object(apply_plan.os, "lstat", return_value=SimpleNamespace(st_flags=apply_plan.SF_DATALESS)):
            self.assertTrue(apply_plan.is_placeholder(Path("x")))
        with mock.patch.object(apply_plan.os, "lstat", return_value=SimpleNamespace(st_flags=0)):
            self.assertFalse(apply_plan.is_placeholder(Path("x")))

    def test_undo_preserves_new_empty_directory(self):
        source = self.outside / "Сценарии"
        code, result = self.run_main(self.manifest([{"op": "copy", "from": str(source), "to": "copied"}]), "--apply")
        self.assertEqual(code, 0, result)
        added = self.vault / "copied" / "user-empty"
        added.mkdir()
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 2, undo)
        self.assertTrue(added.is_dir())

    def test_cross_device_undo_restores_empty_directory_and_modes(self):
        source = self.outside / "Сценарии"
        (source / "empty").mkdir()
        os.chmod(source / "вложено", 0o700)
        with mock.patch.object(apply_plan, "same_device", return_value=False):
            code, result = self.run_main(self.manifest([{"op": "move", "from": str(source), "to": "moved"}]), "--apply")
        self.assertEqual(code, 0, result)
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undo)
        self.assertTrue((source / "empty").is_dir())
        self.assertEqual((source / "вложено").stat().st_mode & 0o777, 0o700)

    def test_failed_tree_copy_keeps_user_replacement(self):
        source = self.outside / "two-files"
        source.mkdir()
        (source / "a.md").write_bytes(b"original a")
        (source / "b.md").write_bytes(b"original b")
        original = apply_plan.copy_tree
        user_path = self.vault / "copied" / "a.md"

        def fail_after_user_replace(src, dst, created):
            if src.name == "b.md":
                replacement = user_path.parent / "replacement"
                replacement.write_bytes(b"user data")
                os.replace(replacement, user_path)
                raise OSError("controlled later-file failure")
            return original(src, dst, created)

        with mock.patch.object(apply_plan, "copy_tree", side_effect=fail_after_user_replace):
            code, result = self.run_main(self.manifest([{"op": "copy", "from": str(source), "to": "copied"}]), "--apply")
        self.assertEqual(code, 1, result)
        self.assertTrue(user_path.is_file())
        self.assertEqual(user_path.read_bytes(), b"user data")

    def test_undo_preserves_user_mode_edit(self):
        code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": "copied.md"}]), "--apply")
        self.assertEqual(code, 0, result)
        target = self.vault / "copied.md"
        os.chmod(target, 0o600)
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 2, undo)
        self.assertTrue(target.exists())
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    @unittest.skipUnless(sys.platform == "darwin", "Finder metadata exists on macOS only")
    def test_cross_device_undo_preserves_directory_finder_metadata(self):
        import subprocess
        source = self.outside / "Сценарии"
        for path in (source, source / "вложено"):
            subprocess.run(["xattr", "-w", "com.apple.metadata:kMDItemComment", "original metadata", str(path)], check=True)
        with mock.patch.object(apply_plan, "same_device", return_value=False):
            code, result = self.run_main(self.manifest([{"op": "move", "from": str(source), "to": "moved"}]), "--apply")
        self.assertEqual(code, 0, result)
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undo)
        for path in (source, source / "вложено"):
            value = subprocess.run(["xattr", "-p", "com.apple.metadata:kMDItemComment", str(path)], capture_output=True, text=True, check=False)
            self.assertEqual(value.returncode, 0, value.stderr)
            self.assertEqual(value.stdout.strip(), "original metadata")

    @unittest.skipUnless(sys.platform == "darwin", "Finder metadata exists on macOS only")
    def test_undo_preserves_user_finder_metadata(self):
        import subprocess
        code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": "copied.md"}]), "--apply")
        self.assertEqual(code, 0, result)
        target = self.vault / "copied.md"
        subprocess.run(["xattr", "-w", "com.apple.metadata:kMDItemComment", "user metadata", str(target)], check=True)
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 2, undo)
        self.assertTrue(target.is_file())
        value = subprocess.run(["xattr", "-p", "com.apple.metadata:kMDItemComment", str(target)], capture_output=True, text=True, check=False)
        self.assertEqual(value.returncode, 0, value.stderr)
        self.assertEqual(value.stdout.strip(), "user metadata")

    def test_failed_file_copy_does_not_leave_partial_file(self):
        import ctypes
        import errno

        class FailedCall:
            def __init__(self, by_fd):
                self.by_fd = by_fd
            def __call__(self, src, dst, *_):
                if self.by_fd:
                    os.write(dst, b"partial")
                else:
                    Path(os.fsdecode(dst)).write_bytes(b"partial")
                ctypes.set_errno(errno.ENOSPC)
                return -1

        class FailedLibc:
            copyfile = FailedCall(False)
            fcopyfile = FailedCall(True)

        if sys.platform == "darwin":
            patch = mock.patch.object(apply_plan.ctypes, "CDLL", return_value=FailedLibc())
        else:
            def incomplete(reader, writer, *_):
                writer.write(b"partial")
                raise OSError(errno.ENOSPC, "controlled copy failure")
            patch = mock.patch.object(apply_plan.shutil, "copyfileobj", side_effect=incomplete)
        with patch:
            code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": "partial.md"}]), "--apply")
        self.assertEqual(code, 1, result)
        self.assertFalse((self.vault / "partial.md").exists())

    def test_journal_symlink_is_rejected(self):
        external = self.outside / "journal-target"
        external.mkdir()
        (self.vault / apply_plan.JOURNAL_DIR).symlink_to(external, target_is_directory=True)
        code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": "copy.md"}]), "--apply")
        self.assertEqual(code, 1, result)
        self.assertEqual(list(external.iterdir()), [])
        self.assertFalse((self.vault / "copy.md").exists())

    def test_parent_symlink_after_validation_is_rejected(self):
        (self.vault / "dest").mkdir()
        external = self.outside / "parent-target"
        external.mkdir()
        planned = apply_plan.Plan({"vault": str(self.vault), "operations": [{"op": "copy", "from": "старое.md", "to": "dest/copy.md"}]}).validate()
        (self.vault / "dest").rmdir()
        (self.vault / "dest").symlink_to(external, target_is_directory=True)
        with self.assertRaises(apply_plan.PlanError):
            apply_plan.apply(planned, self.vault / apply_plan.JOURNAL_DIR / "run.jsonl")
        self.assertEqual(list(external.iterdir()), [])

    def test_case_distinct_sibling_destination_is_rejected(self):
        sibling = self.vault.parent / "VAULT"
        try:
            sibling.mkdir()
        except FileExistsError:
            self.skipTest("filesystem does not distinguish these directory names")
        code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": str(sibling / "escape.md")}]), "--apply")
        self.assertEqual(code, 1, result)
        self.assertFalse((sibling / "escape.md").exists())


    @unittest.skipUnless(sys.platform == "darwin", "extended ACLs exist on macOS only")
    def test_undo_preserves_user_acl_edit(self):
        import pwd
        import subprocess
        code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": "copied.md"}]), "--apply")
        self.assertEqual(code, 0, result)
        target = self.vault / "copied.md"
        username = pwd.getpwuid(os.getuid()).pw_name
        subprocess.run(["chmod", "+a", f"{username} allow read", str(target)], check=True)
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 2, undo)
        self.assertTrue(target.is_file())
        acl = subprocess.run(["ls", "-le", str(target)], capture_output=True, text=True, check=True)
        self.assertIn("allow read", acl.stdout)

    def test_copy_works_when_descriptor_inode_differs_from_path(self):
        # exFAT/FAT on macOS report a different inode for a new file's descriptor than for its path.
        real_fstat = os.fstat

        def shifted(descriptor):
            fields = list(real_fstat(descriptor))
            fields[1] += 1_000_000
            return os.stat_result(fields)

        with mock.patch.object(apply_plan.os, "fstat", side_effect=shifted):
            code, result = self.run_main(self.manifest([{"op": "copy", "from": str(self.outside / "Сценарии"), "to": "copied"}]), "--apply")
        self.assertEqual(code, 0, result)
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undo)
        self.assertFalse((self.vault / "copied").exists())

    def test_cross_device_undo_recreates_removed_source_parent(self):
        source = self.outside / "Сценарии"
        with mock.patch.object(apply_plan, "same_device", return_value=False):
            code, result = self.run_main(self.manifest([{"op": "move", "from": str(source), "to": "moved"}]), "--apply")
        self.assertEqual(code, 0, result)
        self.outside.rmdir()
        code, undo = self.run_main("--undo", result["journal"])
        self.assertEqual(code, 0, undo)
        self.assertEqual((source / "кофе.md").read_text(encoding="utf-8"), "сценарий")
        self.assertFalse((self.vault / "moved").exists())

    def test_undo_accepts_aliased_journal_path_but_not_linked_journal_folder(self):
        code, result = self.run_main(self.manifest([{"op": "copy", "from": "старое.md", "to": "copied.md"}]), "--apply")
        self.assertEqual(code, 0, result)
        journal = Path(result["journal"])
        moved = self.outside / "elsewhere" / apply_plan.JOURNAL_DIR
        moved.parent.mkdir()
        journal.parent.rename(moved)
        journal.parent.symlink_to(moved, target_is_directory=True)
        code, refused = self.run_main("--undo", journal)
        self.assertEqual(code, 1, refused)
        self.assertTrue((self.vault / "copied.md").exists())
        journal.parent.unlink()
        moved.rename(journal.parent)
        alias = self.vault.parent / "alias"
        alias.symlink_to(self.vault, target_is_directory=True)
        code, undo = self.run_main("--undo", alias / apply_plan.JOURNAL_DIR / journal.name)
        self.assertEqual(code, 0, undo)
        self.assertFalse((self.vault / "copied.md").exists())


if __name__ == "__main__":
    unittest.main()
