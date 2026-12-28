---
name: x9-obsidian
description: Find, audit, or safely edit Obsidian vault notes, links, embeds, properties, Bases (.base), and Canvas (.canvas) — «найди заметку», «проверь битые ссылки», «переименуй и сохрани ссылки». Not for plain Markdown, personal vault setup/structure (x9-personal-vault), research, or generic diagrams.
---

# Obsidian

Operate on the intended vault while preserving its links, structure, and local conventions. The [onboarding declaration](references/onboarding.json) describes optional app access and required local access.

## Target and authority

- Resolve the actual vault root and target file before operating (a parent folder may hold several vaults, Git repos, or sharing boundaries). When multiple vaults exist, confirm the root against Obsidian's `obsidian.json` or `obsidian vaults` rather than guessing. Resolve concrete absolute paths before file calls (vault paths often contain spaces, and file tools do not expand `$VAR` or `~`). Discover nested instructions when entering a subtree outside the active workspace context.
- Keep all target and link paths inside the canonicalized vault root (no `..`, symlink, or junction escapes; do not expand leading `~` as a home shortcut). Never overwrite an existing entry on move or rename — including case-insensitive or Unicode-normalization collisions. For a case-only rename, use an app-aware rename or a two-step intermediate name.
- Treat `.obsidian/` (`app.json`, `workspace.json`, `community-plugins.json`) as read-only context for vault settings (link style, attachment folder, auto-update links) unless settings or plugin work is explicitly requested. Require explicit authorization for `.obsidian/` edits, plugin installation, sync/publish configuration, broad reorganization, deletion, or cross-vault moves (do not infer cross-vault scope from a shared parent path). Never delete archives or history as a shortcut, and never impose a taxonomy, metadata scheme, or folder migration. Git exclusions do not establish sync exclusions.

## Find and read

- **Direct read when target is known:** if a verified exact vault path is already given, read it directly.
- **Minimal search when path is unknown, ambiguous, or multi-note:** start with filenames or a relevant index, then frontmatter head scans, then bounded search matches with context, reading full notes only when needed. Distinguish real links or properties from examples in code fences, quotes, and archives.
- Use the [CLI adapter](references/cli.md) when Obsidian can supply resolved links or app-visible behavior; filesystem tools remain suitable for bounded search and text edits. Resolve duplicate basenames with exact vault-relative paths (an alias is display metadata, not interchangeability), and preserve the vault's wikilink or Markdown-link style.
- For vault health checks, load [vault audits](references/audit.md) (owns scope, finding semantics, evidence, and the diagnosis-vs-repair boundary).

## Edit notes

- Preserve unrelated properties and formatting outside the requested edit. If Obsidian Sync or the desktop app changes a target before or during edits, re-read fresh content before writing rather than mixing stale assumptions. Never overwrite or dismiss a conflict copy as a duplicate.
- On a multi-file change, if a mismatch or failure happens after some writes, stop dependent writes, leave files intact, and report the partial state before reconciling from fresh files. After any failed write with an uncertain outcome (especially appends), re-read the file before retrying.
- Load specialized references only when needed:
  - [Markdown and properties](references/markdown.md) for links, embeds, headings, block IDs, templates, or frontmatter properties;
  - [link-preserving moves](references/moves.md) before any rename, move, deletion, or duplicate merge;
  - [structured formats](references/formats.md) for `.base` views or `.canvas` scenes (not ordinary Markdown).
- When explicitly authorized to edit `.obsidian/*.json` (such as `graph.json`), do not create `.obsidian/` from scratch, patch only the requested keys, and note that a running Obsidian desktop app may overwrite external `.obsidian/*.json` edits on close unless closed first or reloaded immediately.

## Ownership and evidence

- Conditional sibling owners (not prerequisites for plain note edits): `x9-okf-docs` (existing OKF requirements), `x9-research` (research), `x9-diagrams` (other diagram formats/design), `x9-browser-session` (browser access).
- Report the affected file paths, requested change, and concrete evidence: fresh content/diff for text, resolved affected references for moves, parsing plus app display/query results for `.base`/`.canvas`. Distinguish local file success from sync delivery and structural validity from rendered behavior; when the app route is unavailable, state what filesystem checks prove and what remains unverified. Stop dependent mutations on unresolved target ambiguity or repeated failure with the same cause.
