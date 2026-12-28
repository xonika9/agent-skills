# Maintain a vault

## Update an existing vault

Compare the [current template](agents-block.md) with the installed block, authorized parent pointer, how-to, template names and memory layout. Treat damaged or missing markers in a previously configured vault as a repair. Verify ownership and boundaries before replacing anything. Reuse a journal only if its role is clear. Leave intake, moves, bulk headers, personal fact audits, past chats and scheduling out of a general update.

- Show the proposed diff with paths, conflicts and choices. If current, say so. Otherwise wait for approval unless those exact edits were already approved. Preserve local names, areas, stages, links, exclusions, exceptions, manual wording and unrelated blocks.
- Check who controls `memory/USER.md` and `memory/MEMORY.md` separately before enabling writes. If another owner or manual-only rule applies, show the exact handoff edits. Keep automatic writes off for that file everywhere, including reviews, until ownership is known and the handoff approved.
- Apply only selected changes. For memory configuration use [memory](memory.md#install). Check the diff against approved paths, markers, imports, affected templates and how-to. Verify changed modes and file permissions agree across vault and authorized parent. Report unresolved conflicts and whether new sessions need to reload rules.

## Change the structure

An exact request authorizes the named change. Propose unresolved choices about placement, stages or moves and wait for agreement. A simple local edit needs no manifest.

- **Area** — add the value to Layout and set it on named topics.
- **Stream** — add its folder, template with `stage` and ordered stages, Layout entry and, with Obsidian, a board grouped by `stage`.
- **Rename** — use `x9-obsidian` for Obsidian moves. Update affected `aliases`, `area`, pointers and incoming links.
- **Merge or remove** — move contents first. Find and repair references in permitted profiles, topics and notes. Confirm removal of the emptied folder separately.
- **Bulk moves or another source** — use [setup access limits and manifest](setup.md#inspect).
- **Rule change** — merge inside the [owned markers](agents-block.md#writing-and-updating).

Record each touched topic's change in its `log.md`. Verify only affected entries, links, templates, views, rules and how-to text against the approved change. Limit conclusions to that scope.

## Check

Read-only. Resolve scope first. Pass additional local exclusions, including rules outside the marked block, before running any tool. If exclusions are unclear, defer affected reads. Use `--parent-context` only with permission to read the parent pointer and check its Obsidian marker. This never lists siblings. Each `--allow-target` authorizes an exact external existence check. Omit it by default.

```bash
python3 <skill-directory>/scripts/inspect_vault.py check <vault> [--exclude <path>]... [--out <new-report.json>]
```

For large checks use a new private report outside the vault. Stdout gives counts and `report_file`. The helper checks active/waiting topics and non-final stream items after 45 days by default (`--stalled-topic-days`). The last template stage is terminal.

Combine mechanical results with these checks within permitted scope.

- **Rule drift** — undeclared streams, transliterated names, failed `x9-okf-docs` validation, duplicated or contradicted profile facts, conflicting preferences, inconsistent memory rules or missing required parent triggers. Verify installed choices against the local how-to. Manual mode, older templates and unused options are valid.
- **Hygiene** — duplicate topics that belong together as episodes and missing folders listed in topic READMEs. General link audits belong to `x9-obsidian`.

Report counts by tier, path and fix per finding, and uncertainty. Reconcile `not_checked` with checks actually run, listing remaining gaps and reasons. Apply only selected fixes. Confirm selected mechanical findings cleared on rerun within the same scope and show changed lines for judgment fixes.
