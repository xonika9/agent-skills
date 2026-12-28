# Development rule blocks

## Offer

Offer relevant blocks when creating `AGENTS.md`, on explicit request or when the checker identifies existing blocks needing attention. Skip pitches on narrow edits, clean audits and content repositories unless asked. Compare obligations with existing owners before suggesting an addition. An audit stays read-only. Apply only requested or approved changes.

If `AGENTS.md` exists, run `python3 <skill-directory>/scripts/rule_blocks.py <repo>/AGENTS.md --diff`. Investigate unreadable files, duplicate or unpaired markers and missing or orphaned bodies. Pause only work touching the ambiguous region. Repair broken pairs only when authorized.

## Order

Keep project rules first, then foreign blocks intact, then selected templates in this order.

1. [Execution](rule-blocks/execution.md) for application or library code.
2. [Sources of truth](rule-blocks/sources-of-truth.md) for competing information sources.
3. [Documentation](rule-blocks/documentation.md) for docs beyond a README.
4. [Dependency updates](rule-blocks/dependency-updates.md) for configured update bots.
5. [Interface references](rule-blocks/interface-references.md) for named UI references.
6. [Compound Engineering stub](rule-blocks/compound-engineering.md) and [body](rule-blocks/compound-engineering.body.md) for an explicitly selected workflow. Surface its shipping constraints before selection.

## Install or refresh

Copy the shared text, attribution and `x9-context-files-generator` markers verbatim. Fill `### Local` only with existing project facts, pointers or explicit scoped delegations. Omit empty entries and headings. Keep project behavior above marked blocks. Preserve foreign blocks under their owners' contracts.

For an outdated block, compare history and prior templates where available. Retire superseded inherited text while preserving customizations, including those inside the shared part. Show removals and destinations before replacing unmarked rules. Ask about unresolved provenance or conflicts only. The `BEGIN COMPOUND ENGINEERING POLICY` / `END COMPOUND ENGINEERING POLICY` comments delimit the hand-maintained predecessor.

For a split block, check for an occupied path even before creating `AGENTS.md`. Never overwrite an unrelated file or symlink. Install the stub inline and copy the body with its canonical frontmatter to `.agents/policies/<block>.md`. For a `migratable` inline block, show the split diff preserving every local entry, qualifier and project exception.

## Done

Rerun the checker. Each chosen block should be `current`. Report unresolved ordering, duplicates or damaged pairs. Inspect the diff for lost obligations, restored obsolete rules and changes beyond the approved scope.
