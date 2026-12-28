# Current Excalidraw format notes

This reference contains volatile implementation facts. It was verified on 2026-07-28 against Excalidraw commit [`1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab`](https://github.com/excalidraw/excalidraw/tree/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab). Re-open the linked source before relying on these values after an Excalidraw update or when a scene fails to import.

## Contents

- [Font serialization](#font-serialization)
- [Native file envelope](#native-file-envelope)
- [Filesystem and clipboard route](#filesystem-and-clipboard-route)
- [Current basic element contract](#current-basic-element-contract)
- [Text normalization](#text-normalization)
- [Current arrow bindings](#current-arrow-bindings)
- [Authoring large scenes](#authoring-large-scenes)
- [Structural verification](#structural-verification)

## Font serialization

Native text elements serialize `fontFamily` as a number. The current [`FONT_FAMILY`](https://github.com/excalidraw/excalidraw/blob/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab/packages/common/src/constants.ts#L130-L141) values include:

| Family | `fontFamily` |
| --- | ---: |
| Virgil | `1` |
| Helvetica | `2` |
| Cascadia | `3` |
| historical reserved slot | `4` |
| Excalifont | `5` |
| Nunito | `6` |
| Lilita One | `7` |
| Comic Shanns | `8` |
| Liberation Sans | `9` |
| Assistant | `10` |

For new mixed Russian and Latin content, prefer Excalifont `5` for short display text and Nunito `6` for prose, identifiers, and connector labels; a simple scene may need only one family. Preserve another supported family when revising an existing diagram unless restyling is in scope. The checker accepts current families `1`, `2`, `3`, and `5` through `10`, and rejects the reserved slot `4`.

The official [Excalifont font source](https://github.com/excalidraw/excalidraw/blob/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab/packages/excalidraw/fonts/Excalifont/index.ts) includes a Cyrillic range, and the [Nunito source](https://github.com/excalidraw/excalidraw/blob/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab/packages/excalidraw/fonts/Nunito/index.ts) registers Cyrillic and Cyrillic Extended faces. This makes both suitable for mixed Russian and Latin content, subject to checking the actual render for fallback or metric changes.

## Native file envelope

The official [`serializeAsJSON`](https://github.com/excalidraw/excalidraw/blob/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab/packages/excalidraw/data/json.ts) writes:

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "<export source>",
  "elements": [],
  "appState": {},
  "files": {}
}
```

It serializes the current element array, cleans `appState` for export, filters unreferenced binary files for local saves, and formats the result with `JSON.stringify(..., null, 2)`. A permissive importer accepting a minimal object is not proof that a hand-written scene matches current serialized element types.

Canvas servers, MCP tools, and REST wrappers may accept convenience fields (`text` on a shape, `startElementId`/`endElementId`, `label`, `start`/`end`, string enums). Those are tool inputs, not evidence of the native file schema: keep the adapter payload inside the runtime route, export a `.excalidraw` scene, and validate the exported artifact.

## Filesystem and clipboard route

For a new deliverable, write native JSON or the output of an official helper directly to the requested `.excalidraw` path. For a revision, follow [the source-preservation and external-render rules](../SKILL.md#preserve-native-sources-and-external-render-boundaries). Prefer local helpers such as `convertToExcalidrawElements` and `exportToSvg` when available.

When `excalidraw.com` is the available faithful renderer (within authorized scope), pass the scene through the system clipboard instead of file import. The current [clipboard parser](https://github.com/excalidraw/excalidraw/blob/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab/packages/excalidraw/clipboard.ts#L526-L554) recognizes this envelope; reuse the file's `elements` and `files` without manually rewriting them:

```json
{
  "type": "excalidraw/clipboard",
  "elements": [],
  "files": {}
}
```

Use a task-owned blank tab or scene; never clear or reuse a canvas that may contain unsaved work. Copy the serialized envelope, paste it once, and inspect the 1:1 render. When using the system clipboard, restore the user's prior clipboard contents afterward without logging them if the runtime supports that cleanly; otherwise prefer a local renderer or report `DEGRADED`. If normalized output is needed from the editor, copy all elements back through the clipboard, restore the native file envelope, and treat that result as the candidate.

Do not trigger Import, Download, Save as, or another browser action that opens an operating-system file or directory chooser unless the active controller can finish that chooser end to end without user action. If one opens unexpectedly, dismiss it without saving and switch routes; if neither clipboard transfer nor a compatible local renderer is available, report `DEGRADED`. A file produced through a stranded chooser or Downloads folder never becomes the canonical source implicitly.

## Current basic element contract

The current [`packages/element/src/types.ts`](https://github.com/excalidraw/excalidraw/blob/1acf66edabc2ac5bbd4aed0714aed7dca7cc2aab/packages/element/src/types.ts) defines common serialized fields including:

```text
id, type, x, y, width, height, angle,
strokeColor, backgroundColor, fillStyle, strokeWidth, strokeStyle,
roundness, roughness, opacity, seed, version, versionNonce, index,
isDeleted, groupIds, frameId, boundElements, updated, link, locked
```

Text additionally carries:

```text
fontSize, fontFamily, text, originalText, textAlign, verticalAlign,
containerId, autoResize, lineHeight
```

`originalText` owns authored content and semantic hard line breaks; `text` owns the current rendered content. They normally match for unbound, auto-resizing text. For bound text or unbound text with `autoResize: false`, the target Excalidraw version wraps `originalText` to the available width, so `text` may contain additional visual line breaks. Never copy wrapped `text` back into `originalText`.

Use `containerId` for native bound labels; the container's `boundElements` must contain the reciprocal `{ "id": "<text-id>", "type": "text" }` reference. Current Excalidraw recalculates bound `text` from `originalText`; prefer its target-version converter or dimension refresh over hand-authored visual wraps. Never bind a zone or boundary heading to a large background rectangle via `containerId`: Excalidraw centers bound text in the middle of the rectangle, colliding with contained elements—place the heading as standalone `text` near the top edge (optionally grouped via `groupIds`). Text renders using `strokeColor`, so set an explicit `strokeColor` with sufficient contrast against the shape fill or canvas background.

Construct multiline strings with actual control characters before JSON serialization and let the serializer escape them. After parsing, a line break is LF (`U+000A`); a literal `\n` remains a backslash plus `n` and Excalidraw renders both characters. The checker rejects literal `\n`, `\r`, and `\t` tokens in `text` or `originalText` by default (`--allow-literal-escapes-in <element-id>` allows intentional technical literals).

For unbound text, a real LF in `originalText` produces an advisory `WARN` (prefer width-driven wrapping unless the break is semantic; `--allow-hard-line-breaks-in <element-id>` silences it).

For direct JSON, `height` must cover the rendered `text` block rather than merely fit inside the surrounding shape. As a lower bound, use `text line count × fontSize × lineHeight`, then verify the actual metrics in Excalidraw. Standalone text `x` is always the left edge regardless of `textAlign`; to keep text centered after normalization changes `width`, recompute `x = centerX − width / 2` from the normalized width.

Current stable enumerations used by the bundled checker are:

```text
fillStyle: hachure | cross-hatch | solid | zigzag
strokeStyle: solid | dashed | dotted
textAlign: left | center | right
verticalAlign: top | middle | bottom
```

Do not copy extra fill values from a wrapper or an older guide into native JSON without verifying them against the current type.

## Text normalization

Generated or changed text geometry is provisional until the target Excalidraw runtime/editor renders or recalculates it with the target fonts loaded (`restoreElements`, `convertToExcalidrawElements`, or pasting into Excalidraw). Do not rely on hand-calculated `width`/`height` without checking the render.

Normalize once in the available target Excalidraw runtime/editor with fonts loaded, then inspect the 1:1 visual render for clipping, unexpected wrapping, or shifted box/arrow bounds. Run a second-pass comparison (`--normalization-result <second-pass.excalidraw>`) only when text visibly reflowed or wrapped differently from `originalText` and a programmatic normalizer is available.

`text != originalText` is normal for wrapped bound or fixed-width text: Excalidraw stores width-derived wraps in `text`. Keep authored semantic breaks in `originalText` and never copy width-only wraps back into `originalText`.

## Current arrow bindings

At the verified commit, native `startBinding` and `endBinding` use:

```json
{
  "elementId": "node-id",
  "fixedPoint": [1, 0.5],
  "mode": "orbit"
}
```

`fixedPoint` is a proportional point in the bound element's local coordinates. `mode` is `inside`, `orbit`, or `skip`. This replaces the legacy `{ "elementId", "focus", "gap" }` shape still shown in many public skills and old files.

Every bound endpoint also needs a reciprocal `{ "id": "<arrow-id>", "type": "arrow" }` entry in the target element's `boundElements`. Arrow `points` are local to the arrow's own `x` and `y`; the first point is normally `[0, 0]`. Because static exporters (`exportToSvg` and headless CLI renderers) draw `points` literally without clipping them to `startBinding`/`endBinding`, compute arrow origin (`x`, `y`) and final point on the facing shape borders rather than shape centers so arrows do not pierce boxes.

When binding a `text` label to an arrow via `containerId`, size the label `width` tightly to the text—never to the arrow's length. Excalidraw masks the arrow stroke behind the label's bounding box, so an oversized label erases the arrow.

Current arrowheads include:

```text
arrow, bar, circle, circle_outline, triangle, triangle_outline,
diamond, diamond_outline,
cardinality_one, cardinality_many, cardinality_one_or_many,
cardinality_exactly_one, cardinality_zero_or_one, cardinality_zero_or_many
```

An arrow also carries `elbowed`; elbow arrows have additional routing fields. Prefer the target version's element converter for non-trivial elbow routing.

After text dimensions are normalized, keep arrow labels in clear route space without overlapping either endpoint.

## Authoring large scenes

Use descriptive string IDs (`api_gateway`, `arrow_gw_to_auth`) instead of opaque random IDs so reciprocal `boundElements`, `containerId`, and arrow bindings stay auditable. For large or scrollable scenes (10+ nodes or multi-section architectures), build the `.excalidraw` JSON incrementally section-by-section and update cross-section `boundElements` as each section is added rather than generating the entire file in one shot.

## Structural verification

The bundled checker validates the diagram subset (`rectangle`, `diamond`, `ellipse`, `text`, `line`, `arrow`, and `frame`) and emits a `NOTE` for other native Excalidraw types (`image`, `freedraw`, `embeddable`, `iframe`, `magicframe`) so existing scenes can still be checked without stripping them.

Resolve `<skill-directory>` from the loaded `SKILL.md` and run:

```bash
python3 "<skill-directory>/scripts/check_scene.py" "<absolute-diagram.excalidraw>"
```

Optional flags:

- `--viewport-width <px>` and `--viewport-height <px>`: check minimum fitted text size for whole-view delivery (omit both for scrollable canvases not meant to fit one screen).
- `--require-font-family 5` / `6`: require specific font families when assigned roles need them (repeatable).
- `--normalization-result <second-pass.excalidraw>`: opt-in stability comparison against a second normalization pass when text reflowed or a programmatic normalizer is available.
- `--strict-geometry`: turn geometry `WARN` lines (connectors crossing unrelated shapes, shared attach points, colliding labels) into errors.

Use the actual content viewport of the rendered proof, not nominal browser-window dimensions. Then open or faithfully render the scene: static checks cannot prove z-order appearance, exact connector paths, contrast, or composition.
