#!/usr/bin/env python3
"""Tests for inspect_vault.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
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

            data = run_cli("inspect", str(root), "--max-read-mb", "1")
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


if __name__ == "__main__":
    unittest.main()
