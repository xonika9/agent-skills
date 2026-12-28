#!/usr/bin/env python3
"""Regression checks for the x9 OKF contract and its byte-preserving writers."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
INSERT = HERE / "insert_frontmatter.py"
VALIDATE = HERE / "validate_okf.py"
DEPENDENCIES = HERE / "check_dependencies.py"
BOM = b"\xef\xbb\xbf"


def run(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-B", *map(str, args)],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def expect(label: str, condition: bool, result=None):
    if not condition:
        detail = result.stdout + result.stderr if isinstance(result, subprocess.CompletedProcess) else repr(result)
        raise AssertionError(f"{label}\n{detail}")


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def doc(type_="Note", description="A test document", extra="", title='"Doc"', tags='["test", "okf"]'):
    lines = f'type: "{type_}"\ndescription: "{description}"\n'
    if title is not None:
        lines += f"title: {title}\n"
    if tags is not None:
        lines += f"tags: {tags}\n"
    return f"---\n{lines}{extra}---\n# Body\n"


def fails_with(root: Path, text: str, *args):
    result = run(VALIDATE, root, *args)
    return result.returncode != 0 and text in result.stdout, result


def scope_collision_checks():
    from unittest import mock
    import okf_rules

    root = Path("/synthetic-vault")
    scope = okf_rules.Scope(root, [], False, None)
    cases = [
        ("file names", [(str(root), [], ["Йога.md", "И\u0306ога.md"])],
         "Йога.md", "И\u0306ога.md"),
        ("parent directory names with different children", [
            (str(root), ["Йога", "И\u0306ога"], []),
            (str(root / "Йога"), [], ["first.md"]),
            (str(root / "И\u0306ога"), [], ["second.md"]),
        ], "Йога", "И\u0306ога"),
    ]
    for label, entries, first, second in cases:
        # Supply filesystem enumeration only: this volume aliases the two Unicode names.
        with mock.patch.object(okf_rules.os, "walk", return_value=entries), \
                mock.patch.object(Path, "is_symlink", return_value=False):
            try:
                okf_rules.markdown_files(scope)
            except SystemExit as exc:
                message = str(exc)
            else:
                raise AssertionError(f"{label}: Unicode-normalized collisions must stop enumeration")
        expect(f"{label}: failure identifies both original paths",
               "ambiguous Unicode-normalized path" in message and first in message and second in message)

    with mock.patch.object(okf_rules.os, "walk", return_value=[(str(root), [], ["И\u0306ога.md"])]), \
            mock.patch.object(Path, "is_symlink", return_value=False):
        files = okf_rules.markdown_files(scope)
    expect("one decomposed name keeps its physical path and normalized lookup",
           files == {"Йога.md": root / "И\u0306ога.md"}
           and okf_rules.resolve_named(files, ["Йога.md"], root) == ["Йога.md"])


def writer_checks():
    import insert_frontmatter

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp).resolve()
        first, second = temp / "first.md", temp / "second.md"
        first.write_bytes(b"one\n")
        second.write_bytes(b"two\n")
        try:
            insert_frontmatter.atomic_replace_many([("first.md", first, b"stale\n", b"new\n")])
            raise AssertionError("a file changed during the run must block the write")
        except SystemExit as exc:
            expect("a concurrent change blocks the write", "changed during the run" in str(exc) and first.read_bytes() == b"one\n")

        real_replace = insert_frontmatter.os.replace
        calls = []

        def failing_replace(source, target, **kwargs):
            calls.append(target)
            if len(calls) == 2:
                raise OSError("simulated failure")
            return real_replace(source, target, **kwargs)

        insert_frontmatter.os.replace = failing_replace
        try:
            insert_frontmatter.atomic_replace_many([
                ("first.md", first, b"one\n", b"new one\n"),
                ("second.md", second, b"two\n", b"new two\n"),
            ])
            raise AssertionError("a failed replacement must raise")
        except OSError:
            pass
        finally:
            insert_frontmatter.os.replace = real_replace
        expect(
            "a failed write rolls back files already replaced",
            first.read_bytes() == b"one\n" and second.read_bytes() == b"two\n"
            and sorted(path.name for path in temp.iterdir()) == ["first.md", "second.md"],
        )


def data_safety_checks():
    import argparse
    import insert_frontmatter as writer
    from unittest import mock

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp).resolve()
        a, b = temp / "a.md", temp / "b.md"
        a.write_bytes(b"old a")
        b.write_bytes(b"old b")
        replace = writer.os.replace
        calls = [0]

        def fail_after_user_edit(source, target, **kwargs):
            calls[0] += 1
            if calls[0] == 2:
                a.write_bytes(b"user data")
                raise OSError("controlled second replacement failure")
            return replace(source, target, **kwargs)

        with mock.patch.object(writer.os, "replace", side_effect=fail_after_user_edit):
            try:
                writer.atomic_replace_many([("a.md", a, b"old a", b"new a"), ("b.md", b, b"old b", b"new b")])
                raise AssertionError("the injected write failure must propagate")
            except OSError as exc:
                failure = str(exc)
        expect("rollback preserves an intervening user edit", a.read_bytes() == b"user data" and b.read_bytes() == b"old b")
        expect("rollback names the file it did not restore", "not restored" in failure and "a.md" in failure
               and "b.md" not in failure.split("not restored")[1])

        a.write_bytes(b"old a")
        os.utime(a, (1577880000, 1577880000))
        before = a.stat()
        writer.atomic_replace_many([("a.md", a, b"old a", b"new a")])
        after = a.stat()
        expect("a written file keeps its modified date", a.read_bytes() == b"new a" and after.st_mtime == before.st_mtime)
        if hasattr(before, "st_birthtime"):
            expect("a written file keeps its created date", after.st_birthtime == before.st_birthtime)

        a.write_bytes(b"old a")
        calls[0] = 0

        def edit_next(source, target, **kwargs):
            calls[0] += 1
            result = replace(source, target, **kwargs)
            if calls[0] == 1:
                b.write_bytes(b"user next document")
            return result

        with mock.patch.object(writer.os, "replace", side_effect=edit_next):
            try:
                writer.atomic_replace_many([("a.md", a, b"old a", b"new a"), ("b.md", b, b"old b", b"new b")])
            except OSError:
                pass
        expect("each replacement rechecks the next document", a.read_bytes() == b"old a" and b.read_bytes() == b"user next document")

        for linked in (True, False):
            root = temp / ("linked-root" if linked else "replaced-root")
            outside = temp / ("linked-outside" if linked else "replaced-outside")
            (root / "docs").mkdir(parents=True)
            outside.mkdir()
            before = b"# Original body\n"
            path = root / "docs" / "a.md"
            path.write_bytes(before)
            os.link(path, outside / "a.md")
            inventory = temp / "inventory.json"
            inventory.write_text(json.dumps({"version": 5, "files": writer.inventory({"docs/a.md": path})}))
            manifest = temp / "manifest.json"
            manifest.write_text(json.dumps({"docs/a.md": {"type": "Note", "title": "A", "description": "A document", "tags": ["test"]}}))
            verify = writer.verify_outputs

            def replace_parent(planned):
                verify(planned)
                (root / "docs").rename(root / "original-docs")
                if linked:
                    (root / "docs").symlink_to(outside, target_is_directory=True)
                else:
                    (root / "docs").mkdir()
                    os.link(root / "original-docs" / "a.md", root / "docs" / "a.md")

            args = argparse.Namespace(inventory=inventory, manifest=manifest, replace_existing=False, dry_run=False)
            with mock.patch.object(writer, "verify_outputs", side_effect=replace_parent):
                try:
                    writer.apply_manifest(args, {"docs/a.md": path}, root)
                except (OSError, SystemExit):
                    pass
            expect("parent replacement never changes the moved original or a file outside the root",
                   (root / "original-docs" / "a.md").read_bytes() == before and (outside / "a.md").read_bytes() == before)

        if sys.platform == "darwin":
            a.write_bytes(b"old a")
            b.write_bytes(b"old b")
            attribute = "com.apple.metadata:kMDItemComment"
            subprocess.run(["xattr", "-w", attribute, "original metadata", str(a)], check=True)
            import pwd
            username = pwd.getpwuid(os.getuid()).pw_name
            subprocess.run(["chmod", "+a", f"{username} allow read", str(a)], check=True)
            writer.atomic_replace_many([("a.md", a, b"old a", b"new a")])
            value = subprocess.run(["xattr", "-p", attribute, str(a)], capture_output=True, text=True, check=True)
            expect("a successful replacement preserves Finder metadata", value.stdout.strip() == "original metadata")
            acl = subprocess.run(["ls", "-le", str(a)], capture_output=True, text=True, check=True)
            expect("a successful replacement preserves an extended ACL", "allow read" in acl.stdout)
            a.write_bytes(b"old a")
            calls[0] = 0

            def fail_second(source, target, **kwargs):
                calls[0] += 1
                if calls[0] == 2:
                    raise OSError("controlled second replacement failure")
                return replace(source, target, **kwargs)

            with mock.patch.object(writer.os, "replace", side_effect=fail_second):
                try:
                    writer.atomic_replace_many([("a.md", a, b"old a", b"new a"), ("b.md", b, b"old b", b"new b")])
                except OSError:
                    pass
            value = subprocess.run(["xattr", "-p", attribute, str(a)], capture_output=True, text=True, check=True)
            expect("rollback restores original bytes and Finder metadata", a.read_bytes() == b"old a" and value.stdout.strip() == "original metadata")

        scoped = temp / "explicit-excluded"
        write(scoped / "docs" / "skip" / "private.md", "# Private\n")
        (scoped / ".x9-okf.json").write_text('{"include": ["docs/skip"], "exclude": ["skip"]}')
        listed = run(VALIDATE, scoped, "--missing")
        expect("an explicit include does not bypass a name exclusion", listed.returncode == 0 and listed.stdout.strip() == "", listed)


def migration_checks():
    from unittest import mock
    import argparse
    import insert_frontmatter as writer
    import okf_rules

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        root, snapshot, manifest = temp / "docs", temp / "snapshot.json", temp / "manifest.json"
        note = root / "a.md"
        write(note, doc(title="Mine # important", tags=None))
        write(root / "date.md", doc(title="2026-04-01"))
        write(snapshot, "owned")
        link = temp / "snapshot-link"
        link.symlink_to(temp / "missing")
        for target in (link, root / "inside.json"):
            result = run(INSERT, root, "--inventory-out", target)
            expect("inventory rejects symlinks and internal output", result.returncode and not target.exists(), result)
        for extra in ([], ["--dry-run"]):
            result = run(INSERT, root, "--inventory-out", snapshot, *extra)
            expect("existing inventory preserved", result.returncode and snapshot.read_text() == "owned", result)
        snapshot.unlink()
        result = run(INSERT, root, "--inventory-out", snapshot, "--dry-run")
        expect("dry run refuses inventory creation", result.returncode and not snapshot.exists(), result)
        made = run(INSERT, root, "--inventory-out", snapshot)
        expect("snapshot created", made.returncode == 0, made)
        write(manifest, json.dumps({"a.md": {"title": "Mine", "tags": ["news"]}}))
        command = [INSERT, root, "--manifest", manifest, "--inventory", snapshot]
        bad = temp / "future.json"
        write(bad, json.dumps({**json.loads(snapshot.read_text()), "version": 999}))
        for program in ([VALIDATE, root], [INSERT, root, "--manifest", manifest], [INSERT, root, "--remove-retired"]):
            result = run(*program, "--inventory", bad)
            expect("inventory readers agree on version", result.returncode and "unsupported inventory" in result.stderr, result)
        write(manifest, json.dumps({"a.md": {}, "./a.md": {}}))
        repeated = run(*command)
        expect("duplicate aliases rejected", repeated.returncode and "twice" in repeated.stderr, repeated)
        write(manifest, json.dumps({"date.md": {"tags": ["test"]}}))
        result = run(*command)
        expect("unproposed date stays invalid", result.returncode and "unquoted date" in result.stderr, result)
        write(manifest, json.dumps({"a.md": {"title": "New", "tags": ["news"]}}))
        result = run(*command, "--replace-existing")
        expect("commented replacement refused", result.returncode and "comment" in result.stderr and "# important" in note.read_text(), result)
        write(manifest, json.dumps({"date.md": {"title": "2026-04-01"}, "a.md": {"title": "Mine", "tags": ["news"]}}))
        dry = run(*command, "--dry-run")
        expect("date type change visible", not dry.returncode and "date -> string" in dry.stdout, dry)
        result = run(*command)
        expect("untouched lines survive and date is quoted", not result.returncode
               and "title: Mine # important\n" in note.read_text()
               and 'title: "2026-04-01"' in (root / "date.md").read_text(), result)

        for flag in ("--tags", "--missing"):
            with mock.patch.dict(os.environ, PATH=""):
                result = run(VALIDATE, root, flag)
            expect(f"{flag} fails without Ruby", result.returncode and "Ruby with Psych" in result.stderr, result)
        with mock.patch("okf_yaml.subprocess.run", return_value=subprocess.CompletedProcess([], 1, "[]", "cannot load psych")):
            try:
                okf_rules.parse_headers(["type: Note"])
            except SystemExit as error:
                expect("Psych load failure reported", "cannot load psych" in str(error))
            else:
                raise AssertionError("Psych failure must stop the batch")

        files = {f"n{i}.md": root / f"n{i}.md" for i in range(30)}
        write(manifest, json.dumps({name: {} for name in files}))
        args = argparse.Namespace(inventory=snapshot, manifest=manifest)
        with mock.patch.object(okf_rules, "rel_key", wraps=okf_rules.rel_key) as key, mock.patch.object(writer, "rewrite"):
            writer.apply_manifest(args, files, root)
            expect("manifest indexing scales linearly", key.call_count <= 3 * len(files), key.call_count)

        clean = temp / "clean"
        write(clean / ".x9-okf.json", '{"keep_fields":["Status"]}')
        write(clean / "broken.md", "---\ntitle: x: y\n---\n")
        for name in ("a.md", "b.md"):
            write(clean / name, doc(extra="status: draft\nresource: file\ngenerated: x\n"))
        inv = temp / "clean.json"
        run(INSERT, clean, "--inventory-out", inv)
        separate = temp / "separate"
        write(separate / "a.md", (clean / "a.md").read_text())
        result = run(INSERT, separate, "--remove-retired", "--inventory", inv)
        expect("an identical document in another root is outside the preview", result.returncode
               and "different root" in result.stderr and "generated:" in (separate / "a.md").read_text(), result)
        command = [INSERT, clean, "--remove-retired", "--inventory", inv]
        dry = run(*command, "--dry-run")
        expect("invalid unrelated file skipped", not dry.returncode and "skipped: broken.md" in dry.stdout, dry)
        protected = run(INSERT, clean, "--remove-fields", "status")
        expect("explicit removal respects keep_fields", protected.returncode and "keep_fields" in protected.stderr, protected)
        b = clean / "b.md"
        write(b, doc(extra="timestamp: later\n"))
        result = run(*command)
        expect("stale removal stops batch", result.returncode and "changed since" in result.stderr
               and "resource:" in (clean / "a.md").read_text(), result)
        result = run(*command, "--paths", "a.md")
        expect("named cleanup removes only retired, unprotected fields", not result.returncode
               and (clean / "a.md").read_text() == doc(extra="status: draft\n")
               and "timestamp: later" in b.read_text(), result)
        result = run(INSERT, clean, "--remove-fields", "timestamp", "--paths", "b.md", "--inventory", inv)
        expect("custom removal respects inventory", result.returncode and "timestamp: later" in b.read_text(), result)
        result = run(INSERT, clean, "--remove-retired")
        expect("broad cleanup skips invalid YAML and writes valid files", not result.returncode
               and "skipped: broken.md" in result.stdout and b.read_text() == doc(), result)


def main():
    migration_checks()
    deps = run(DEPENDENCIES)
    expect("dependency check passes on this machine", deps.returncode == 0 and "PASS: Ruby Psych" in deps.stdout, deps)

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)

        # Field contract.
        fields = temp / "fields"
        write(fields / "minimal.md", doc())
        write(fields / "full.md", doc(description="Full", title='"Full"', tags='["health", "video-ideas"]'))
        write(fields / "extra.md", doc(description="Extra", extra="state: active\ncreated: 2024-01-05\nwhen: 2024-01-05 10:00:00\ngenerated: { by: \"human:x\", at: \"2026-01-01T00:00:00Z\" }\n"))
        ok = run(VALIDATE, fields)
        expect("four required fields suffice; unknown fields and dates are accepted", ok.returncode == 0 and "problems: 0" in ok.stdout, ok)

        cases = {
            "no-description.md": ('---\ntype: "Note"\n---\n# Body\n', "missing description"),
            "no-type.md": ('---\ndescription: "No type"\n---\n# Body\n', "missing type"),
            "no-header.md": ("# Body\n", "no frontmatter"),
            "russian-tags.md": (doc(description="Ru", tags="[здоровье]"), "English kebab-case"),
            "many-tags.md": (doc(description="Many", tags="[a, b, c, d, e, f]"), "at most 5"),
            "empty-title.md": (doc(description="Empty", title='""'), "title must be a non-empty string"),
            "duplicate.md": ('---\ntype: Note\ntype: Other\ndescription: "Dup"\n---\n', "duplicate key"),
            "multiline.md": ('---\ntype: Note\ndescription: |\n  one\n  two\n---\n', "one line"),
            "no-title.md": (doc(description="No title", title=None), "missing title"),
            "no-tags.md": (doc(description="No tags", tags=None), "missing tags"),
        }
        for name, (text, message) in cases.items():
            case_root = temp / "case" / name.replace(".md", "")
            write(case_root / name, text)
            failed, result = fails_with(case_root, message)
            expect(f"validator rejects {name}", failed, result)

        flow = temp / "flow"
        write(flow / "colon.md", doc(extra="generated: { by: human:sample, at: 2026-01-01T00:00:00Z }\n"))
        flow_result = run(VALIDATE, flow)
        expect(
            "an unreadable flow value is reported, never a traceback",
            "Traceback" not in flow_result.stderr
            and (flow_result.returncode == 0 or "quote that value" in flow_result.stdout),
            flow_result,
        )

        same = temp / "same"
        write(same / "a.md", doc(description="Same"))
        write(same / "b.md", doc(description="Same"))
        same_result = run(VALIDATE, same)
        expect("a repeated description is a warning", same_result.returncode == 0 and "WARN" in same_result.stdout, same_result)

        reserved = temp / "reserved"
        write(reserved / "index.md", '---\nokf_version: "0.2"\n---\n# Sections\n')
        write(reserved / "topic" / "log.md", "# Log\n\n## 2026-07-29\n- Current.\n\n## 2026-07-28\n- Started.\n")
        write(reserved / "topic" / "note.md", doc())
        expect("index and log files follow their own rules", run(VALIDATE, reserved).returncode == 0)
        write(reserved / "topic" / "index.md", '---\ntype: Index\n---\n# Notes\n')
        failed, result = fails_with(reserved, "nested index.md")
        expect("a nested index.md must not have frontmatter", failed, result)
        (reserved / "topic" / "index.md").unlink()
        write(reserved / "index.md", "---\nokf_version: 0.2\n---\n# Sections\n")
        failed, result = fails_with(reserved, "quoted string")
        expect("an unquoted okf_version is explained", failed, result)
        write(reserved / "index.md", "# Sections\n")
        write(reserved / "topic" / "log.md", "---\ntype: Log\n---\n## 2026-07-28\n\n## 2026-07-29\n")
        failed, result = fails_with(reserved, "must not have frontmatter")
        expect("log.md frontmatter is rejected", failed and "newest first" in result.stdout, result)

        # Scope.
        scope = temp / "scope"
        write(scope / "AGENTS.md", "# Instructions\n")
        write(scope / "CLAUDE.md", "@AGENTS.md\n")
        write(scope / "README.md", "# Readme\n")
        write(scope / "Входящее" / "idea.md", "# Idea\n")
        write(scope / "Система" / "Шаблоны" / "Тема.md", "# Template\n")
        write(scope / "Система" / "Правила.md", "# Rules\n")
        write(scope / ".obsidian" / "hidden.md", "# Hidden\n")
        write(scope / "raw" / "dump.md", "# Raw\n")
        nfd_dir = unicodedata.normalize("NFD", "Архив")
        write(scope / nfd_dir / "old.md", "# Old\n")
        outside = temp / "outside"
        write(outside / "external.md", "# External\n")
        (scope / "Диск").symlink_to(outside, target_is_directory=True)
        (scope / "linked.md").symlink_to(outside / "external.md")
        listed = run(VALIDATE, scope, "--missing").stdout.split()
        expect(
            "defaults skip instruction files, README, hidden, raw, and links",
            "Система/Правила.md" in listed
            and "Входящее/idea.md" in listed
            and not any(item in listed for item in ("AGENTS.md", "CLAUDE.md", "README.md", "linked.md"))
            and not any(item.startswith((".obsidian", "raw/", "Диск/")) for item in listed),
            listed,
        )
        (scope / ".x9-okf.json").write_text(
            json.dumps({"exclude": ["входящее", "Система/Шаблоны", "Архив"], "include_readme": True}, ensure_ascii=False),
            encoding="utf-8",
        )
        listed = run(VALIDATE, scope, "--missing").stdout.split()
        expect(
            "policy file adds exclusions by name or path, ignoring case and Unicode form",
            "README.md" in listed
            and "Система/Правила.md" in listed
            and not any("Входящее" in item or "Шаблоны" in item or "old.md" in item for item in listed),
            listed,
        )
        (scope / ".x9-okf.json").write_text('{"exclude": "raw"}', encoding="utf-8")
        bad_policy = run(VALIDATE, scope)
        expect("a malformed policy is refused clearly", bad_policy.returncode != 0 and "must be a list" in bad_policy.stderr, bad_policy)
        (scope / ".x9-okf.json").unlink()

        # Adoption through inventory and manifest.
        root = temp / "docs"
        body = b"# Body\r\n\r\nKeep bytes.\r\n"
        (root).mkdir()
        (root / "plain.md").write_bytes(BOM + body)
        os.chmod(root / "plain.md", 0o640)
        custom_body = "# Custom\r".encode("utf-8")
        (root / "custom.md").write_bytes(
            "---\rcustom: |\r  before\r  ---\r  after\rвладелец: Алекс\rtitle: Old title # mine\rtags: [здоровье, спорт]\r---\r".encode("utf-8")
            + custom_body
        )
        write(root / "kept.md", '---\ntype: Note\ntitle: Mine\ndescription: "Mine"\ntags: [mine]\n---\n# Kept\n')
        nfd_name = unicodedata.normalize("NFD", "Йога.md")
        write(root / nfd_name, "# Yoga\n")
        write(root / "Входящее" / "idea.md", "# Idea\n")
        (root / ".x9-okf.json").write_text('{"exclude": ["Входящее"]}', encoding="utf-8")
        inventory_path = temp / "inventory.json"
        made = run(INSERT, root, "--inventory-out", inventory_path)
        expect("inventory written", made.returncode == 0 and inventory_path.exists(), made)

        manifest = temp / "manifest.json"
        manifest.write_text(json.dumps({
            "plain.md": {"type": "Note", "description": "Plain document", "title": "Plain", "tags": ["plain"], "confidence": "high"},
            "custom.md": {"type": "Note", "description": "Custom document", "title": "New title", "tags": ["health", "sport"]},
            "kept.md": {"type": "Note", "description": "Mine", "title": "Other", "tags": ["mine"]},
            unicodedata.normalize("NFC", "Йога.md"): {"type": "Note", "description": "Yoga", "title": "Йога", "tags": ["yoga"]},
        }, ensure_ascii=False), encoding="utf-8")
        before = {path: path.read_bytes() for path in root.rglob("*.md")}
        dry = run(INSERT, root, "--manifest", manifest, "--inventory", inventory_path, "--dry-run")
        expect(
            "dry run reports replacements and writes nothing",
            dry.returncode == 0
            and 'replaced: custom.md tags: ["здоровье", "спорт"] -> ["health", "sport"]' in dry.stdout
            and "kept existing: custom.md title" in dry.stdout
            and "kept existing: kept.md title" in dry.stdout
            and all(path.read_bytes() == data for path, data in before.items()),
            dry,
        )
        applied = run(INSERT, root, "--manifest", manifest, "--inventory", inventory_path)
        expect("manifest applied", applied.returncode == 0, applied)
        plain = (root / "plain.md").read_bytes()
        expect("BOM and CRLF body preserved", plain.startswith(BOM + b"---\r\n") and plain.endswith(body), plain)
        expect("file mode preserved", (root / "plain.md").stat().st_mode & 0o777 == 0o640)
        custom = (root / "custom.md").read_bytes()
        expect(
            "unknown fields stay byte-identical, CR endings kept, invalid tags replaced, valid title kept",
            custom.endswith(b"---\r" + custom_body)
            and "владелец: Алекс\r".encode("utf-8") in custom
            and b"  ---\r" in custom
            and b"\n" not in custom
            and b'tags: ["health", "sport"]' in custom
            and b'title: Old title # mine\r' in custom,
            custom,
        )
        expect("an unchanged valid header is left alone", (root / "kept.md").read_bytes() == before[root / "kept.md"])
        expect("a manifest key in another Unicode form reaches the file", b'description: "Yoga"' in (root / nfd_name).read_bytes())
        checked = run(VALIDATE, root, "--inventory", inventory_path)
        expect("adopted folder passes and bodies match the inventory", checked.returncode == 0, checked)

        replace_inventory = temp / "replace-inventory.json"
        run(INSERT, root, "--inventory-out", replace_inventory)
        manifest.write_text(json.dumps({"kept.md": {"type": "Note", "description": "Mine", "title": "Other", "tags": ["mine"]}}), encoding="utf-8")
        replaced = run(INSERT, root, "--manifest", manifest, "--inventory", replace_inventory, "--replace-existing")
        expect(
            "--replace-existing replaces valid values and names the old one",
            replaced.returncode == 0
            and 'replaced: kept.md title: "Mine" -> "Other"' in replaced.stdout
            and b'title: "Other"' in (root / "kept.md").read_bytes(),
            replaced,
        )

        refusals = {
            "extra field": ({"plain.md": {"type": "Note", "description": "x", "generated": {"by": "human:x"}}}, "may set only"),
            "out of scope": ({"Входящее/idea.md": {"type": "Note", "description": "x"}}, "not an OKF document in scope"),
            "bad value": ({"plain.md": {"type": "Note", "description": "x", "tags": ["Здоровье"]}}, "English kebab-case"),
        }
        fresh_inventory = temp / "fresh-inventory.json"
        run(INSERT, root, "--inventory-out", fresh_inventory)
        for label, (entries, message) in refusals.items():
            manifest.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
            result = run(INSERT, root, "--manifest", manifest, "--inventory", fresh_inventory)
            expect(f"manifest refused: {label}", result.returncode != 0 and message in result.stderr, result)

        atomic = temp / "atomic"
        write(atomic / "a.md", "# A\n")
        write(atomic / "b.md", "# B\n")
        atomic_inventory = temp / "atomic-inventory.json"
        run(INSERT, atomic, "--inventory-out", atomic_inventory)
        write(atomic / "b.md", "# B edited\n")
        manifest.write_text(json.dumps({
            "a.md": {"type": "Note", "description": "A", "title": "T", "tags": ["test"]},
            "b.md": {"type": "Note", "description": "B", "title": "T", "tags": ["test"]},
        }), encoding="utf-8")
        drift = run(INSERT, atomic, "--manifest", manifest, "--inventory", atomic_inventory)
        expect(
            "an edit after the inventory blocks the whole batch",
            drift.returncode != 0
            and "changed since the inventory" in drift.stderr
            and (atomic / "a.md").read_text(encoding="utf-8") == "# A\n",
            drift,
        )

        # Removing retired fields.
        retired = temp / "retired"
        write(retired / "a.md", '---\ntype: Note\ngenerated:\n  by: "human:x"\n  at: 2026-01-01T00:00:00Z\ndescription: "A"\ntimestamp: 2026-01-01T00:00:00Z\nstate: active\n---\n# A\n')
        write(retired / "b.md", "---\ngenerated: {by: \"human:x\", at: \"2026-01-01T00:00:00Z\"}\n---\n# B\n")
        write(retired / "c.md", '---\ntype: Note\ndescription: "C"\ntimestamp: 2026-01-01T00:00:00Z\n---\n# C\n')
        protected = run(INSERT, retired, "--remove-fields", "description")
        expect("required fields cannot be removed", protected.returncode != 0 and "cannot be removed" in protected.stderr, protected)
        limited = run(INSERT, retired, "--remove-fields", "timestamp", "--paths", "c.md")
        expect(
            "--paths limits removal",
            limited.returncode == 0
            and "timestamp" not in (retired / "c.md").read_text(encoding="utf-8")
            and "timestamp" in (retired / "a.md").read_text(encoding="utf-8"),
            limited,
        )
        removed = run(INSERT, retired, "--remove-fields", "generated", "timestamp")
        expect(
            "retired fields removed, other fields and bodies kept, empty header dropped",
            removed.returncode == 0
            and (retired / "a.md").read_text(encoding="utf-8") == '---\ntype: Note\ndescription: "A"\nstate: active\n---\n# A\n'
            and (retired / "b.md").read_text(encoding="utf-8") == "# B\n",
            removed,
        )

        # Headers that cannot be cut by lines are refused, never mangled.
        unsafe = temp / "unsafe"
        write(unsafe / "flow.md", '---\n{type: Note, description: "D", foo: z}\n---\n# Flow\n')
        write(unsafe / "sep.md", '---\ntype: Note\ndescription: "a\u2028b"\nstate: x\n# one\n# two\n---\n# Sep\n')
        unsafe_before = {path: path.read_bytes() for path in unsafe.iterdir()}
        for name, message in (("flow.md", "{ } style"), ("sep.md", "would not match")):
            refused = run(INSERT, unsafe, "--remove-fields", "foo", "state", "--paths", name)
            expect(
                f"an unsafe header is refused unchanged: {name}",
                refused.returncode != 0
                and message in refused.stderr
                and all(path.read_bytes() == data for path, data in unsafe_before.items()),
                refused,
            )

        comments = temp / "comments"
        write(comments / "c.md", "---\n# lead comment\ntype: Note\ngenerated:\n  by: x\n# about state below\nstate: x\ndescription: \"C\"\ntimestamp: 1\n# tail comment\n---\n# C\n")
        dry = run(INSERT, comments, "--remove-fields", "generated", "timestamp", "--dry-run")
        expect("removal dry run writes nothing", dry.returncode == 0 and "would change: c.md" in dry.stdout and "generated" in (comments / "c.md").read_text(encoding="utf-8"), dry)
        cleaned = run(INSERT, comments, "--remove-fields", "generated", "timestamp")
        expect(
            "comments around removed fields stay",
            cleaned.returncode == 0
            and (comments / "c.md").read_text(encoding="utf-8")
            == "---\n# lead comment\ntype: Note\n# about state below\nstate: x\ndescription: \"C\"\n# tail comment\n---\n# C\n",
            cleaned,
        )

        mixed = temp / "mixed"
        (mixed).mkdir()
        (mixed / "m.md").write_bytes(b"---\r\nstate: active\r\n---\r\n# Body\n\nLF body.\n")
        mixed_inventory = temp / "mixed-inventory.json"
        run(INSERT, mixed, "--inventory-out", mixed_inventory)
        manifest.write_text(json.dumps({"m.md": {"type": "Note", "description": "Mixed", "title": "T", "tags": ["test"]}}), encoding="utf-8")
        mixed_apply = run(INSERT, mixed, "--manifest", manifest, "--inventory", mixed_inventory)
        mixed_bytes = (mixed / "m.md").read_bytes()
        expect(
            "header line endings come from the header, body bytes stay",
            mixed_apply.returncode == 0
            and b"state: active\r\n" in mixed_bytes
            and b'description: "Mixed"\r\n' in mixed_bytes
            and mixed_bytes.endswith(b"---\r\n# Body\n\nLF body.\n"),
            mixed_apply,
        )

        manifest.write_text(json.dumps([
            {"path": "m.md", "type": "Note", "description": "One"},
            {"path": "m.md", "type": "Note", "description": "Two"},
        ]), encoding="utf-8")
        repeated = run(INSERT, mixed, "--manifest", manifest, "--inventory", mixed_inventory)
        expect("a repeated manifest path is refused", repeated.returncode != 0 and "twice" in repeated.stderr, repeated)

        for label, text, message in (
            ("duplicate tags", doc(description="Dup tags", tags="[health, health]"), "unique"),
            ("boolean tag", doc(description="Bool tag", tags="[on, health]"), "true or false"),
        ):
            tag_root = temp / "tag" / label.replace(" ", "-")
            write(tag_root / "t.md", text)
            failed, result = fails_with(tag_root, message)
            expect(f"validator rejects {label}", failed, result)

        oddities = temp / "oddities"
        write(oddities / "symbol.md", doc(description="Symbol", extra="alias: :foo\n"))
        write(oddities / "agents.md", "# lower-case instructions\n")
        write(oddities / "readme.md", "# lower-case readme\n")
        odd = run(VALIDATE, oddities)
        expect("symbols are readable and instruction names ignore case", odd.returncode == 0 and "checked: 1 documents" in odd.stdout, odd)
        write(oddities / "empty.md", "---\n---\n# Empty\n")
        odd_inventory = temp / "odd-inventory.json"
        run(INSERT, oddities, "--inventory-out", odd_inventory)
        manifest.write_text(json.dumps({"empty.md": {"type": "Note", "description": "Empty header", "title": "T", "tags": ["test"]}}), encoding="utf-8")
        empty_apply = run(INSERT, oddities, "--manifest", manifest, "--inventory", odd_inventory)
        expect("an empty header can be filled", empty_apply.returncode == 0 and b'type: "Note"' in (oddities / "empty.md").read_bytes(), empty_apply)

        linked_policy = temp / "linked-policy"
        write(linked_policy / "a.md", doc())
        write(temp / "policy-target.json", '{"exclude": ["Private"]}')
        (linked_policy / ".x9-okf.json").symlink_to(temp / "policy-target.json")
        linked = run(VALIDATE, linked_policy)
        expect("a linked policy file is refused", linked.returncode != 0 and "not a link" in linked.stderr, linked)

        included = temp / "included"
        write(included / "docs" / "a.md", "# A\n")
        write(included / "docs" / "deep" / "b.md", "# B\n")
        write(included / "src" / "c.md", "# C\n")
        write(included / "top.md", "# Top\n")
        write(included / ".claude" / "shared" / "refs" / "r.md", "# R\n")
        write(included / ".claude" / "other" / "o.md", "# O\n")
        (included / ".x9-okf.json").write_text('{"include": ["docs", ".claude/shared/refs"], "exclude": ["deep"]}', encoding="utf-8")
        listed = run(VALIDATE, included, "--missing").stdout.split()
        expect(
            "include limits scope to listed folders, reaches a named hidden folder, and exclude still applies",
            listed == [".claude/shared/refs/r.md", "docs/a.md"],
            listed,
        )

        included_readme = temp / "included-readme"
        write(included_readme / "README.md", doc(description="Root readme"))
        write(included_readme / "other.md", "# Unrelated root file\n")
        write(included_readme / "docs" / "a.md", doc(description="Docs note"))
        write(included_readme / "docs" / "README.md", doc(description="Docs readme"))
        write(included_readme / "src" / "README.md", "# Excluded subtree readme\n")
        (included_readme / ".x9-okf.json").write_text(
            '{"include": ["docs"], "include_readme": true}',
            encoding="utf-8",
        )
        full_readme = run(VALIDATE, included_readme)
        expect(
            "include + include_readme checks docs/*.md and root README.md while skipping other root files and non-included subtrees",
            full_readme.returncode == 0
            and "README.md included" in full_readme.stdout
            and "checked: 3 documents" in full_readme.stdout
            and "problems: 0" in full_readme.stdout,
            full_readme,
        )
        only_readme = run(VALIDATE, included_readme, "--paths", "README.md")
        expect(
            "include + include_readme allows --paths README.md",
            only_readme.returncode == 0
            and "checked: 1 documents" in only_readme.stdout
            and "problems: 0" in only_readme.stdout,
            only_readme,
        )
        write(included_readme / "README.md", "# Missing frontmatter\n")
        missing_with_readme = run(VALIDATE, included_readme, "--missing").stdout.split()
        expect(
            "root README.md is discovered when missing frontmatter under include + include_readme",
            missing_with_readme == ["README.md"],
            missing_with_readme,
        )
        (included_readme / ".x9-okf.json").write_text(
            '{"include": ["docs"], "exclude": ["README.md"], "include_readme": true}',
            encoding="utf-8",
        )
        excluded_readme = run(VALIDATE, included_readme)
        expect(
            "explicit exclude still excludes README.md even when include_readme is true",
            excluded_readme.returncode == 0
            and "checked: 1 documents" in excluded_readme.stdout
            and "problems: 0" in excluded_readme.stdout,
            excluded_readme,
        )

        files_out = temp / "files-out"
        write(files_out / "docs" / "a" / "PLAN.md", "# Plan\n")
        write(files_out / "docs" / "spec.md", "# Spec\n")
        write(files_out / "docs" / "keep.md", "# Keep\n")
        (files_out / ".x9-okf.json").write_text('{"exclude": ["plan.md", "docs/spec.md"]}', encoding="utf-8")
        listed = run(VALIDATE, files_out, "--missing").stdout.split()
        expect("exclude also removes files by name or by path", listed == ["docs/keep.md"], listed)

        anchored = temp / "anchored"
        write(anchored / "Архив" / "top.md", "# Top\n")
        write(anchored / "a" / "Архив" / "nested.md", "# Nested\n")
        (anchored / ".x9-okf.json").write_text('{"exclude": ["Архив/"]}', encoding="utf-8")
        listed = run(VALIDATE, anchored, "--missing").stdout.split()
        expect("an entry with / is a path from the root", listed == ["a/Архив/nested.md"], listed)

        broken = run(INSERT, root, "--inventory-out", temp / "no-such-dir" / "inventory.json")
        expect("an unwritable inventory path is explained", broken.returncode != 0 and "Traceback" not in broken.stderr and "cannot write inventory" in broken.stderr, broken)
        (temp / "bad-inventory.json").write_text('{"version": 5, "files": []}', encoding="utf-8")
        bad = run(INSERT, root, "--manifest", manifest, "--inventory", temp / "bad-inventory.json")
        bad_validate = run(VALIDATE, root, "--inventory", temp / "bad-inventory.json")
        expect(
            "a malformed inventory is explained",
            "Traceback" not in bad.stderr + bad_validate.stderr
            and "unsupported inventory" in bad.stderr
            and "unsupported inventory" in bad_validate.stderr,
            bad,
        )

        single = temp / "single"
        write(single / "new.md", doc(description="New"))
        write(single / "other.md", "# No header\n")
        one = run(VALIDATE, single, "--paths", "new.md")
        expect("--paths checks only the named document", one.returncode == 0 and "checked: 1 documents" in one.stdout, one)
        absolute = run(VALIDATE, single, "--paths", single / "new.md")
        expect("--paths accepts an absolute path inside the root", absolute.returncode == 0 and "checked: 1 documents" in absolute.stdout, absolute)
        dotdot_inside = run(VALIDATE, single, "--paths", str(single / "sub" / ".." / "new.md"))
        expect("--paths normalizes an in-root absolute path with ..", dotdot_inside.returncode == 0 and "checked: 1 documents" in dotdot_inside.stdout, dotdot_inside)
        outside_doc = temp / "outside-paths" / "external.md"
        write(outside_doc, doc(description="Outside"))
        outside_res = run(VALIDATE, single, "--paths", outside_doc)
        expect(
            "--paths still rejects an absolute path outside the root",
            outside_res.returncode != 0 and "not an OKF document in scope" in outside_res.stderr,
            outside_res,
        )
        file_as_root = run(VALIDATE, single / "new.md")
        expect(
            "passing an existing file as root explains <root-dir> --paths <file>",
            file_as_root.returncode != 0
            and "root directory" in file_as_root.stderr
            and "<root-dir> --paths <file>" in file_as_root.stderr,
            file_as_root,
        )
        # Unicode alias in the root prefix, and an unresolved root via okf_rules directly.
        import okf_rules
        nfd_dir_root = temp / unicodedata.normalize("NFD", "ПапкаЙога")
        write(nfd_dir_root / "note.md", doc(description="Yoga note"))
        nfc_dir = temp / unicodedata.normalize("NFC", "ПапкаЙога")
        nfc_abs = str(nfc_dir / "note.md")
        unicode_aliases = nfc_dir.exists()
        expect("macOS volumes treat NFC and NFD names as one path", unicode_aliases or sys.platform != "darwin")
        nfd_res = run(VALIDATE, nfd_dir_root, "--paths", nfc_abs)
        if unicode_aliases:
            expect("--paths normalizes Unicode-equivalent absolute root prefix", nfd_res.returncode == 0 and "checked: 1 documents" in nfd_res.stdout, nfd_res)
        else:
            distinct_unicode_path_checks(temp, nfd_dir_root, nfc_abs, nfd_res)
        expect(
            "root_relative normalizes resolved path against unresolved root",
            okf_rules.root_relative(single, str((single / "new.md").resolve())) == "new.md",
        )
        new_inventory = temp / "single-inventory.json"
        run(INSERT, single, "--inventory-out", new_inventory)
        write(single / "later.md", doc(description="Later"))
        later = run(VALIDATE, single, "--paths", "new.md", "later.md", "--inventory", new_inventory)
        expect("a document created after the inventory is a warning", later.returncode == 0 and "new since the inventory" in later.stdout, later)

    writer_checks()
    data_safety_checks()
    scope_collision_checks()
    v03_and_hardening_checks()
    print("PASS: x9 OKF contract, scope, adoption, and cleanup scenarios")


def distinct_unicode_path_checks(temp: Path, nfd_root: Path, nfc_abs: str, missing_sibling):
    """Linux: NFC and NFD spellings are different entries, so --paths must not swap one for the other."""
    refused = "not an OKF document in scope"
    expect("a missing NFC sibling of the NFD root is refused", missing_sibling.returncode != 0 and refused in missing_sibling.stderr, missing_sibling)
    write(Path(nfc_abs), doc(description="Another vault"))
    sibling = run(VALIDATE, nfd_root, "--paths", nfc_abs)
    expect("an existing NFC sibling of the NFD root is refused", sibling.returncode != 0 and refused in sibling.stderr, sibling)

    nfc_name = unicodedata.normalize("NFC", "Йога.md")
    vault = temp / "distinct-names"
    scoped = vault / unicodedata.normalize("NFD", "Йога.md")
    write(scoped, doc(description="Scoped note", extra='status: "stable"\n'))
    before = scoped.read_bytes()
    only_variant = run(VALIDATE, vault, "--paths", nfc_name)
    expect("an NFC name still finds the only NFD document", only_variant.returncode == 0 and "checked: 1 documents" in only_variant.stdout, only_variant)

    elsewhere = temp / "distinct-cwd"
    write(elsewhere / nfc_name, "# Unrelated\n")
    from_cwd = run(VALIDATE, vault, "--paths", nfc_name, cwd=elsewhere)
    expect("a file in the current folder does not select its variant in the root", from_cwd.returncode != 0 and refused in from_cwd.stderr, from_cwd)

    (vault / nfc_name).symlink_to(elsewhere / nfc_name)
    linked = run(VALIDATE, vault, "--paths", nfc_name)
    expect("a skipped link does not select its variant", linked.returncode != 0 and refused in linked.stderr, linked)
    removal = run(INSERT, vault, "--remove-fields", "status", "--paths", nfc_name)
    expect("the writer refuses the link and leaves its variant unchanged", removal.returncode != 0 and refused in removal.stderr and scoped.read_bytes() == before, removal)


def v03_and_hardening_checks():
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)

        # OKF v0.3 root index.md metadata and log.md summary headings.
        v03 = temp / "v03"
        write(
            v03 / "index.md",
            '---\nokf_version: "0.3"\ntitle: "Acme KB"\ndescription: "Bundle metadata."\nlicense: "CC-BY-4.0"\nx-owner: "team-a"\n---\n# Root\n',
        )
        write(v03 / "sub" / "index.md", "---\n---\n# Sub\n")
        write(v03 / "log.md", "# Log\n\n## Unreleased\n- Pending.\n\n## 2026-05-21: Initial import\n- Added.\n\n## 2026-05-20 — Setup\n- Created.\n")
        write(v03 / "note.md", doc(description="Valid v0.3 concept note"))
        res = run(VALIDATE, v03)
        expect("OKF v0.3 root index, empty thematic rules, and dated log summaries pass", res.returncode == 0 and "WARN log.md: log.md heading is not a YYYY-MM-DD date: Unreleased" in res.stdout, res)
        strict_res = run(VALIDATE, v03, "--strict")
        expect("--strict exits 1 when warnings exist", strict_res.returncode == 1, strict_res)

        write(v03 / "index.md", '---\nokf_version: "0.3"\nunknown_key: "bad"\n---\n')
        failed, res = fails_with(v03, "root index.md frontmatter may hold only")
        expect("unknown non-x- key in root index.md fails", failed, res)
        write(v03 / "index.md", '---\nokf_version: "0.3"\n---\n')
        write(v03 / "log.md", "## 22/05/2026\n- Bad date.\n")
        failed, res = fails_with(v03, "log.md heading is not a YYYY-MM-DD date")
        expect("date-like non-ISO log.md heading fails", failed, res)
        write(v03 / "log.md", "## 2026-05-21-01\n- Extra hyphen segment.\n")
        failed, res = fails_with(v03, "log.md heading is not a YYYY-MM-DD date")
        expect("log.md heading with hyphen-glued suffix fails", failed, res)

        # Fail-closed .x9-okf.json on empty or root-level include/exclude.
        fail_closed = temp / "fail-closed"
        write(fail_closed / "a.md", doc())
        for bad_policy in ('{"include": [""]}', '{"include": ["."]}', '{"exclude": ["/"]}'):
            (fail_closed / ".x9-okf.json").write_text(bad_policy, encoding="utf-8")
            fc = run(VALIDATE, fail_closed)
            expect(f"fail-closed policy rejects {bad_policy}", fc.returncode != 0 and "empty or root-level entry" in fc.stderr, fc)

        # Unquoted date title, custom YAML tag, null bytes, body non-UTF-8, comma scalar tags.
        edge = temp / "edge"
        write(edge / "date-title.md", '---\ntype: "Note"\ntitle: 2026-04-01\ndescription: "Meeting notes"\ntags: ["notes"]\n---\n# Body\n')
        failed, res = fails_with(edge, "quoted string, not an unquoted date")
        expect("unquoted date in title fails", failed, res)
        (edge / "date-title.md").unlink()

        write(edge / "custom-tag.md", '---\ntype: !custom "Note"\ntitle: "T"\ndescription: "Desc"\ntags: ["notes"]\n---\n# Body\n')
        failed, res = fails_with(edge, "custom YAML tags are not supported")
        expect("custom YAML tag fails", failed, res)
        (edge / "custom-tag.md").unlink()

        (edge / "null-byte.md").write_bytes(b'---\ntype: "Note"\x00\ntitle: "T"\ndescription: "D"\ntags: ["a"]\n---\n# Body\n')
        failed, res = fails_with(edge, "null bytes in frontmatter")
        expect("null bytes in frontmatter fail", failed, res)
        (edge / "null-byte.md").unlink()

        (edge / "bad-body.md").write_bytes(b'---\ntype: "Note"\ntitle: "T"\ndescription: "Valid body test"\ntags: ["a"]\n---\n\xff\xfe\n')
        failed, res = fails_with(edge, "body is not UTF-8")
        expect("non-UTF-8 body fails", failed, res)
        (edge / "bad-body.md").unlink()

        write(edge / "comma-tags.md", '---\ntype: "Note"\ntitle: "T"\ndescription: "Comma tags"\ntags: "health, checkup"\n---\n# Body\n')
        failed, res = fails_with(edge, "not a comma-separated string")
        expect("comma-separated scalar tags gives targeted hint", failed and "by issue:" in res.stdout, res)

        # Warnings: retired fields + keep_fields, types, near-duplicate keys, description quality, corpus checks, --tags, --json.
        warns = temp / "warns"
        long_desc = "A" * 205
        write(
            warns / "a.md",
            f'---\ntype: "Research Note"\ntitle: "TODO"\ndescription: "TODO"\ntags: ["agent", "nextjs"]\nstatus: "draft"\nsuperseded_by: "/b.md"\nTitle: "Old"\ntag: "legacy"\n---\n# A\n',
        )
        write(
            warns / "b.md",
            f'---\ntype: "Research note"\ntitle: "Long"\ndescription: "{long_desc}"\ntags: ["agents", "next-js"]\n---\n# B\n',
        )
        write(
            warns / "C.MD",
            '---\ntype: "Other"\ntitle: "Boiler"\ndescription: "This document describes {{widget}}"\ntags: ["agent"]\n---\n# C\n',
        )
        nfd_type = unicodedata.normalize("NFD", "Йога")
        write(
            warns / "d.md",
            f'---\ntype: "{nfd_type}"\ntitle: "Prefix"\ndescription: "Reference - Auth"\ntags: ["agent"]\n---\n# D\n',
        )
        (warns / ".x9-okf.json").write_text(
            json.dumps({"keep_fields": ["status"], "types": ["Research Note", unicodedata.normalize("NFC", "Йога")]}, ensure_ascii=False),
            encoding="utf-8",
        )
        wres = run(VALIDATE, warns)
        expect("warnings alone pass", wres.returncode == 0, wres)
        for message in (
            "retired OKF field 'superseded_by'",
            "non-canonical key 'Title'",
            "non-canonical key 'tag'",
            "type 'Other' is not in .x9-okf.json types",
            "description looks like a placeholder",
            "description repeats title",
            "205 characters",
            "template syntax",
            "WARN C.MD: description starts with boilerplate or a label prefix",
            "WARN d.md: description starts with boilerplate or a label prefix",
            "lowercase '.md'",
            "type casing drift:",
            "similar tags (hyphenation): next-js, nextjs",
            "similar tags (singular/plural): agent, agents",
        ):
            expect(f"expected warning: {message}", message in wres.stdout, wres)
        for message in ("retired OKF field 'status'", f"type '{nfd_type}' is not in"):
            expect(f"unexpected warning: {message}", message not in wres.stdout, wres)
        tags_out = run(VALIDATE, warns, "--tags")
        expect("--tags lists tag frequencies sorted by count", tags_out.returncode == 0 and tags_out.stdout.splitlines()[0] == "3\tagent", tags_out)
        json_out = run(VALIDATE, warns, "--json")
        payload = json.loads(json_out.stdout)
        expect("--json emits structured payload", json_out.returncode == 0 and payload["ok"] is True and payload["checked_documents"] == 4 and payload["tags"]["agent"] == 3 and len(payload["warnings"]) >= 11, json_out)

        # Mixed CRLF/LF inside frontmatter or headerless file is refused by insert_frontmatter.py.
        mix = temp / "mix-eol"
        mix.mkdir()
        (mix / "headerless.md").write_bytes(b"# Title\r\nLine two\n")
        mix_inv = temp / "mix-inv.json"
        run(INSERT, mix, "--inventory-out", mix_inv)
        mix_manifest = temp / "mix-manifest.json"
        mix_manifest.write_text(json.dumps({"headerless.md": {"type": "Note", "title": "T", "description": "D", "tags": ["test"]}}), encoding="utf-8")
        mix_res = run(INSERT, mix, "--manifest", mix_manifest, "--inventory", mix_inv)
        expect(
            "mixed CRLF/LF file is refused unchanged",
            mix_res.returncode != 0
            and "mixed line endings" in mix_res.stderr
            and (mix / "headerless.md").read_bytes() == b"# Title\r\nLine two\n",
            mix_res,
        )

        # Bundle-root index.md directly inside an include folder passes; deeper nested index.md still fails.
        inc_bundle = temp / "inc-bundle"
        inc_bundle.mkdir()
        (inc_bundle / ".x9-okf.json").write_text('{"include": ["docs"]}', encoding="utf-8")
        write(inc_bundle / "docs" / "index.md", '---\nokf_version: "0.3"\ntitle: "Docs"\n---\n# Docs\n')
        write(inc_bundle / "docs" / "note.md", doc(description="Included bundle note"))
        inc_ok = run(VALIDATE, inc_bundle)
        expect("bundle-root index.md directly inside include folder passes", inc_ok.returncode == 0 and "problems: 0" in inc_ok.stdout, inc_ok)
        write(inc_bundle / "docs" / "sub" / "index.md", '---\nokf_version: "0.3"\n---\n# Sub\n')
        failed, inc_fail = fails_with(inc_bundle, "nested index.md")
        expect("deeper nested index.md under include folder still fails", failed, inc_fail)

        # Kept status / superseded_by warnings, Markdown in description, and purely numeric tags.
        extra_warns = temp / "extra-warns"
        extra_warns.mkdir()
        (extra_warns / ".x9-okf.json").write_text(
            json.dumps({"keep_fields": ["status", "superseded_by"]}),
            encoding="utf-8",
        )
        write(
            extra_warns / "bad-status.md",
            doc(description="See [guide](https://example.com) for details", extra='status: "Stable"\nsuperseded_by: "/new.md"\n', tags='["2026", "2026-04", "health"]'),
        )
        write(
            extra_warns / "bold-desc.md",
            doc(description="Use **bold** with __init__ safely", extra='status: "deprecated"\nsuperseded_by: "/new.md"\n', tags='["year-2026"]'),
        )
        write(
            extra_warns / "dunder-ok.md",
            doc(description="Configure __init__, **/*.md and **/*.mdx globs, or 2**8 + 2**16", extra='status: "stable"\n', tags='["python"]'),
        )
        ew = run(VALIDATE, extra_warns)
        expect(
            "kept status/superseded_by, Markdown in description, and numeric tags emit targeted warnings without flagging __dunder__",
            ew.returncode == 0
            and "WARN bad-status.md: status should be 'draft', 'stable', or 'deprecated'" in ew.stdout
            and "WARN bad-status.md: superseded_by pairs only with status: 'deprecated'" in ew.stdout
            and "WARN bad-status.md: description should be plain text without Markdown formatting" in ew.stdout
            and "WARN bad-status.md: tag '2026' needs an ASCII letter" in ew.stdout
            and "WARN bad-status.md: tag '2026-04' needs an ASCII letter" in ew.stdout
            and "WARN bold-desc.md: description should be plain text without Markdown formatting" in ew.stdout
            and "WARN bold-desc.md: status should be" not in ew.stdout
            and "WARN bold-desc.md: superseded_by" not in ew.stdout
            and "WARN dunder-ok.md:" not in ew.stdout,
            ew,
        )


if __name__ == "__main__":
    main()
