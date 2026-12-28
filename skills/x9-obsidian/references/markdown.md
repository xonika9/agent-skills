# Markdown and properties

For syntax-sensitive edits, consult [internal links](https://help.obsidian.md/links), [embeds](https://help.obsidian.md/embeds), and [properties](https://obsidian.md/help/properties).

## Links, embeds, and anchors

- A wikilink may carry a target, heading or block anchor, and display text (`[[Project#Milestones|schedule]]`, `[[Project#^decision]]`); an embed prefixes `!` for a note, anchor, or attachment. Preserve those parts separately when editing a target.
- Links resolve by filename, not by `aliases`: bare `[[Alias]]` stays unresolved unless written as `[[Note|Alias]]`.
- Inside Markdown tables, escape wikilink/embed alias pipes (`[[Note\|Alias]]`, `![[image.png\|300]]`) so `|` is not parsed as a cell delimiter.
- Markdown links also occur (including `%20`-encoded paths and fragment identifiers). Do not treat links inside fenced examples or `%% ... %%` comments as live references without context.
- When adding links or cross-linking unlinked mentions: resolve the destination from the source note (including basename collisions), copy filename characters verbatim (`-`/`–`/`—` and curly vs straight quotes do not resolve to each other), skip self-references, code spans/blocks, and frontmatter (unless editing a link property), avoid double-linking a target already linked on the page, keep natural prose with `[[target|display text]]`, and do not invent links to nonexistent files unless an intentional future note is requested.
- When renaming or removing a heading or `^block-id`, search for incoming `[[Note#Heading]]`, `![[Note#Heading]]`, and `#^block-id` references (including same-note `[[#…]]`) first; file edits do not auto-update them, so update them in the same change or report them.

## Note body and templates

- Preserve task checkboxes, callout markers, headings, block IDs, embed options, `%% ... %%` comments, and Dataview inline fields (`Key:: Value`, `[Key:: Value]`, `(Key:: Value)`) outside the requested change.
- When inserting into a callout, keep `>` on every added line, including blank lines and fenced code.
- Place `^block-id` inline at the end of a paragraph, but on its own line after lists and blockquotes.
- Copying a template file on disk does not expand core placeholders (`{{title}}`, `{{date}}`, `{{time}}`, `{{date:FORMAT}}`) or Templater code (`<% … %>`); fill/remove them in the new note or use CLI `template=` when available.

## Frontmatter properties and tags

- Keep YAML keys unique, use literal booleans/numbers for their types, preserve list values, quote wikilinks in property values (Markdown links `[text](path.md)` render as plain unclickable text in YAML), and quote or use folded scalars (`>-`) for free text containing `: `, `#`, or quotes.
- Tags (inline `#tag` and frontmatter `tags:`) must contain at least one non-numeric character — numeric-only tags like `#1984` or `"2026"` are invalid even when quoted. Inline tags require a preceding space or start of line (adjacent punctuation like `(#tag)` breaks parsing).
- Write frontmatter tags without `#` (`- #tag` and `tags: #tag` parse as YAML comments, leaving an empty value), and quote numeric-looking values (`version: "2.0"`, `id: "007"`) when the property's existing type is text.
- Obsidian assigns one property type per name across the whole vault — check existing usage before introducing a conflicting value. Preserve nested YAML as source even if the property UI does not support it; do not flatten it merely for the UI, and keep metadata migrations separate from prose edits.
