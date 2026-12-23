#!/usr/bin/env python3
"""Tests for inspect_vault.py."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "inspect_vault.py"


def run_cli(*args: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def run_inspect(*args: str, out: Path | None = None) -> tuple[dict, dict]:
    """Run inspect; return (stdout summary, full report read from the report file)."""
    extra = ["--out", str(out)] if out else []
    summary = run_cli("inspect", *args, *extra)
    return summary, json.loads(Path(summary["report_file"]).read_text(encoding="utf-8"))


def write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


SAMPLE_AGENTS = """# Vault

<!-- x9-personal-vault:start -->
## Personal vault

### Where new material goes

Every matter lives in one topic folder, `Темы/<Name>/`, whether it never ends or takes a month.

Streams: `Темы/Видеоблог/Ролики/` (template `Система/Шаблоны/ролик.md`).

`Входящее/` is the user's drop zone for notes and files they want sorted; never create anything in it.

`Архив/` holds old periods; add to it or change it only when the user asks.

### Properties

- Topic or episode `README.md`, from its template: `state`; `step`; `area`, one of `Здоровье`, `Контент`, `Быт`; `aliases`.

### Boundaries

- `Темы/Видеоблог/Проекты` links to an external disk. Never move, rename, or delete anything inside it.
- `Темы/Дневник` is off limits: never read, summarize, move, or modify anything inside it.
<!-- x9-personal-vault:end -->
"""


class InspectVaultTests(unittest.TestCase):
    def test_daily_template_and_localized_chronicle(self) -> None:
        template = (SCRIPT.parents[1] / "references" / "agents-block.md").read_text(encoding="utf-8")
        block = template.split("```markdown\n", 1)[1].split("```", 1)[0]
        for name in ("Хроника", "Life stories"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                text = block.replace("<Chronicle>", name).replace("<Topics>", "Cases")
                text = text.replace("<System>", "Files").replace("<Templates>", "Forms")
                write_file(root / "AGENTS.md", text)
                (root / "Cases").mkdir()
                (root / "Files").mkdir()
                missing = run_cli("check", tmp)
                self.assertTrue(any(d["path"] == name for d in missing["rule_drift"]))
                write_file(root / name / "2031" / "May 2031.md", "Manual text")
                report = run_cli("check", tmp)
                self.assertFalse(any(d["path"] in (name, "Cases", "Files") for d in report["rule_drift"]))
                self.assertEqual(report, run_cli("check", tmp))
                self.assertEqual((root / "AGENTS.md").read_text(encoding="utf-8"), text)

    def test_manual_vault_and_protected_memory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = SAMPLE_AGENTS.replace("### Boundaries", "### Boundaries\n- `memory` is off limits: skip")
            write_file(root / "AGENTS.md", text)
            write_file(root / "memory" / "USER.md", "`deleted/missing.md`")
            report = run_cli("check", tmp)
            self.assertFalse(any(d["path"].startswith("memory") or "Chronicle" in d["issue"]
                                 for d in report["rule_drift"]))
            self.assertFalse(any("Chronicle" in d["check"] for d in report["not_checked"]))
            write_file(root / "AGENTS.md", text + text)
            report = run_cli("check", tmp)
            self.assertIn("duplicate", report["rule_drift"][0]["issue"])

    def test_setup_exclusions_apply_to_tree_counts_and_duplicates_across_roots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first, second = base / "one", base / "two"
            private = first / "nested" / "private"
            hidden = second / "hidden.md"
            write_file(private / "secret.md", "equal")
            write_file(hidden, "equal")
            write_file(first / "nested" / "private-other" / "public.md", "equal")
            write_file(second / "other.md", "other")
            (second / "link-to-private").symlink_to(private / "secret.md")
            summary, data = run_inspect(str(first), str(second), "--exclude", str(private),
                                        "--exclude", str(hidden), out=base / "report.json")
            for report in (summary, data):
                self.assertNotIn("secret.md", str(report))
                self.assertNotIn("hidden.md", str(report))
                self.assertEqual([r["kinds"]["markdown"]["count"] for r in report["roots"]], [1, 1])
            self.assertIn("public.md", str(data["roots"][0]["tree"]))
            self.assertEqual(data["roots"][1]["symlinks"], [])
            children = data["roots"][0]["tree"]["children"][0]["children"]
            self.assertEqual([entry["name"] for entry in children], ["private-other"])
            self.assertEqual(data["exact_duplicates"], [])

    def test_excluded_input_and_output_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            private, root = base / "private", base / "public"
            root.mkdir()
            private.mkdir()
            alias = base / "alias"
            alias.symlink_to(private, target_is_directory=True)
            for source, report in ((alias, base / "report.json"), (root, alias / "report.json")):
                with self.subTest(source=source):
                    proc = subprocess.run(
                        [sys.executable, str(SCRIPT), "inspect", str(source), "--exclude", str(private),
                         "--out", str(report)], capture_output=True, text=True,
                    )
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn("excluded", proc.stderr)
                    self.assertFalse(report.exists())

    def test_inbox_excludes_files_and_nested_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = ["Входящее/Личное/a.md", "Входящее/Разбор/b.md", "Входящее/Разбор/c.md"]
            rules = "- `Входящее/Личное` is off limits: skip\n- `Входящее/Разбор/b.md` is off limits: skip"
            write_file(root / "AGENTS.md", SAMPLE_AGENTS.replace("### Boundaries", rules))
            for name in names:
                write_file(root / name, "note")
                os.utime(root / name, (1, 1))
            report = run_cli("check", tmp)
            stale = [item["path"] for item in report["hygiene"] if item["path"].startswith("Входящее/")]
            self.assertEqual(stale, names[2:])

    def test_inspect_detects_duplicates_versions_junk_large_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "messy"
            root.mkdir()
            write_file(root / "notes.md", "same content")
            write_file(root / "sub" / "notes (1).md", "same content")
            write_file(root / "~$draft.docx", "lock")
            (root / "empty.txt").write_bytes(b"")
            (root / "big.bin").write_bytes(b"x" * (2 * 1024 * 1024))
            os.symlink("/nonexistent/disk/path", root / "ext_link")

            summary, data = run_inspect(str(root), "--max-read-mb", "1")
            self.assertEqual(summary["exact_duplicates"]["groups"], 1)
            self.assertEqual(summary["junk_files"]["count"], 2)
            self.assertEqual(summary["large_files"]["count"], 1)
            self.assertEqual(summary["roots"][0]["symlinks"]["unreachable"], 1)
            self.assertIn("sub", {t["name"] for t in summary["roots"][0]["top_level"]})
            self.assertEqual(data["mode"], "inspect")
            self.assertEqual(len(data["exact_duplicates"]), 1)
            self.assertEqual(
                data["exact_duplicates"][0]["files"],
                ["notes.md", "sub/notes (1).md"],
            )
            self.assertTrue(any(v["path"] == "sub/notes (1).md" for v in data["version_suffixed_copies"]))
            junk_reasons = {j["path"]: j["reason"] for j in data["junk_files"]}
            self.assertEqual(junk_reasons["~$draft.docx"], "office_lock")
            self.assertEqual(junk_reasons["empty.txt"], "empty_file")
            self.assertEqual(len(data["large_files"]), 1)
            self.assertTrue(data["large_files"][0]["skip_content_read"])
            self.assertEqual(data["roots"][0]["symlinks"][0]["reachable"], False)

    def test_check_finds_rule_drift_hygiene_and_respects_off_limits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            vault.mkdir()
            write_file(vault / "AGENTS.md", SAMPLE_AGENTS)
            write_file(vault / "CLAUDE.md", "@AGENTS.md\n")
            (vault / "Входящее").mkdir()
            (vault / "Темы").mkdir()
            (vault / "Архив").mkdir()
            (vault / "Система" / "Шаблоны").mkdir(parents=True)
            (vault / "memory").mkdir()

            # Stream template and item with bad stage
            write_file(
                vault / "Система" / "Шаблоны" / "ролик.md",
                "---\nstage: идея # идея → сценарий → готово\naliases: []\n---\n",
            )
            write_file(
                vault / "Темы" / "Видеоблог" / "README.md",
                "---\nstate: active\nstep: снять выпуск\narea: Контент\naliases:\n  - Видеоблог\n---\n",
            )
            write_file(
                vault / "Темы" / "Видеоблог" / "Ролики" / "2026-01-01 тест" / "README.md",
                "---\nstage: неизвестно\naliases: []\n---\n",
            )

            # Disconnected external link
            os.symlink("/nonexistent/disk", vault / "Темы" / "Видеоблог" / "Проекты")

            # Topic with invalid area, missing step, log.md with frontmatter, parallel copy, unlisted subfolder, stalled
            write_file(
                vault / "Темы" / "Ремонт" / "README.md",
                "---\nstate: active\narea: Неизвестно\naliases:\n  - Другое\n---\n# Ремонт\n",
            )
            write_file(
                vault / "Темы" / "Ремонт" / "log.md",
                "---\ntype: log\n---\n## 2025-01-01\n- старт\n",
            )
            write_file(vault / "Темы" / "Ремонт" / "смета-codex.md", "copy")
            write_file(vault / "Темы" / "Ремонт" / "Кухня" / "заметка.md", "text")
            old_ts = time.time() - 90 * 86400
            for p in (vault / "Темы" / "Ремонт").rglob("*"):
                if p.is_file():
                    os.utime(p, (old_ts, old_ts))

            # Off-limits private folder with intentional violations that MUST be skipped
            write_file(
                vault / "Темы" / "Дневник" / "log.md",
                "---\ntype: log\n---\n",
            )
            write_file(vault / "Темы" / "Дневник" / "note-codex.md", "private")

            # Stray root file + stale inbox + broken MEMORY.md pointer
            write_file(vault / "stray.txt", "oops")
            inbox_note = vault / "Входящее" / "old.md"
            write_file(inbox_note, "old thought")
            os.utime(inbox_note, (old_ts, old_ts))
            write_file(vault / "memory" / "MEMORY.md", "- See `Темы/Удалённая/README.md`\n")

            data = run_cli("check", str(vault))
            self.assertEqual(data["mode"], "check")

            rule_paths = {f["path"] for f in data["rule_drift"]}
            hygiene_paths = {f["path"] for f in data["hygiene"]}
            not_checked_names = {f["check"] for f in data["not_checked"]}

            # Rule drift assertions
            self.assertIn("stray.txt", rule_paths)
            self.assertIn("Темы/Ремонт/README.md", rule_paths)
            self.assertIn("Темы/Ремонт/log.md", rule_paths)
            self.assertIn("Темы/Ремонт/смета-codex.md", rule_paths)
            self.assertIn("Темы/Видеоблог/Ролики/2026-01-01 тест", rule_paths)
            self.assertIn("Темы/Видеоблог/Ролики/2026-01-01 тест/README.md", rule_paths)
            self.assertIn("memory/MEMORY.md", rule_paths)

            # Hygiene assertions
            self.assertIn("Входящее/old.md", hygiene_paths)
            self.assertIn("Темы/Ремонт", hygiene_paths)
            self.assertIn("Темы/Ремонт/README.md", hygiene_paths)
            self.assertIn("Темы/Видеоблог/Проекты", hygiene_paths)

            # Off-limits respected
            self.assertFalse(any("Дневник" in p for p in rule_paths | hygiene_paths))
            self.assertIn("off-limits path `Темы/Дневник`", not_checked_names)
            self.assertIn("x9-okf-docs validation", not_checked_names)

    def test_edge_cases_comments_archives_nfd_missing_keys_and_git_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            vault.mkdir()
            write_file(vault / "AGENTS.md", SAMPLE_AGENTS)
            write_file(vault / "CLAUDE.md", "@AGENTS.md\n")
            (vault / ".git" / "objects").mkdir(parents=True)
            write_file(vault / ".git" / "HEAD", "ref: refs/heads/main\n")
            (vault / "Входящее").mkdir()
            (vault / "Темы").mkdir()
            (vault / "Архив").mkdir()
            (vault / "Система" / "Шаблоны").mkdir(parents=True)
            (vault / "memory").mkdir()

            # inspect must exclude .git from build_tree
            _, insp = run_inspect(str(vault))
            tree_names = [c["name"] for c in insp["roots"][0]["tree"].get("children", [])]
            self.assertNotIn(".git", tree_names)

            # Stream item with inline YAML comment on valid stage -> must PASS
            write_file(
                vault / "Система" / "Шаблоны" / "ролик.md",
                "---\nstage: идея # идея → сценарий → готово\naliases: []\n---\n",
            )
            write_file(
                vault / "Темы" / "Видеоблог" / "README.md",
                "---\nstate: active\nstep: снять выпуск\narea: Контент\naliases:\n  - Видеоблог\n---\n",
            )
            write_file(
                vault / "Темы" / "Видеоблог" / "Ролики" / "Первый выпуск" / "README.md",
                "---\nstage: идея # идея → сценарий → готово\naliases:\n  - Первый выпуск\n---\n",
            )

            # Topic missing state and area completely -> must be caught
            write_file(
                vault / "Темы" / "Пустая" / "README.md",
                "---\naliases:\n  - Пустая\n---\n# Пустая\n",
            )

            # Parallel copies inside raw/, topic archive/, and root Архив/ -> must NOT be flagged
            write_file(vault / "Темы" / "Видеоблог" / "raw" / "draft-old.md", "raw")
            write_file(vault / "Темы" / "Видеоблог" / "archive" / "note-backup.md", "old")
            write_file(vault / "Архив" / "2024" / "report-codex.md", "archived")

            # NFD folder name vs NFC aliases & README mention -> must NOT be falsely flagged
            nfd_topic = unicodedata.normalize("NFD", "Йога")
            nfd_sub = unicodedata.normalize("NFD", "Учёт")
            write_file(
                vault / "Темы" / nfd_topic / "README.md",
                "---\nstate: reference\narea: Здоровье\naliases:\n  - Йога\n---\n- Учёт\n",
            )
            write_file(vault / "Темы" / nfd_topic / nfd_sub / "заметка.md", "ok")

            data = run_cli("check", str(vault))
            rule_issues = [(f["path"], f["issue"]) for f in data["rule_drift"]]
            hygiene_issues = [(f["path"], f["issue"]) for f in data["hygiene"]]

            # Inline comment on stage passed
            self.assertFalse(any("Первый выпуск" in p for p, _ in rule_issues))
            # Missing state and area caught on top-level topic
            self.assertTrue(any(p == "Темы/Пустая/README.md" and "state" in i for p, i in rule_issues))
            self.assertTrue(any(p == "Темы/Пустая/README.md" and "area" in i for p, i in rule_issues))
            # raw/, topic archive/, and Архив/ skipped for parallel copy checks
            self.assertFalse(any("draft-old.md" in p or "note-backup.md" in p or "report-codex.md" in p for p, _ in rule_issues))
            # NFD vs NFC aliases & README mention matched cleanly
            self.assertFalse(any("Йога" in unicodedata.normalize("NFC", p) for p, _ in rule_issues + hygiene_issues))

    def test_unparsed_block_fields_reported_as_not_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            vault.mkdir()
            write_file(
                vault / "AGENTS.md",
                "<!-- x9-personal-vault:start -->\n## Personal vault\nCustom prose.\n<!-- x9-personal-vault:end -->\n",
            )
            data = run_cli("check", str(vault))
            not_checked_names = {f["check"] for f in data["not_checked"]}
            self.assertIn("topic `area` values against block list", not_checked_names)
            self.assertIn("block folder name `topics_dir`", not_checked_names)

    def test_user_md_pointers_missing_topic_readme_and_placeholder_step(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            vault.mkdir()
            write_file(vault / "AGENTS.md", SAMPLE_AGENTS)
            write_file(vault / "CLAUDE.md", "@AGENTS.md\n")
            (vault / "Входящее").mkdir()
            (vault / "Темы").mkdir()
            (vault / "Архив").mkdir()
            (vault / "Система" / "Шаблоны").mkdir(parents=True)
            (vault / "memory").mkdir()

            # Broken pointer in memory/USER.md
            write_file(vault / "memory" / "USER.md", "- See `Темы/Пропавшая/README.md`\n")

            # Topic folder without README.md
            (vault / "Темы" / "Без описания").mkdir()

            # Topics with unfilled placeholder step values
            write_file(
                vault / "Темы" / "Заглушка1" / "README.md",
                "---\nstate: active\nstep: <next action>\narea: Быт\naliases:\n  - Заглушка1\n---\n",
            )
            write_file(
                vault / "Темы" / "Заглушка2" / "README.md",
                "---\nstate: waiting\nstep: \"{{waiting for}}\"\narea: Быт\naliases:\n  - Заглушка2\n---\n",
            )

            data = run_cli("check", str(vault))
            rule_issues = [(f["path"], f["issue"]) for f in data["rule_drift"]]

            self.assertTrue(any(p == "memory/USER.md" and "Пропавшая" in i for p, i in rule_issues))
            self.assertTrue(any(p == "Темы/Без описания" and "no README.md" in i for p, i in rule_issues))
            self.assertTrue(any(p == "Темы/Заглушка1/README.md" and "step" in i for p, i in rule_issues))
            self.assertTrue(any(p == "Темы/Заглушка2/README.md" and "step" in i for p, i in rule_issues))

    def test_unreadable_folders_reported_in_inspect_and_check(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("root bypasses chmod 000")
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            vault.mkdir()
            write_file(vault / "AGENTS.md", SAMPLE_AGENTS)
            write_file(vault / "CLAUDE.md", "@AGENTS.md\n")
            (vault / "Входящее").mkdir()
            (vault / "Темы").mkdir()
            (vault / "Архив").mkdir()
            (vault / "Система" / "Шаблоны").mkdir(parents=True)
            (vault / "memory").mkdir()

            locked = vault / "Темы" / "Закрытая"
            locked.mkdir()
            locked_stream = vault / "Темы" / "Видеоблог" / "Ролики"
            locked_stream.mkdir(parents=True)
            write_file(
                vault / "Темы" / "Видеоблог" / "README.md",
                "---\nstate: active\nstep: снять выпуск\narea: Контент\naliases:\n  - Видеоблог\n---\n",
            )
            os.chmod(locked, 0o000)
            os.chmod(locked_stream, 0o000)
            try:
                summary, insp = run_inspect(str(vault))
                self.assertEqual(summary["unreadable"]["count"], len(insp["unreadable"]))
                unreadable_paths = {u["path"] for u in insp["unreadable"]}
                self.assertIn("Темы/Закрытая", unreadable_paths)
                self.assertIn("Темы/Видеоблог/Ролики", unreadable_paths)

                chk = run_cli("check", str(vault))
                not_checked_names = {f["check"] for f in chk["not_checked"]}
                rule_paths = {f["path"] for f in chk["rule_drift"]}
                self.assertIn("unreadable folder `Темы/Закрытая`", not_checked_names)
                self.assertIn("unreadable folder `Темы/Видеоблог/Ролики`", not_checked_names)
                self.assertNotIn("Темы/Закрытая", rule_paths)
            finally:
                os.chmod(locked, 0o700)
                os.chmod(locked_stream, 0o700)

    def test_inspect_stdout_is_bounded_and_report_file_is_complete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "big"
            for i in range(60):
                write_file(root / f"d{i}" / "a.md", f"content {i}")
                write_file(root / f"d{i}" / "a (1).md", f"content {i}")
                write_file(root / f"d{i}" / f"~${i}.docx", f"lock {i}")
                os.symlink("/nonexistent/x", root / f"link{i}")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "inspect", str(root)],
                capture_output=True, text=True, check=True,
            )
            summary = json.loads(proc.stdout)
            self.assertLess(len(proc.stdout), 20000)
            self.assertEqual(summary["exact_duplicates"]["groups"], 60)
            self.assertEqual(len(summary["exact_duplicates"]["examples"]), 5)
            self.assertEqual(summary["junk_files"]["count"], 60)
            self.assertEqual(len(summary["junk_files"]["examples"]), 5)
            self.assertEqual(summary["junk_files"]["by_reason"], {"office_lock": 60})
            self.assertEqual(summary["roots"][0]["symlinks"]["count"], 60)
            self.assertEqual(len(summary["roots"][0]["top_level"]), 40)
            self.assertEqual(summary["roots"][0]["top_level_omitted"], 20)
            report_file = Path(summary["report_file"])
            self.addCleanup(lambda: report_file.parent.exists() and shutil.rmtree(report_file.parent))
            self.assertFalse(str(report_file).startswith(str(root.resolve())))
            full = json.loads(report_file.read_text(encoding="utf-8"))
            self.assertEqual(len(full["exact_duplicates"]), 60)
            self.assertEqual(len(full["junk_files"]), 60)
            self.assertEqual(len(full["roots"][0]["symlinks"]), 60)

    def test_inspect_out_option_and_refusal_inside_inspected_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "src"
            write_file(root / "a.md", "x")
            out = Path(tmp) / "reports" / "r.json"
            summary, data = run_inspect(str(root), out=out)
            self.assertEqual(summary["report_file"], str(out.resolve()))
            self.assertEqual(data["mode"], "inspect")

            before = sorted(p.name for p in root.rglob("*"))
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "inspect", str(root), "--out", str(root / "sub" / "r.json")],
                capture_output=True, text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("inside inspected folder", proc.stderr)
            self.assertEqual(sorted(p.name for p in root.rglob("*")), before)

    def test_child_obsidian_vault_home_note_and_memory_pointer_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "workspace"
            vault = parent / "x9vault"
            (parent / ".obsidian").mkdir(parents=True)
            write_file(
                parent / "AGENTS.md",
                "<!-- x9-personal-vault:start -->\n## Personal vault\n\n"
                "`x9vault/` is the personal vault. Read `x9vault/AGENTS.md`.\n"
                "<!-- x9-personal-vault:end -->\n",
            )
            write_file(parent / "Shared Vault" / "README.md", "# Shared\n")

            write_file(vault / "AGENTS.md", SAMPLE_AGENTS)
            write_file(vault / "Главная.md", "# Home\n")
            (vault / "Входящее").mkdir()
            (vault / "Темы").mkdir()
            (vault / "Архив").mkdir()
            (vault / "Система" / "Шаблоны").mkdir(parents=True)
            write_file(
                vault / "memory" / "USER.md",
                "- Timezone: `Europe/Belgrade`, repo `owner/repo`, schedule `Mon/Wed/Fri`.\n",
            )
            write_file(
                vault / "memory" / "MEMORY.md",
                "- Vault `x9vault/`, shared `Shared Vault/README.md`, home `Главная.md`.\n"
                "- Broken dir `Темы/Пропавшая` and broken note `Темы/Нет/README.md`.\n",
            )

            data = run_cli("check", str(vault))
            rule_issues = [(f["path"], f["issue"]) for f in data["rule_drift"]]

            # Parent .obsidian authorizes one root home note; non-path tokens and valid parent paths pass
            self.assertFalse(any(p == "Главная.md" for p, _ in rule_issues))
            self.assertFalse(any("Europe/Belgrade" in i or "owner/repo" in i or "Mon/Wed/Fri" in i for _, i in rule_issues))
            self.assertFalse(any("x9vault/" in i or "Shared Vault/README.md" in i for _, i in rule_issues))
            # Genuine stale pointers inside vault are still caught
            self.assertTrue(any(p == "memory/MEMORY.md" and "Темы/Пропавшая" in i for p, i in rule_issues))
            self.assertTrue(any(p == "memory/MEMORY.md" and "Темы/Нет/README.md" in i for p, i in rule_issues))

    def test_check_accepts_valid_links_yaml_and_non_utf8_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            write_file(vault / "AGENTS.md", SAMPLE_AGENTS)
            header = "---\nstate: later\narea: Быт\naliases:{}\n---\n"
            write_file(vault / "Темы" / "Мой дом" / "README.md", header.format("\n- Мой дом") + "Старое\n")
            write_file(vault / "Темы" / "Ремонт, кухня" / "README.md", header.format(' ["Ремонт, кухня"]'))
            write_file(vault / "Темы" / "С меткой" / "README.md", "\ufeff" + header.format(" [С меткой]"))
            write_file(vault / "Темы" / "Без шапки" / "README.md", "# Без шапки\n")
            old = vault / "Темы" / "Мой дом" / "Старое" / "README.md"
            old.parent.mkdir()
            old.write_bytes("Привет".encode("cp1251"))
            write_file(vault / "Система" / "Шаблоны" / "ролик.md", "---\n# Этапы: идея → готово\nstage: идея\n---\n")
            write_file(vault / "Темы" / "Видеоблог" / "Ролики" / "Первый" / "README.md",
                       "---\nstage: идея\naliases: [Первый]\n---\n")
            write_file(vault / "memory" / "USER.md", "Профиль\n")
            write_file(vault / "memory" / "MEMORY.md",
                       "[a](../Темы/Мой%20дом/README.md) [b](<Темы/Мой дом/README.md>) [c](USER.md) [d](../Темы/Нет/README.md)\n")
            drift = run_cli("check", tmp)["rule_drift"]
            paths = [d["path"] for d in drift]
            for name in ("Мой дом", "Ремонт, кухня", "С меткой", "Ролики/Первый"):
                self.assertFalse(any(name in p for p in paths), name)
            self.assertIn("Темы/Без шапки/README.md", paths)
            self.assertEqual([d["issue"] for d in drift if d["path"] == "memory/MEMORY.md"],
                             ["pointer target does not exist: `../Темы/Нет/README.md`"])


if __name__ == "__main__":
    unittest.main()
