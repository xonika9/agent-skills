# Diagram design method

Use this reference for decisions shared by Excalidraw, Mermaid, draw.io, and SVG. Format syntax and serialization live in [excalidraw-format.md](excalidraw-format.md), [mermaid.md](mermaid.md), [drawio.md](drawio.md), and [svg.md](svg.md).

## Contents

- [Start with one question and one path](#start-with-one-question-and-one-path)
- [Compose for the delivery viewport](#compose-for-the-delivery-viewport)
- [Make boundaries mean something](#make-boundaries-mean-something)
- [Route relationships](#route-relationships)
- [Limit visual vocabulary](#limit-visual-vocabulary)
- [Respect the complexity budget](#respect-the-complexity-budget)
- [Split before the diagram fails](#split-before-the-diagram-fails)
- [Visual acceptance](#visual-acceptance)

## Start with one question and one path

When the delivery medium is open, compare the diagram with a short paragraph or table. Recommend the medium that answers the question more directly.

Write the one-sentence question the diagram answers. Rank content as:

1. primary: necessary to answer the question in the declared delivery mode;
2. secondary: useful explanation at normal reading or editing scale;
3. detail: better placed in a focused view, note, or linked artifact.

For a new diagram or an explicitly authorized redesign, remove or merge any node, connector, or label whose absence leaves that answer intact; two nodes that always appear together are one node. Do not retain decoration merely to fill space.

Before drawing a new diagram, state in one short message the view, the format, the delivery mode, and anything the [complexity budget](#respect-the-complexity-budget) forces out. If a cut removes content the user asked for and the user is reachable, let them redirect before drawing; otherwise proceed and list the cuts beside the deliverable.

For a revision, preserve the existing view type, dominant reading direction, canvas orientation, major topology, node identity, and meaningful boundaries except where a requested correction or a verified defect requires changing them. Broader redesign still requires explicit authorization; review-only work remains report-only.

For process or workflow views, either draw material error/exception branches distinguishably or explicitly mark the diagram as happy-path only. Keep surrounding prose focused on why, key takeaways, and assumptions rather than narrating boxes step by step, and refer to elements by stable name or ID—never by canvas position ("the box on the top left")—so future reflows do not invalidate prose.

Choose one entry point and one dominant reading direction. Left-to-right suits pipelines and causality; top-to-bottom suits long processes and layered flows; radial layouts suit one center with independent branches; matched columns suit comparison. A direction change needs a visible boundary or phase transition.

For architecture views, follow four anti-hairball modeling rules:

- Keep one abstraction level per diagram; do not mix deployable services with shared libraries or code-level classes as peers.
- Model concrete topics or queues (`order.created`, `stock.reserved`) instead of collapsing all async traffic into one central broker hub.
- Use unidirectional edges labeled with an action verb and protocol (`Publishes order.created [Kafka]`) over vague `"uses"` or ambiguous bidirectional arrows.
- Anchor code-derived call or dependency graphs on one focus node with bounded traversal depth (1–2 hops) rather than dumping the whole graph. When the project already provides a dependency or call-graph extractor, start from its output and curate to the focus node rather than hand-tracing; never install one unasked.

Choose topology from the relationship rather than the nouns:

| Relationship | Suitable view |
| --- | --- |
| Ordered actions and decisions | Flowchart or activity view |
| Messages over time | Sequence diagram |
| Lifecycle and valid transitions | State diagram |
| Data movement or transformation | Data-flow or pipeline |
| Containment, ownership, trust, or deployment | Layered architecture with boundaries |
| Domain types and their structural relationships | Class diagram |
| Tables, keys, and cardinality | Entity-relationship diagram |
| Parent/child structure | Tree |
| Events placed against time | Timeline |
| Alternatives under common criteria | Matched comparison |
| Structural change between two snapshots | Architecture change comparison |
| One center with independent branches | Hub-and-spoke or mind map |

For architecture change comparisons or manually composed sequence views, read only the matching section in [view grammar](view-grammar.md). It owns the view's required content and composition; the selected format adapter owns its notation and serialization.

### Behavior patterns

When behavior, not structure, carries the answer, one pattern specializes the chosen view. Use one primary pattern per diagram; a second need means a second view.

- **Trust boundary crossing** (architecture view): show the boundary, every permitted route across it with its control point, and the forbidden or blocked routes as visibly distinct lines with a label. Pitfalls: a boundary drawn without any crossing, or a blocked route shown only by color.
- **Lifecycle** (state view): one subject's main phases on a single rail in reading order, waits and retries in a separate band, and each terminal outcome, such as cancelled and failed, as its own labeled state. Pitfalls: actor messages disguised as phases, or a retry loop without a labeled re-entry point.
- **Bottleneck** (data-flow view): distinct sources converging on one constrained point with its capacity stated in units (`8/hour`, `3 slots`), plus both admitted and deferred or rejected outcomes. Aggregate more than five sources into a named group. Pitfall: contention implied only by box size or color.

## Compose for the delivery viewport

When the destination is a document, slide, or printed page, select a starting frame and text scale from [delivery presets](delivery-presets.md); explicit user dimensions and the actual destination take precedence.

Use scale, grouping, and whitespace to reveal hierarchy. Primary peers share visual weight; secondary notes are quieter without becoming illegible; boundaries describe ownership or scope and must not compete with their children.

Keep labels short enough to scan. Separate a human-facing label from a technical identifier when both matter. Move paragraphs into nearby notes or focused views rather than turning every node into a document.

Use hard line breaks only for semantic boundaries such as a heading/body split or separate list items. Width-driven wrapping belongs to the selected format's layout engine; a format without one, such as SVG, delegates line breaking to its adapter. If rendering produces orphaned one-word lines, leading separators, or broken compounds, shorten the label or enlarge the node instead of hand-tuning line breaks.

Choose the delivery mode before laying out the canvas:

- **Whole view:** the complete argument must fit the delivery viewport. Required body text stays comfortably readable and connector labels do not require zoom. If important text becomes too small, simplify or split the diagram.
- **Scrollable canvas:** use this only when normal-zoom scrolling is an explicit part of the handoff. Validate the main path in consecutive viewport-sized regions at normal zoom; each region needs readable text, visible connectors, and enough overlap with the next region to preserve orientation. Do not use a whole-scene fit calculation as a failure gate for this mode.

Pages are appropriate only when each page answers a distinct question or presents a stable level of detail; they are not a hiding place for an overloaded canvas.

## Make boundaries mean something

Use a boundary only for ownership, trust, deployment location, phase, responsibility, or a group that must move as a unit. Do not box every sentence. Nested boundaries need distinguishable strength and enough padding to avoid border tangles.

In manually composed formats (Excalidraw, draw.io, SVG), default to free-floating typography and structural lines (timelines with dots, tree trunks, unboxed headings and annotations) instead of wrapping every label in a rectangle; add a box only for a system component, a connector endpoint, a semantic shape, or a meaningful boundary.

## Route relationships

Use a connector when the relationship must be followed; position alone is not enough for causality, transfer, dependency, or cardinality.

- Follow the dominant reading direction for the main path.
- Give fan-out and convergence their own visual lanes.
- Keep every connector individually traceable from source to target. Do not overlap routes or reuse an attachment point when that makes relationships indistinguishable; if automatic layout does so, revise the source or split the view. In manual-geometry formats, distribute multiple attachments evenly along a box edge at `L * k / (N + 1)` (minimum ~12 units apart at standard scale) and offset parallel routes by at least 12 units.
- Keep connectors out of unrelated nodes, text, and boundary headings. Reroute around non-endpoint boxes; if an intervening crossing is unavoidable, style the crossing segment distinctly with no attachment on the intervening box.
- Minimize crossings and keep labels away from intersections.
- Use short, horizontal relationship labels in clear connector space (never vertical `writing-mode` or rotated arrow text).
- Label every edge leaving a decision or branch with its condition directly on the edge, not only in nearby prose.
- Do not rely on color alone to distinguish relationship types.

Solid, dashed, and dotted lines may distinguish primary, asynchronous or optional, and annotative relationships when the selected notation supports that meaning. Keep the convention consistent and label it when it is not obvious.

## Limit visual vocabulary

Start with neutral text and connectors, one quiet boundary treatment, and a small set of semantic accents. Apply the same visual treatment to the same role. Reserve the focal accent for one or two elements: the answer to the question or the path the reader follows first. Needing more focal accents means the focus is still undecided. Use shape, label, or line style alongside color so the meaning survives grayscale and color-vision differences.

Decoration must support the requested tone without obscuring structure. A legend earns space only when visual encoding cannot be inferred from labels.

## Respect the complexity budget

One whole-view diagram carries at most 9 primary nodes and 12 relationships. Views with their own grammar have tighter ceilings:

| View | Ceiling |
| --- | --- |
| Sequence | 5 participants, 1 nested fragment level |
| Swimlane | 5 lanes |
| Tree or hierarchy | depth 4 |
| Entity-relationship or class | 8 entities |

Boundaries, connector labels, and notes do not count as nodes. Above a ceiling, aggregate peers into a named group; if that is not enough, [split](#split-before-the-diagram-fails) before laying out. A scrollable canvas applies the ceilings to each viewport-sized region. A conversion or review of an existing diagram keeps the source's content: report the overrun instead of cutting, unless the user asked for a simplified result.

## Split before the diagram fails

Create an overview plus focused views when the [complexity budget](#respect-the-complexity-budget) calls for a split, or when any of these remain after one layout revision:

- the reading order cannot be described in one short sentence;
- required text is illegible at delivery size;
- independent stories compete for the same entry point;
- one node needs incompatible positions for different flows;
- cross-boundary connectors dominate internal relationships;
- unavoidable crossings obscure the main path;
- nodes become prose cards;
- a whole-view delivery requires panning to discover the conclusion;
- a scrollable delivery loses the main path between adjacent viewports.

Preserve identifiers between views so the overview and details can be cross-referenced.

## Visual acceptance

A successful diagram has an obvious entry point, stable scan path, readable primary content in its declared delivery mode, balanced mass and whitespace, consistent peer roles, meaningful boundaries, and unambiguous connector landing points. Apply the **Isomorphism Test**: mentally strip all text—if spatial composition and connector topology alone do not convey the relationship (pipeline, fan-out, cycle, hierarchy, comparison), redesign the layout rather than tweaking labels.

Failure signals include a wall of equal boxes, more colors than meanings, clipped or detached labels, large accidental voids, dense islands, long connector labels squeezed between nodes, and valid source that has never been rendered.

Run an active defect pass at 1:1 delivery scale: name at least one concrete defect—or explicitly rule out each defect class—treating anything that would require an apologetic explanation as a defect. Anchor visual review with deterministic checks (`check_scene.py`, `check_drawio.py`, `check_svg.py`, or browser/viewer DOM bounds) because vision alone misses and hallucinates geometry defects. When fixing defects, restructure first (flow direction, grouping, shorter labels, or split) before nudging coordinates. Before each layout repair, keep the last valid candidate; if the repair fails validation or adds crossings or defects without fixing its target, restore that candidate, and delete intermediate repair scratch copies at handoff so no `v1`/`v2` files remain. Cap autonomous render-fix passes at 2 rounds for automatic-layout formats (Mermaid) and 2–3 rounds for manual-geometry formats; if blocking defects remain, split the diagram or hand off the valid editable source and report `DEGRADED`.
