# Vault audits

Resolve the vault and the requested whole-vault or subtree audit scope before scanning. In filesystem-fallback scans, exclude dot-prefixed directories (`.obsidian/`, `.trash/`, `.git/`) by default to match Obsidian's indexer, and exclude visible directories such as archives, generated content, attachments, templates, or plugin-generated directories only when the user, vault instructions, or an existing audit configuration establishes that policy; record every exclusion and its reason.

## Evidence routes

When the [CLI adapter](cli.md) verifies app access, use only the requested app-aware checks supported by live command help and follow that adapter's vault- and target-selection contract. Treat their output as Obsidian-resolved evidence for that app version, selected vault, and target scope.

With a filesystem fallback, use bounded searches to discover candidates, then inspect each source in context. Account for wikilinks (including stripping trailing `\` from table-escaped `[[Target\|Alias]]` and same-page anchors like `[[#Heading]]` or `[[#^block-id]]`), Markdown links, embeds, aliases, heading and block fragments, properties, code fences, Obsidian comments, and path-bearing structured or query formats in scope (`.base`, `.canvas`, ```` ```dataview ````, ```` ```dataviewjs ````, and native ```` ```query ```` blocks). Do not treat every dot in a wikilink target as an attachment extension (`[[Node.js]]` and `[[v1.2 notes]]` are `.md` notes). A text match cannot by itself prove Obsidian link resolution, an orphan, or a broken anchor; label those findings as literal or structurally inferred until an app-aware route verifies them.

## Finding contract

Return read-only audit results in the response; do not write a report file into the vault unless the user explicitly asks to save one. Report only checks actually performed, and report `0` explicitly for performed checks with no findings rather than silently omitting them. For each finding retain its category, vault-relative source path, line or structured object identifier when available, literal target, and evidence route. Separate these cases:

- unresolved targets and missing heading or block anchors;
- ambiguous basename resolution;
- orphan or dead-end candidates, which may be intentional and are not defects without a vault convention or user goal;
- invalid `.base` or `.canvas` structure, missing Canvas `file` or `background` targets, and edges whose endpoints do not exist;
- oversized non-hidden `.md` files (roughly `> 1 MB`) as a renderer/performance risk, without auto-splitting or deleting;
- property, index, or other convention violations only when the selected vault defines that convention; OKF headers are checked by `x9-okf-docs`, not here.

Group the result by navigation breakage, ambiguity, structured-file integrity, and convention-specific maintainability. Distinguish observed structure from suggested remediation; do not create placeholder notes, normalize metadata, or infer a personal knowledge-management policy to make the counts smaller.

## Repair and completion

When repair is authorized, scope the edit to the selected findings, follow the relevant Markdown, move, Base, or Canvas reference, and preserve the original audit as the baseline. When repairing a broken heading or block anchor, update or drop the fragment in the referring link; never rename headings in the target note solely to satisfy a stale link. After mutation, rerun the same checks with the same scope and exclusions, compare the affected findings, and report both remaining findings and any app-level behavior that was not verified.
