# Architecture report contract

Inspect component boundaries, dependency direction, ownership of data and behavior, coupling, duplication, change hotspots, and seams. Treat source, configuration, tests, and version history as static evidence. Distinguish observed facts from inferences. When subagents are available, split read-only source discovery (**Scanner**) from HTML report assembly and visual verification (**Writer**) per [orchestration.md](orchestration.md).

## Method

Discover `codebase-design` from the live current-runtime catalog before any project or user/plugin roots that runtime declares. Resolve candidate paths symlink-aware, read the live skill version when one is found, and do not retain, reproduce, or hard-code its machine path. Use its method only to enrich the audit.

If no readable live `codebase-design` is found, perform the direct baseline audit and mark the method status `DEGRADED`. If the user requires the exact `codebase-design` method, stop with method status `BLOCKED`; do not substitute an invented version. Every report includes at least one architecture diagram; load `x9-diagrams` and follow its Mermaid and design references.

Follow the repository's report-location convention. When it has none, write one HTML file at `docs/architecture-reviews/YYYY-MM-DD-<stable-slug>.html`. A same-day fallback audit must not silently replace a prior report: re-read and replace a named existing report only for an explicit update; otherwise choose a non-colliding stable suffix or path, or ask one short question when the report identity matters. The report may recommend a candidate, but it does not implement it; after a selection, hand the decision to `ce-plan` when available or provide a portable planning handoff.

## Evidence and handoff

Validate the actual report using [the structural validation command](#structural-validation-boundary). Report method, structure, and rendering results separately under [the status model](#status-model).

Completion is one report that validates and makes the decision question, method/structure/render statuses, conclusion with confidence, candidate comparison, evidence, diagrams, risks, and next step inspectable without JavaScript. Report the artifact path, all three statuses, source scope, principal evidence, and the planning handoff or blocker.

## Required hierarchy

Use semantic HTML with one `h1`, one `main` landmark, and headings that advance by no more than one level. Give these sections the exact IDs below, in this order:

1. `decision-question` — the decision or audit question and the repository/subsystem scope.
2. `statuses` — a definition list with exactly one value for each visible label `Method status`, `Structure status`, and `Render status`.
3. `conclusion` — the current conclusion and an explicit confidence statement.
4. `comparison` — alternatives on shared criteria. The exact ID belongs on a `<section>`. Put the native `table` inside that `#comparison` section, with a `caption`, column headers with `scope="col"`, and row headings with `scope="row"`; do not compare candidates by unrelated one-off claims.
5. `evidence` — source trace, observations, and clearly marked inferences. Repository-derived excerpts use `<pre data-repository-evidence="true"><code>…</code></pre>` and escape every repository-controlled `<`, `>`, and `&`.
6. `diagrams` — one or more architecture diagrams showing the decisive boundary or dependency. The exact ID belongs on a `<section>`, and every `figure.diagram` belongs inside that `#diagrams` section. Each figure needs a `figcaption` and exactly one non-empty valid Mermaid-renderable `.mermaid` element inside `.diagram-container` with escaped Mermaid text directly inside it (no nested `<code>`). Place both fallbacks outside that container within the figure — exactly one `.mermaid-source` containing the same normalized Mermaid text and a `.diagram-text-equivalent` explaining nodes, boundaries, and relationships without relying on colour or JavaScript. Do not hide either fallback or any ancestor with `display: none`, `visibility: hidden`, the `hidden` class, or the HTML `hidden` attribute. Inert `<template>` content is not allowed. CSS hiding declarations use simple compound selectors; unsupported selectors fail closed so the checker can establish whether they hide a fallback ancestor.
7. `risks` — limitations, counter-evidence, and consequences.
8. `next-step` — the smallest decision-unblocking or planning action.

The report itself is its reader-facing evidence: embed all prose, evidence, and Mermaid source. Put the same valid Mermaid declaration directly in the renderable `.mermaid` element, without nested markup, and in `<pre class="mermaid-source"><code>…</code></pre>`; the latter is the no-JavaScript source fallback. The validator normalizes line endings, leading/trailing blank lines, and trailing whitespace before comparing the two. A failure to load a CDN or execute JavaScript must leave the conclusion, comparison, source, and text equivalent readable.

## Status model

Show all statuses as words, never only as colour or an icon.

- `Method status` is `PASS` only when a live readable `codebase-design` method was used; it is `DEGRADED` for a direct baseline audit; it is `BLOCKED` when the user required that exact unavailable method.
- `Structure status` is `PASS` only when `validate_report.py` exits `0`; otherwise it is `FAIL`.
- `Render status` is `PASS` only after a real browser inspection at both `1280px` and `390px`; otherwise it is `DEGRADED` or `NOT_PROVEN` with the missing condition.

These statuses answer different questions. A passing validator does not prove rendering, and a rendered page does not prove that the external method was available.

## Presentation and resources

Use UTF-8, `<meta name="viewport" content="width=device-width, initial-scale=1">`, and responsive CSS in screen-applicable `<style>` blocks. The validator requires these deterministic hooks:

```css
@media (max-width: 600px) {
  .report-grid { grid-template-columns: 1fr; }
  .comparison-table { display: block; } /* `grid` is also accepted */
}

.diagram-container { overflow-x: auto; }
```

Put the narrow rules in `@media (max-width: Npx)` or `@media screen and (max-width: Npx)` with `390 <= N < 1280`. The checker only confirms that the hooks are present: a `.report-grid` rule with `grid-template-columns: 1fr` and a `.comparison-table` rule with `display: block` or `grid` inside such a media rule, and a `.diagram-container` rule with `overflow-x: auto` (or `overflow: auto`). It does not resolve specificity, order, or `!important`; whether the layout adapts is proved by the render inspection.

Mermaid is required; Tailwind is optional when its utilities are useful. The only allowed network-loaded resources are these exact pinned URLs:

```text
https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4.3.3
https://cdn.jsdelivr.net/npm/mermaid@11.17.1/dist/mermaid.esm.min.mjs
```

If used, load Tailwind once with a classic `script src` at its exact URL; omit it when inline CSS supplies the styling. The sole `script type="module"` must normalize to this exact body, with whitespace differences only:

```js
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11.17.1/dist/mermaid.esm.min.mjs";
mermaid.initialize({ startOnLoad: true });
```

Initial report source must not contain SVG, MathML, legacy `<image>` aliases, or animation/foreign-content elements. Mermaid may generate SVG only after loading the approved module.

Do not use `latest`, a URL alias, `fetch`, dynamic imports, extra module statements, `@import`, CSS `url(...)`, `image-set(...)`, or `-webkit-image-set(...)` in any form, CSS backslash escapes, external fonts, images, trackers, iframes, resource hints, forms, controls, refresh redirects, or extra scripts/styles. The only allowed network-capable attributes are Tailwind's exact `script src` and evidence `a href` values; anchors must not use `ping`. Ordinary source links in `<a href>` are evidence links, not loaded resources, but must be either `https://…` or a fragment beginning with `#`; protocol-relative, `http:`, `ftp:`, and other schemes are rejected.

Mermaid source must be valid-looking text beginning with a supported diagram declaration such as `flowchart`, `sequenceDiagram`, `classDiagram`, `stateDiagram`, `erDiagram`, `C4Context`, `C4Container`, `C4Component`, or `architecture-beta`. Prefer the simplest view that makes the audited relation legible; split diagrams before labels become prose cards.

## Structural validation boundary

Resolve `<skill-directory>` from the loaded `x9-project-health` skill and run the checker with the report's absolute path from the audited project.

```bash
python3 "<skill-directory>/scripts/validate_report.py" "<absolute-report.html>"
```

The checker verifies the fixed hierarchy, basic landmarks and heading order, comparison semantics, the three textual statuses, safe and exact loaded resources, absence of unsafe active content, escaped repository evidence, a Mermaid-renderable element, separately visible Mermaid source, text equivalents, and the presence of the responsive/overflow hooks. It cannot prove that the CSS is visually readable, that the hooks take effect, that Mermaid rendered, or that source evidence is factually sufficient. Those remain the separate render and method statuses.
