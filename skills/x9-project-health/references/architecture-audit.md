# Architecture audit

Inspect component boundaries, dependency direction, ownership of data and behavior, coupling, duplication, change hotspots, and seams. Treat source, configuration, tests, and version history as static evidence; distinguish observed facts from inferences. Do not refactor, install dependencies, copy external skills, or modify external systems.

## Choose output form

- **Chat / Markdown review (default for quick or focused architecture questions, e.g., «проверь архитектуру этого модуля»):** report directly in chat with the audit question and scope, conclusion with confidence, `path:line` evidence (separating facts from inferences), an inline Mermaid diagram if helpful, risks/counter-evidence, and the smallest next step.
- **Standalone HTML report (when the user asks for an HTML/shareable report or a formal multi-option architecture comparison):** write one self-contained HTML file following the contract below.

## Optional external method

Direct static architecture review is the normal `PASS` baseline. Only load an external skill such as `codebase-design` when the user explicitly asks for that method and it is installed in the current runtime. If the user explicitly requires an unavailable method, stop with `Method status: BLOCKED` instead of substituting an invented version.

## Standalone HTML report contract

### Location and handoff

Follow the repository's report-location convention or write `docs/architecture-reviews/YYYY-MM-DD-<stable-slug>.html`. Never silently overwrite a prior same-day report unless explicitly updating that named file (otherwise choose a non-colliding suffix or ask once). After a direction is selected, hand off to `ce-plan` when available or provide a portable planning handoff.

### Required structure

Use semantic UTF-8 HTML (`<meta name="viewport" content="width=device-width, initial-scale=1">`, one `h1`, one `main`, non-skipping heading levels) with sections in this order:

1. `#decision-question` — decision or audit question and repository/subsystem scope.
2. `#statuses` — `<dl>` with one value each for visible labels `Method status`, `Structure status`, and `Render status` (shown as words, never colour/icon alone):
   - `Method status`: `PASS` for direct baseline audit (or requested installed method); `DEGRADED` if a requested enrichment was partial; `BLOCKED` if an explicitly required method was unavailable.
   - `Structure status`: `PASS` after `validate_report.py` exits `0` (`NOT_PROVEN` / `PENDING` allowed in drafts before running the checker; never claim `PASS` if validation failed, and `FAIL` is rejected on validated output).
   - `Render status`: `PASS` only after real browser inspection at `1280px` and `390px`; otherwise `NOT_PROVEN` or `DEGRADED` naming the missing check.
3. `#conclusion` — conclusion and explicit confidence statement.
4. `#comparison` *(required when comparing competing options; omit for non-comparative single-system audits)* — `<section id="comparison">` containing a native `<table>` with `<caption>`, `<th scope="col">`, and `<th scope="row">` comparing alternatives on shared criteria.
5. `#evidence` — source trace, observations, and marked inferences. Escape every repository-derived `<`, `>`, and `&` inside `<pre data-repository-evidence="true"><code>…</code></pre>`.
6. `#diagrams` — `<section id="diagrams">` containing at least one `<figure class="diagram">` (designed with `x9-diagrams`) with `<figcaption>`, `<div class="diagram-container">` (`overflow-x: auto` or `overflow: auto`), and a visible `.diagram-text-equivalent` outside `.diagram-container` explaining nodes, boundaries, and relationships without colour or JavaScript. Inside `.diagram-container`, use either:
   - **Inline `<svg>`** (preferred for true offline self-containment; safe static drawing primitives only — no `<image>`, `<feImage>`, `<foreignObject>`, `<animate*>`, `<set>`, or external `href`/`xlink:href`), or
   - **Mermaid** (`<pre class="mermaid">` directly containing valid Mermaid text with no nested `<code>`, plus one matching `<pre class="mermaid-source"><code>…</code></pre>` outside `.diagram-container` — which may be wrapped in `<details><summary>…</summary>…</details>` so raw source stays collapsible without cluttering the layout).
7. `#risks` — limitations, counter-evidence, and consequences.
8. `#next-step` — smallest decision-unblocking or planning action.

### Resources and safety

- Inline CSS inside `<style>` blocks (mobile-first `@media (min-width: ...)`, desktop-first `@media (max-width: ...)`, and Level 4 `@media (width <= ...)` are all valid; `@media print` and normal selectors are allowed). Do not hide `.diagram-text-equivalent` or its ancestors, and do not use `@import`, CSS `url(...)` (except local `#fragment`), `image-set(...)`, or CSS backslash escapes.
- Keep `<script>` strictly to:
  - **None** when using inline `<svg>` diagrams and inline CSS (fully offline),
  - **Mermaid** (only when Mermaid diagrams are used): one `<script type="module">` importing the exact pinned `https://cdn.jsdelivr.net/npm/mermaid@11.17.1/dist/mermaid.esm.min.mjs` and calling `mermaid.initialize({ startOnLoad: true, ... })` (safe config options such as `theme: "neutral"` are allowed; no extra statements, `fetch`, or other URLs),
  - **Optional Tailwind**: at most one classic `<script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4.3.3"></script>`.
- No `<link>`, `<meta http-equiv="refresh">`, event handlers (`on*`), `javascript:`/`data:` URLs, `anchor ping`, forms, iframes, media elements, or `<template>`. Anchor links in `<a href>` allow `https://…`, `#…`, and relative repository paths (`src/app.ts`).

### Validation and visual check

1. Run the structural checker (exit `0` is the source of truth; requires `python3`):
   ```bash
   python3 "<skill-directory>/scripts/validate_report.py" "<absolute-report.html>"
   ```
   If `python3` or `x9-diagrams` is unavailable, name the missing prerequisite and report established findings without claiming a validated report.
2. Inspect the rendered report at `1280px` and `390px`—using the host's HTML preview/renderer when it captures screenshots at both widths, or `x9-browser-session` when interactive inspection is needed or no host renderer is available—to verify layout, overflow, tables, and diagram legibility, then set `Render status: PASS` and re-run `validate_report.py` on the final file. If visual rendering is unavailable, leave `Render status: NOT_PROVEN` (or `DEGRADED`) and state the gap.
3. On a large repo where discovery and HTML assembly are split across subagents, keep root verification focused on final screenshots and statuses; repeat targeted layout repair only while making concrete progress.

## Done

- **Chat / Markdown review:** clear conclusion with confidence, `path:line` evidence, risks, and smallest next step; no files mutated.
- **Standalone HTML report:** file passes `validate_report.py` (exit `0`), reports all three statuses separately and honestly, and gives artifact path, source scope, principal evidence, and planning handoff or blocker.
