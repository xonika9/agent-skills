#!/usr/bin/env python3
"""Check x9 OKF metadata: type, title, description, and tags are required."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from okf_rules import (
    corpus_warnings,
    line_endings,
    load_scope,
    markdown_files,
    name_key,
    nfc,
    parse_headers,
    partition,
    resolve_named,
    split_document,
    validate_fields,
    validate_reserved,
    warning_issues,
)


def issue_bucket(issue: str) -> str:
    for prefix in ("invalid YAML:", "frontmatter is not UTF-8:", "body is not UTF-8:", "log.md heading is not a YYYY-MM-DD date:"):
        if issue.startswith(prefix):
            return prefix.rstrip(":")
    return issue


def load_records(path: Path):
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"cannot read inventory: {exc}") from None
    files = raw.get("files") if isinstance(raw, dict) else None
    if not isinstance(files, dict) or any(not isinstance(record, dict) for record in files.values()):
        raise SystemExit("unsupported inventory; recreate it with insert_frontmatter.py --inventory-out")
    return {nfc(rel): record for rel, record in files.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="root directory of the repository or vault")
    parser.add_argument("--paths", nargs="+", metavar="PATH", help="check only these documents")
    parser.add_argument("--missing", action="store_true", help="list documents that need metadata work")
    parser.add_argument("--tags", action="store_true", help="list tag frequencies across documents in scope")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON output")
    parser.add_argument("--strict", action="store_true", help="also fail with exit code 1 on warnings")
    parser.add_argument("--inventory", type=Path, help="also confirm bodies match this pre-edit inventory")
    args = parser.parse_args()

    root = args.root.resolve()
    if root.is_file():
        raise SystemExit(
            f"expected a root directory, got a file: {root}; "
            "pass the root directory first and check one file with: "
            "validate_okf.py <root-dir> --paths <file>"
        )
    if not root.is_dir():
        raise SystemExit(f"not a directory: {root}")
    scope = load_scope(root)
    files = markdown_files(scope)
    if args.paths:
        files = {rel: files[rel] for rel in resolve_named(files, args.paths, root)}
    concepts, reserved = partition(files)
    records = load_records(args.inventory) if args.inventory else None

    problems, warnings, worklist = [], [], []
    descriptions = defaultdict(list)
    tag_counts = Counter()
    type_variants = defaultdict(set)
    headed = []
    for rel, path in concepts.items():
        if not rel.endswith(".md"):
            warnings.append((rel, "file extension should be lowercase '.md'"))
        data = path.read_bytes()
        try:
            header, body, bom, split_error = split_document(data)
        except UnicodeDecodeError as exc:
            problems.append((rel, f"frontmatter is not UTF-8: {exc}"))
            worklist.append(rel)
            continue
        try:
            body.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            problems.append((rel, f"body is not UTF-8: {exc}"))
        if split_error:
            problems.append((rel, "no frontmatter" if split_error == "missing" else split_error))
            worklist.append(rel)
        else:
            headed.append((rel, header))
        if records is not None:
            before = records.get(rel)
            if before is None:
                warnings.append((rel, "new since the inventory, so its body was not compared"))
            else:
                current = {
                    "body_sha256": hashlib.sha256(body).hexdigest(),
                    "bom": bom,
                    "line_endings": line_endings(body),
                }
                for key, value in current.items():
                    if before.get(key) != value:
                        problems.append((rel, f"body changed since the inventory ({key})"))

    for (rel, _), (result, error) in zip(headed, parse_headers([header for _, header in headed])):
        if error:
            problems.append((rel, error))
            worklist.append(rel)
            continue
        fields = result["value"]
        issues = validate_fields(fields, date_keys=result.get("date_keys", ()))
        problems.extend((rel, issue) for issue in issues)
        if issues:
            worklist.append(rel)
        elif isinstance(fields.get("description"), str):
            descriptions[fields["description"]].append(rel)
        for warning in warning_issues(fields, scope):
            warnings.append((rel, warning))
        doc_type = fields.get("type")
        if isinstance(doc_type, str) and doc_type.strip():
            type_variants[name_key(doc_type)].add(doc_type)
        tags = fields.get("tags")
        if isinstance(tags, list):
            for tag in tags:
                if isinstance(tag, str) and tag.strip():
                    tag_counts[tag] += 1

    if records is not None and not args.paths:
        for rel in sorted(set(records) - set(concepts)):
            problems.append((rel, "missing since the inventory"))

    for rel, path in reserved.items():
        if not rel.endswith(".md"):
            warnings.append((rel, "file extension should be lowercase '.md'"))
        res_issues, res_warnings = validate_reserved(rel, path.read_bytes(), scope)
        problems.extend((rel, issue) for issue in res_issues)
        warnings.extend((rel, warning) for warning in res_warnings)

    for description, paths in descriptions.items():
        if len(paths) > 1:
            warnings.append((", ".join(paths), f"same description: {description}"))

    warnings.extend(corpus_warnings(tag_counts, type_variants))

    if args.missing:
        for rel in sorted(set(worklist)):
            print(rel)
        raise SystemExit(0)

    if args.tags:
        for tag, count in sorted(tag_counts.items(), key=lambda item: (-item[1], item[0])):
            print(f"{count}\t{tag}")
        raise SystemExit(0)

    issue_counts = Counter(issue_bucket(issue) for _, issue in problems)
    failed = bool(problems) or (args.strict and bool(warnings))

    if args.json:
        payload = {
            "scope": scope.describe(),
            "checked_documents": len(concepts),
            "checked_reserved": len(reserved),
            "ok": not failed,
            "problems": [{"path": rel, "issue": issue} for rel, issue in sorted(problems)],
            "warnings": [{"path": rel, "issue": issue} for rel, issue in warnings],
            "problems_by_issue": dict(sorted(issue_counts.items(), key=lambda item: (-item[1], item[0]))),
            "missing": sorted(set(worklist)),
            "tags": dict(sorted(tag_counts.items(), key=lambda item: (-item[1], item[0]))),
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        raise SystemExit(1 if failed else 0)

    print(scope.describe())
    for rel, issue in sorted(problems):
        print(f"FAIL {rel}: {issue}")
    for rel, issue in warnings:
        print(f"WARN {rel}: {issue}")
    print(f"checked: {len(concepts)} documents, {len(reserved)} index/log files; problems: {len(problems)}")
    if issue_counts:
        summary = ", ".join(f"{name}={count}" for name, count in sorted(issue_counts.items(), key=lambda item: (-item[1], item[0])))
        print(f"by issue: {summary}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
