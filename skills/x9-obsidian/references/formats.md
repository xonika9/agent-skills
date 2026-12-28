# Bases and Canvas

Load only the format involved in the request. Preserve existing extension fields and plugin-specific data rather than rewriting a file from a simplified model.

## Bases

[Bases](https://obsidian.md/help/bases) defines views over note files and their properties (not a separate copy of the data). Views live in `.base` files (standalone or embedded via `![[File.base]]` / `![[File.base#View]]`) or inline ```` ```base ```` code blocks; `this` resolves to the `.base` file in a main pane, the containing note when embedded, and the active main-pane note in a sidebar.

- Read the current definition and a small sample of matching notes. Consult the official [Bases syntax](https://help.obsidian.md/bases/syntax) and linked formula/function docs before authoring filters, formulas, or view options (do not borrow Dataview or SQL syntax). Match actual property names/types and distinguish changing a view from editing underlying notes.
- **Silent-failure YAML & formula traps** (pass YAML parsing but fail at render time):
  - Prefix frontmatter keys with `note.` under top-level `properties:` (bare keys are silently ignored).
  - Specify `property` and uppercase `direction: ASC | DESC` in `sort:`.
  - Wrap formulas containing `"` in single quotes and guard nullable properties with `if()`.
  - Avoid `file.backlinks` (slow on large vaults, does not auto-refresh) — filter incoming links with `file.hasLink(this.file)` (or current function docs); note `file.properties` also does not auto-refresh.
  - Distinguish a link in a property (`prop.contains(link("Target"))`) from a link anywhere in the note (`file.hasLink(...)`); `file.hasTag("x")` also matches nested `x/…` tags.
  - `file.ctime` / `file.mtime` are filesystem times that reset on clone/copy — prefer an existing frontmatter date for age or authorship filters.
  - Verify date-subtraction formulas against the user's installed Obsidian version: newer versions return a `Duration` whose `.days` field is read before `.round()`, whereas older behavior/docs used milliseconds.
- **View-specific constraints:** confirm the requested view type is supported by the installed Obsidian version and plugins (`map` requires the Maps plugin). For `kanban`: `groupBy` is required; `groupOrder: []` hides every group; a non-empty `groupOrder` hides notes with no value unless `null` is listed; grouping by `file.folder` moves files when cards are dragged; dragging cards or creating notes from a column works only when grouping by a note property or `file.folder`.
- **Evidence:** the definition parses, the view opens or queries through Obsidian tooling, and representative included/excluded notes match the filter. YAML parsing alone does not prove formulas or views; if app validation is unavailable, report it as structurally checked with view execution unverified.

## JSON Canvas

Follow the [JSON Canvas 1.0 specification](https://jsoncanvas.org/spec/1.0/) for `.canvas`.

- **Serialization & identity:** write `.canvas` files directly to disk with a JSON serializer — never via `obsidian create content=` (which turns `\n` into raw newlines and corrupts JSON). Use `\n` (not literal `\\n`) for line breaks in `text`, escape `\"` in `text` and `file` paths, and preserve existing IDs, z-order, geometry, and edge endpoints outside the requested change. New IDs (prefer 16-char lowercase hex) must be unique across `nodes` and `edges` combined. Apply the main skill's root-confinement contract to `file` and `background` references; a file node's `subpath` is separate from its path and must start with `#`.
- **Layout & structural checks:** `nodes` is bottom-to-top z-order — insert new `group` nodes before their contained nodes so groups do not cover children, and give groups descriptive `label`s. Inspect neighboring coordinates before placement (compact defaults for new nodes: 40–100px sibling gap, 20–50px inner group padding, ~1.5× width for primarily CJK text). Validate JSON, required fields, cross-array unique IDs, edge endpoints, enum values (`type`, `fromSide`/`toSide`, `fromEnd`/`toEnd`), valid `color` (`"1"`–`"6"` or hex), and integer coordinates/dimensions (treat non-positive dimensions as a legibility/geometry issue unless the app rejects them). A group is a visual region, not a parent — check new nodes for unintended overlap or group overflow without moving unrelated nodes.
- **Remote `link` nodes & visual check:** a `link` node stores a URL, and opening the canvas in Obsidian or a viewer may fetch remote previews automatically. Writing the JSON does not authorize contacting untrusted hosts: before app/viewer validation, check any untrusted or newly introduced remote `link` URLs (confirm they are in scope, or leave visual validation unverified / use a non-fetching route). Pre-existing user URLs in the user's own canvas do not block viewing it. An authorized scene view is still needed to verify legibility and attachments; JSON parsing alone proves neither.
