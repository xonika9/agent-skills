# SVG source and HTML preview

Use this adapter for a hand-composed diagram delivered as standalone SVG. The canonical source is one `.svg` file. An HTML page is a wrapper for a page or an in-chat preview: it inlines or references the same SVG and never becomes a second source to edit.

SVG has no automatic layout and no visual editor that round-trips it losslessly; every coordinate is authored.

## Scope

This route draws the same schematic views as the other formats; [the skill description](../SKILL.md) excludes charts and mockups. Animation, brand theming, and external fonts or images are outside this route.

## Document contract

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 600"
     role="img" aria-labelledby="checkout-flow-title checkout-flow-desc">
  <title id="checkout-flow-title">Checkout flow</title>
  <desc id="checkout-flow-desc">An order passes payment and stock checks before fulfilment.</desc>
  <style>/* classes only; see Styling */</style>
  <defs><!-- markers --></defs>
  <g data-layer="boundaries">…</g>
  <g data-layer="edges">…</g>
  <g data-layer="nodes">…</g>
  <g data-layer="labels">…</g>
</svg>
```

- `<title>` comes first and names the subject; `<desc>` is one sentence about content, not geometry. Prefix their IDs with the file slug.
- Present layers appear once each as direct children of the root in paint order `boundaries`, `edges`, `nodes`, `labels` (boundaries behind everything, connectors behind nodes, labels on top). Empty `boundaries` and `labels` layers may be omitted.
- The file is self-contained and inert: no `xml-stylesheet` processing instructions, `<script>`, event-handler attributes, `<foreignObject>`, animation elements, `@import`, CSS escapes, or `href`/`url()` that does not point to a local `#id`. A `<!DOCTYPE>` may name the public SVG DTD but carries no internal subset or entity declarations.
- Semantic groups contain plain shapes and text only: no nested `<svg>` or `<use>` inside the layers, because checks and summaries cannot follow their geometry.
- IDs are unique across the file.
- XML-escape special characters (`&`, `<`, `>`) in `<text>` and attribute values.

## Semantic markup

Semantic attributes carry the diagram's model so that review, summaries, and conversion do not have to infer it from pixels.

| Element | Markup | Contents |
| --- | --- | --- |
| Boundary | `<g data-boundary="id">` in `boundaries` | One or more shapes plus heading text |
| Node | `<g data-node="id">` in `nodes` | One or more shapes (`rect`, `ellipse`, `circle`, `polygon`, or `path`) plus text |
| Connector | `<g data-edge="id" data-from="node" data-to="node">` in `edges` | One `path`, `line`, or `polyline` |
| Connector label | `<g data-label-for="edge-id">` in `labels` | Text plus an optional opaque mask `rect` (required visually when sitting over an edge) |
| Annotation | `<g data-annotation="id">` or `<text data-annotation="id">` in `labels` or directly under `<svg>` | Unboxed text (titles, legends, callouts, change lists) |

- `data-from` and `data-to` name nodes or boundaries. The arrowhead sits at `data-to`; an undirected relationship has no marker, and a two-way relationship has both `marker-start` and `marker-end`.
- A node or boundary inside a boundary declares `data-parent="boundary-id"`.
- An optional `data-role` names the semantic role (`store`, `external`, `actor`, `decision`, `focus`) when the same visual treatment repeats. Composite shapes (database cylinders, ERD header cards, actors, status badges) combine multiple shapes inside one `data-node`; geometry checks use their union bounding box.
- Visible text is the human label. Keep stable technical identifiers in the semantic IDs, and repeat a technical token in visible text only when the reader needs it.

## Geometry and text

- Place every shape on the canvas inside the `viewBox`, with margin.
- Use `translate()` for group offsets. Avoid `rotate`, `scale`, and `matrix` on semantic groups because summaries and geometry checks cannot follow them.
- Route connectors as horizontal and vertical segments (with small rounded corners when helpful), starting and ending on node edges—not inside or short of them—with ports evenly spaced per [the design method](design-method.md#boundaries-routing-and-visual-vocabulary). On curved `Q`/`C` connectors, align the final control point with the entry axis so `orient="auto"` does not skew the arrowhead.
- Reserve a boundary heading band (~20–28 units) inside `data-boundary` before vertically laying out children so child shapes do not collide with the heading.
- SVG never wraps text. Break lines explicitly with `<tspan x="…" dy="…">`, size the shape from the longest real label, and confirm the fit in the render; a line too long for its node is shortened or the node is enlarged. Because `<text y="…">` places the baseline rather than the optical center, center single-line box labels with `dominant-baseline="central"` or a baseline offset (`cy + 0.35 * fontSize`).
- Place connector labels in clear space beside the edge, or center them on an open segment with an opaque mask `rect` matching the underlying surface fill (such as the boundary fill) and kept clear of nodes.
- When moving or resizing a node during a revision, update dependent coordinates in lockstep: incident edge endpoints, connector label/mask positions, enclosing boundary bounds, aligned peers, and `viewBox`.

## Styling

Use one internal `<style>` with class selectors and literal colors, then apply classes to elements. Editors that import SVG, such as Figma and Inkscape, keep class styles more reliably than CSS custom properties. A dark variant may override the same classes inside `@media (prefers-color-scheme: dark)`; editors that ignore it keep the light rendering. Node shapes use opaque fills; for a tint, use a solid tinted color rather than `fill-opacity` or `opacity`, because the layer order relies on nodes hiding connectors routed behind them.

Use a system font stack such as `system-ui, -apple-system, "Segoe UI", sans-serif` (adding a CJK fallback such as `"Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei"` when CJK text is present), and a monospace stack only for technical tokens. Define each arrow `<marker>` once in `<defs>` per stroke treatment with `markerUnits="userSpaceOnUse"` (so arrowheads do not scale with stroke width), tip-aligned `refX`, and `orient="auto-start-reverse"` so one marker works cleanly on both ends of two-way edges.

## HTML wrapper

When the delivery is a page or an in-chat preview, write a minimal HTML document that embeds the SVG inline or via `<img src="diagram.svg">`. Inline markup must stay identical to the canonical file. For the shared method's scrollable-canvas mode, keep the SVG at its `viewBox` width inside a wrapper with `overflow-x: auto`. A grid or flex ancestor needs `min-width: 0` so the wrapper can actually scroll. For whole-view mode, compose for the destination width; do not let the wrapper introduce scrolling or silently shrink required text below its intended reading scale. A preview renders the delivered SVG; it does not prove anything about a different file.

If print is a requested destination, release the wrapper's overflow and the SVG's minimum width in print CSS, after the screen sizing rules. Preserve aspect ratio and fit within the declared physical placement size from [the design method](design-method.md#compose-for-the-delivery-viewport). Inspect the actual print/PDF output for cropping and reading size; a screen render alone is not print evidence.

## Validation

Resolve `<skill-directory>` from the loaded `SKILL.md`, then run the bundled checker on the candidate (or canonical file for new deliverables):

```bash
python3 "<skill-directory>/scripts/check_svg.py" "<absolute-diagram.svg>"
```

It exits `1` on contract errors and reports geometry problems (including out-of-viewBox curves/shapes, overlapping nodes, unmasked labels overlapping edges, and missing `markerUnits="userSpaceOnUse"` on `<marker>`) as `WARN`; add `--strict-geometry` to fail on them and on any element whose geometry it could not check. Geometry checks include Bezier/arc extrema for `viewBox` bounds and polygon/ellipse outlines for endpoints, while obstacle crossings approximate curves by their chords and text width is approximate (accounting for wide CJK glyphs as full-width).

Then render the `.svg` in a browser engine, for example a headless browser screenshot or the host's HTML preview, at the delivery size. When the browser controller exposes font readiness and element geometry, wait for fonts and measure the rendered text bounds against the node interior and its padding. Inspect the actual image as well: element bounds alone omit stroke and marker spill. Check clipped or overflowing text, connector landing points, crossings, and hierarchy in the declared delivery mode; for an HTML scrollable preview, also check that a narrow viewport can reach all diagram content without sideways page overflow. A checker pass without a render is `DEGRADED`.
