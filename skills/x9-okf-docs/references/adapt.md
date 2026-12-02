# Adopt, check, and clean up a folder

Run the dependency check first:

```bash
python3 <skill-directory>/scripts/check_dependencies.py
```

## Check

```bash
python3 <skill-directory>/scripts/validate_okf.py <root>
```

`FAIL` lines block (summarized by issue class on `by issue:`); `WARN` lines are advice (retired OKF fields, near-duplicate keys, description quality, tag/type drift, non-lowercase `.md`). Flags:

- `--missing`: print only the documents that need metadata work.
- `--tags`: print the sorted tag frequency table (`count<TAB>tag`) across documents in scope.
- `--json`: emit machine-readable JSON (`ok`, `problems`, `warnings`, `problems_by_issue`, `missing`, `tags`).
- `--strict`: exit `1` on warnings as well as failures (useful as a CI gate).

For check-only reports to the user, group findings by blocking (`FAIL`) vs advisory (`WARN`) with counts — within each, by issue class as `by issue:` shows, capping long file lists to a few examples plus `(+ N more)` — and the concrete next action, or confirm the folder is clean in one line. A header or file the scripts cannot rewrite safely — such as `{ }` style, unquoted `:` in flow syntax, or mixed CRLF/LF line endings — is reported for a fix by hand.

## Adopt

1. Agree on the scope, write `.x9-okf.json` as described in [the contract](okf-format.md#scope) when the defaults do not fit, and bring the `AGENTS.md` block in line with [the template](agents-block.md). Show both in the plan. If the repository runs `markdownlint`, note that frontmatter `title:` plus `# H1` trips `MD025` — configure `MD025: { front_matter_title: "" }` rather than dropping `title`.
2. Record body hashes in a file outside the folder:

   ```bash
   python3 <skill-directory>/scripts/insert_frontmatter.py <root> --inventory-out <inventory.json>
   ```

3. List the work with `validate_okf.py <root> --missing` and collect existing tags with `validate_okf.py <root> --tags`. Read each listed document and write a manifest that sets all four contract fields. When the documents do not fit your context, partition `--missing` **by directory** into bounded batches and brief read-only subagents with [the proposal brief](markup-agent-prompt.md): pass file paths (not full document bodies in the orchestrator's context), existing sibling headers, and the repository's tag list. In multi-language folders, match each document's language unless Local pins one.

   ```json
   {"Темы/Здоровье/README.md": {"type": "Dossier", "title": "Здоровье", "description": "…", "tags": ["health", "checkup"]}}
   ```

4. Preview, then apply:

   ```bash
   python3 <skill-directory>/scripts/insert_frontmatter.py <root> \
     --manifest <manifest.json> --inventory <inventory.json> --dry-run
   ```

   The preview names every value it keeps or replaces. An existing valid value is kept; an invalid one, such as a Russian tag or unquoted date title, is replaced and its old value printed. Show the user every replacement of their own values before applying; when adopting more than 10 documents in one pass, also show the planned scope and file count before writing. `--replace-existing` also replaces valid values; use it only when the user asked for that. Run the same command without `--dry-run` to write.

   With directory batches, preview and apply each batch on its own against the same pre-edit inventory, taking the next batch from a fresh `validate_okf.py --missing`. Never resubmit a document already written: its file hash no longer matches the inventory, and `insert_frontmatter.py` refuses it.

5. Confirm that the bodies did not change:

   ```bash
   python3 <skill-directory>/scripts/validate_okf.py <root> --inventory <inventory.json>
   ```

   Surface any `confidence: low` or insufficient-context proposals in the completion report.

## Remove retired fields

Only when the user asks, and after naming the fields and the number of documents in the plan:

```bash
python3 <skill-directory>/scripts/insert_frontmatter.py <root> \
  --remove-fields generated timestamp verified --dry-run
```

`--paths` limits the removal to named documents; the four contract fields cannot be removed. Run without `--dry-run` to write.

## Completion

The diff touches only headers, the agreed `.x9-okf.json`, and the instruction-file changes allowed by [the block template](agents-block.md#writing-and-updating); the check with the inventory passes. For a check-only request, nothing changed.
