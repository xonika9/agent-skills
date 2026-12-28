# Diagram design method

Use this reference for non-trivial creation or material revision across Excalidraw, Mermaid, draw.io, and SVG. Format syntax and serialization live in [excalidraw-format.md](excalidraw-format.md), [mermaid.md](mermaid.md), [drawio.md](drawio.md), and [svg.md](svg.md).

## Framing and topology

When the delivery medium is open, compare a diagram with a short paragraph or table and recommend whichever answers the question more directly.

Anchor the diagram to one question and rank content as primary (needed to answer it), secondary (helpful context at reading scale), or detail (move to a note or focused view). Pause before drawing only if format or scope is genuinely open, or if a format/legibility constraint would drop content the user asked for; otherwise author directly and note deliberate simplifications briefly alongside the deliverable.

For revisions, preserve the existing view type, reading direction, canvas orientation, major topology, node identity, and meaningful boundaries unless a requested correction or verified defect requires changing them.

For process or workflow views, draw material error/exception branches distinguishably or explicitly mark the diagram as happy-path only. In surrounding prose, refer to elements by stable name or ID—never by canvas position ("the box on the top left")—so future reflows do not invalidate the prose.

Pick one entry point and one dominant reading direction (`LR` for pipelines/causality, `TB` for long processes/layers, radial for one hub with independent branches, matched columns for comparisons). Mark any direction change with a boundary or phase transition.

For architecture views, follow four anti-hairball rules:

- Keep one abstraction level per diagram; do not mix deployable services with shared libraries or classes as peers.
- Model concrete topics or queues (`order.created`, `stock.reserved`) instead of collapsing all async traffic into one central broker hub.
- Use unidirectional edges labeled with an action verb and protocol (`Publishes order.created [Kafka]`) over vague `"uses"` or ambiguous bidirectional arrows.
- Anchor code-derived call/dependency graphs on one focus node with bounded traversal (typically 1–2 hops, extending when the asked-for dependency chain requires it). Reuse an existing project graph extractor if present; never install one unasked.

For architecture change comparisons or manually composed sequence views, read the matching section in [view grammar](view-grammar.md).

### Behavior patterns

When behavior rather than static structure carries the answer, apply a behavior pattern (prefer one primary pattern per diagram):

- **Trust boundary crossing** (architecture): show the boundary, permitted routes with their control points, and blocked/forbidden routes as visibly distinct labeled lines. Avoid boundaries with no crossing or blocked routes distinguished only by color.
- **Lifecycle** (state): main phases on one rail in reading order, waits/retries in a separate band, and each terminal outcome (`cancelled`, `failed`) as its own labeled state. Avoid actor messages disguised as phases or retry loops without a labeled re-entry point.
- **Bottleneck** (data flow): distinct sources converging on one constrained point with capacity stated in units (`8/hour`, `3 slots`), plus both admitted and deferred/rejected outcomes; aggregate more than five similar sources into a named group.

## Compose for the delivery viewport

Choose the delivery mode before laying out the canvas:

- **Whole view:** the complete diagram must remain readable at the destination width without zooming; if text shrinks below comfortable reading size, simplify or split. For whole-view multi-domain ERDs and wide data/system models in articles or slides, group related entities into side-by-side rectangular domain columns rather than a tall vertical stack (reserve vertical stacks for narrow mobile columns or scrollable canvases).
- **Scrollable canvas:** use only when normal-zoom scrolling is an explicit part of the handoff (never in slides or print). Validate the main path across consecutive viewport-sized regions with enough overlap to preserve orientation; do not apply whole-scene fit failures to this mode.

Starting frames for new diagrams (explicit user dimensions and the actual destination always take precedence; never drop content solely to fit a preset):

| Destination | Starting SVG viewBox | Body / relationship labels | Outer margin |
| --- | --- | --- | --- |
| Document or article | `0 0 960 600` | 14 / 12 units | 32 units |
| 16:9 slide | `0 0 1280 720` | 20 / 16 units | 48 units |
| A4 landscape (10 mm page margins) | `0 0 1120 792` | 16 / 14 units | 40 units |

SVG units equal CSS pixels only at 1:1 display scale; for other formats, transfer intended reading size rather than raw SVG units. For slides, size to the actual content rectangle after headers/footers and inspect at presentation scale. For print, declare the physical placement size (the A4 frame fits `277 × 190 mm` with 14-unit labels ≈ 9.5 pt) and inspect actual print/PDF output when print is requested.

Use hard line breaks only for semantic splits (heading/body, list items); let layout engines wrap width-driven text (or use `<tspan>` in SVG). Fix awkward orphans by shortening the label or enlarging the node instead of hand-tuning breaks.

## Boundaries, routing, and visual vocabulary

Use boundaries only for ownership, trust, deployment location, phase, responsibility, or a unit that moves together, with clear nesting strength and padding. In manual formats (Excalidraw, draw.io, SVG), default to free-floating typography and structural lines (timelines with dots, tree trunks, unboxed headings/annotations) instead of boxing every label; draw a box only for a system component, connector endpoint, semantic shape, or meaningful boundary.

Route relationships so every connector stays individually traceable from source to target:

- Follow the dominant reading direction for the main path; give fan-out and convergence separate lanes.
- Never stack multiple endpoints on one attach point or overlap distinct routes. In manual formats, space multiple ports along a box face at `L * k / (N + 1)` (minimum ~12 units apart) and offset parallel routes by at least 12 units.
- Route around unrelated nodes, text, and boundary headings; if an intervening crossing is unavoidable, style it distinctly with no attachment on the crossed box.
- Use short horizontal labels in clear connector space (never rotated/vertical arrow text), and label every edge leaving a decision or branch directly on the edge.
- Use solid, dashed, and dotted styles consistently (e.g. primary, async/optional, annotative) and never rely on color alone.

Start from neutral text/connectors, one quiet boundary style, and a small consistent set of semantic accents. Reserve focal accent color for 1–2 elements (the answer or primary path), and pair color with shape, label, or line style for grayscale and color-vision accessibility. Add a legend only when visual encoding cannot be inferred from labels.

## Legibility thresholds and splitting

Treat these numbers as **soft legibility thresholds** before layout—not hard ceilings that force dropping requested content:

- General whole-view diagram: ~9 primary nodes and ~12 relationships (boundaries, connector labels, and notes/annotations do not count).
- Specialized views: Sequence (~5 participants, 1 nested fragment level), Swimlane (~5 lanes), Tree/hierarchy (~depth 4), ERD/class (~8 entities).

For paired Before/After comparisons, apply the threshold per panel; for scrollable canvases, per viewport region. When density harms readability, aggregate peers into named groups, split into an overview plus focused views with preserved identifiers, or agree a scope reduction with the user. Conversions and reviews preserve the source's content and report density overruns rather than cutting.

Split into overview + detail when readability fails: unclear single-sentence reading order, illegible text at delivery size, competing entry points, incompatible node positions across flows, cross-boundary edges dominating internal edges, crossings obscuring the main path, prose-card nodes, or lost orientation between scrollable viewports.

## Visual acceptance

For topological views, apply the **Isomorphism Test**: mentally strip all text—spatial layout and connectors alone should still convey the primary relationship (pipeline, fan-out, cycle, hierarchy, comparison). Watch for failure signals: walls of equal boxes, more colors than meanings, clipped or detached labels, accidental voids, dense islands, squeezed connector labels, and unrendered source.

Inspect the rendered image at 1:1 delivery scale anchored by deterministic checks (`check_scene.py`, `check_drawio.py`, `check_svg.py`, or browser DOM bounds). Fix observed defects using whichever edit resolves them cleanly—restructuring layout/grouping/labels or adjusting coordinates—while respecting revision constraints. Keep the last valid version before risky layout changes and delete scratch copies before handoff. Stop iterating once the same defect recurs with no new strategy, a required tool is unavailable, or edits stop making progress; hand off the best valid editable version and report `DEGRADED` with the exact remaining issue.
