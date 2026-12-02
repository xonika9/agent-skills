# Markdown and properties

For syntax-sensitive edits consult [internal links](https://help.obsidian.md/links), [embeds](https://help.obsidian.md/embeds), and [properties](https://obsidian.md/help/properties). Property behavior below was checked against the official documentation on 2026-09-09.

A wikilink may carry a target, heading or block anchor, and display text: `[[Project#Milestones|schedule]]`, `[[Project#^decision]]`. An embed prefixes the link with `!`; it can refer to a note, an anchor, or an attachment. Preserve those components separately when modifying a target. Links resolve by filename, not by the `aliases` property: a bare `[[Alias]]` stays unresolved unless written as `[[Note|Alias]]`. Inside Markdown tables, escape wikilink and embed alias pipes (`[[Note\|Alias]]`, `![[image.png\|300]]`) so `|` is not parsed as a cell delimiter. Markdown links also occur, including encoded paths (`%20` for spaces) and fragment identifiers. Do not treat links inside fenced examples or Obsidian comments (`%% ... %%`) as live visible references without context.

A narrow note edit preserves task checkboxes, callout markers, headings, block IDs, embed options, `%% ... %%` comments, and Dataview inline fields (`Key:: Value`, `[Key:: Value]`, `(Key:: Value)`) outside the requested change; when inserting into a callout, keep the `>` prefix on every added line, including blank lines and fenced code. Place `^block-id` inline at the end of a paragraph, but on its own line after lists and blockquotes. When the requested edit renames or removes a heading or `^block-id`, first search for incoming `[[Note#Heading]]`, `![[Note#Heading]]`, and `#^block-id` references (including same-note `[[#…]]`); a file edit does not update them, so update those links in the same change or report them. When adding a link or cross-linking unlinked mentions, resolve its destination from the source note (including basename collisions), copying the destination's filename characters verbatim (dash variants `-`/`–`/`—` and curly vs straight quotes do not resolve to each other), skip self-references, code spans/blocks, and frontmatter (unless editing a link property), avoid double-linking a target already linked on the same page, preserve natural prose with `[[target|display text]]`, and avoid creating a plausible-looking link to a nonexistent file unless an intentional future note is requested. Copying a template file on disk does not expand core placeholders (`{{title}}`, `{{date}}`, `{{time}}`, `{{date:FORMAT}}`) or Templater code (`<% … %>`); fill or remove them in the new note, or use the CLI `template=` route when available.

Properties live in leading YAML frontmatter. Keep keys unique, use literal booleans and numbers for their respective types, preserve list values, quote wikilinks in property values (Markdown links `[text](path.md)` in YAML render as plain unclickable text), and quote or use folded scalars (`>-`) for free-text values containing `: `, `#`, or quotes so Obsidian does not reject the block as invalid properties. Tags (both inline `#tag` and frontmatter `tags:`) must contain at least one non-numeric character — numeric-only tags like `#1984` or `"2026"` are invalid even when quoted — and inline tags require a preceding space or start of line (adjacent punctuation like `(#tag)` breaks parsing). Write frontmatter tags without `#` (`- #tag` and `tags: #tag` parse as a YAML comment, leaving an empty value), and quote values YAML would coerce to numbers (`version: "2.0"`, `id: "007"`) when the property's existing type is text. For example:

```yaml
---
aliases:
  - Project overview
related:
  - "[[Projects/Example]]"
reviewed: false
---
```

Obsidian assigns one property type per name across a vault. Changing that type can affect other notes; inspect the existing convention before introducing a conflicting value. Nested YAML may be preserved as source even though the property editor does not support it; do not flatten it merely to fit the UI. Metadata migration is separate from a prose edit.
