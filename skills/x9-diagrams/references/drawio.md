# draw.io native XML and rendering

Use this adapter for native, editable `.drawio` files. diagrams.net also accepts several embedded or compressed forms, but uncompressed XML is the reviewable default unless the target requires another form.

Current mechanics belong to the official [file-format guide](https://www.drawio.com/docs/manual/editor/save-file-formats/), [XML export guide](https://www.drawio.com/docs/manual/export/export-to-xml/), [diagram-generation reference](https://www.drawio.com/docs/reference/diagram-generation/), and compatible diagrams.net editor or desktop application. Verify load-bearing behavior there instead of relying on a community skill.

## Native envelope

A directly authored file uses this hierarchy:

```xml
<mxfile>
  <diagram id="page-id" name="Page-1">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <!-- vertices and edges -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

Each page has one `diagram`. Within its graph, cell `0` is the root and cell `1` is the default layer. Keep every ID unique within that page's graph; root IDs may repeat on another page. XML-escape labels and attribute values.

## Cells and geometry

A normal vertex is an `mxCell` with `vertex="1"`, a valid parent, a style string, and child `mxGeometry` with `as="geometry"`:

```xml
<mxCell id="api" value="API" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="1">
  <mxGeometry x="320" y="120" width="160" height="64" as="geometry"/>
</mxCell>
```

An edge uses `edge="1"`, valid `source` and `target` IDs, and relative edge geometry:

```xml
<mxCell id="user-api" value="HTTPS" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;" edge="1" parent="1" source="user" target="api">
  <mxGeometry relative="1" as="geometry"/>
</mxCell>
```

Avoid four silent XML failure modes:

- Floating edges (such as sequence lifelines) that omit `source` or `target` must declare `<mxPoint as="sourcePoint"/>` or `<mxPoint as="targetPoint"/>` inside `<mxGeometry>`.
- Every edge `<mxCell>` must contain `<mxGeometry relative="1" as="geometry"/>`; a self-closing `<mxCell edge="1" .../>` silently fails to render.
- Keep `<mxCell id="1" parent="0"/>`; self-parenting `id="1"` to `parent="1"` hides the entire page.
- Include `html=1;` in `style` whenever `value` contains HTML tags (`<br>`, `<b>`); without it, tags render as literal text.

Use explicit coordinates when placement carries meaning. Keep peers aligned, leave routing gutters, and add waypoints only when automatic routing crosses unrelated content. Do not position edge labels as unrelated vertices.

## Pages, layers, and containers

- Use pages for distinct views, scenarios, or stable detail levels.
- Represent each layer as an `mxCell` under root `0`; place its visible cells under that layer.
- Use a container only when ownership, scope, trust, deployment, or movement as one unit matters.
- For child geometry relative to a container, preserve the parent ID and the coordinate convention expected by that shape; verify movement and resize behavior in the editor.
- Place an edge whose endpoints both live inside the same container under that innermost shared container's `id` (not `parent="1"`), so container moves and auto-layout keep the edge in the right coordinate frame; edges crossing out of all containers stay under `parent="1"` (or their layer).
- Keep boundaries behind their children and edges behind labels where the editor's paint order follows cell order.

Prefer built-in shapes when simple geometry communicates the role. Use library stencils only when the audience needs that visual vocabulary and the target editor has the library. Do not substitute a vendor icon for a textual identity the viewer must understand.

## Styling

Styles are semicolon-delimited `key=value` pairs. Apply one role consistently and end style strings with a semicolon. Keep important meaning redundant with a label, shape, or line pattern rather than color alone. Preserve the user's existing theme during edits unless the task includes restyling. Standalone titles and annotations use a text style (`text;html=1;strokeColor=none;fillColor=none;`) so they do not render as bordered or filled boxes over edges.

## Desktop CLI rendering and layout

Verify flags against the installed binary's `--help` first, since Desktop builds evolve. As a working baseline:

- On macOS, invoke the binary inside the `.app` bundle (`/Applications/draw.io.app/Contents/MacOS/draw.io`) rather than symlinking it outside the bundle (which breaks helper-app discovery). On Windows, the executable is `draw.io.exe` (with the dot).
- In headless or VM environments where Electron fails with a GPU error, pass `--disable-gpu`.
- To convert Mermaid into editable draw.io, prefer `draw.io -x -f xml -o out.drawio in.mmd` (avoid `--mermaid-image 1` unless a static image cell is requested), then run the XML checker, render, and report the conversion's loss ledger.
- For new XML diagrams or an authorized redesign, `draw.io -x -f xml --layout <verticalFlow|horizontalFlow|verticalTree|horizontalTree|radialTree|organic> -o f.drawio f.drawio` lays out geometry with ELK (a JSON array selects custom ELK options); never run it on a revision whose existing layout must be preserved.
- When orthogonal connectors cross unrelated nodes, `--layout libavoid` routes edges around obstacles while preserving vertex positions.
- Do not export `.mmd` directly to PNG with `-e`, and omit `-e` on draft PNGs used only for visual inspection.
- For a zero-install browser view fallback (subject to [the external-render boundary](../SKILL.md#preserve-native-sources-and-external-render-boundaries)), pass compressed XML via the `#R` URL fragment (not `#create=`): `encodeURIComponent(xml)` → raw deflate → base64 → `encodeURIComponent`, appended to `https://app.diagrams.net/#R` (very large diagrams exceed URL limits).

## Validation

Validate in layers:

1. Run the bundled XML checker (`--strict` turns warnings into errors):

   ```bash
   python3 "<skill-directory>/scripts/check_drawio.py" "<absolute-diagram.drawio>"
   ```

   It checks well-formed XML without DTD/entities, the `mxfile` / `diagram` / `mxGraphModel` / `root` envelope (also validating compressed `<diagram>` payloads and bare `<mxGraphModel>` with an advisory `WARN` recommending uncompressed XML when diffability matters), root cells `0` and `1`, unique IDs per page, resolving `parent`/`source`/`target` (or floating `sourcePoint`/`targetPoint`), non-empty vertex and edge geometry, container edge-parenting, and `html=1;` for HTML labels.
2. Open or export the file in a compatible diagrams.net tool without repair or data loss and inspect the rendered output in the declared delivery mode and at normal editing scale.
3. Reopen the saved file when editability, page/layer preservation, or container behavior is load-bearing and export alone does not prove it.

Do not delete the native source after export. A PNG, SVG, or PDF is delivery evidence or a companion, not a substitute for a requested editable `.drawio` file. If only step 1 is possible, report `DEGRADED`; structural XML validation is not visual proof.
