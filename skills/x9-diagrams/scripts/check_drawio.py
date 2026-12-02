#!/usr/bin/env python3
"""Validate an uncompressed .drawio XML file against the x9-diagrams draw.io contract.

Contract errors (XML structure, mxfile/diagram/mxGraphModel/root envelope, root
cells 0 and 1, unique IDs per page, parent/source/target resolution, non-empty
vertex and edge geometry) exit 1. Advisory findings (HTML tags in labels without
html=1, edges whose endpoints share a container but are parented outside it,
missing diagram id/name) are reported as WARN lines; --strict turns warnings
into errors. Exit 2 means the input could not be read, was too large, or was
rejected before parsing (DTD or entity declarations).
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.parsers import expat

MAX_INPUT_BYTES = 20 * 1024 * 1024

_HTML_TAG_RE = re.compile(
    r"<\s*/?\s*(?:br|b|i|u|s|sub|sup|div|span|p|font|strong|em|code|ul|ol|li|hr|table|tr|td|th)\b[^>]*>",
    re.IGNORECASE,
)


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _check_safe_xml(data: bytes) -> str | None:
    """Reject DTD and entity declarations before ElementTree parses the input."""
    found: list[str] = []

    def reject_doctype(
        doctype_name: str,
        system_id: str | None,
        public_id: str | None,
        has_internal_subset: bool,
    ) -> None:
        found.append("DOCTYPE declaration is not allowed in .drawio XML")

    def reject_entity(*_args: object) -> None:
        found.append("entity declaration is not allowed in .drawio XML")

    parser = expat.ParserCreate()
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.EntityDeclHandler = reject_entity
    parser.UnparsedEntityDeclHandler = reject_entity
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        # Preserve any DTD/entity rejection seen before the parse error;
        # otherwise let ElementTree report malformed XML uniformly below.
        return found[0] if found else None
    return found[0] if found else None


def _parse_style(style: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for part in style.split(";"):
        token = part.strip()
        if not token:
            continue
        if "=" in token:
            key, value = token.split("=", 1)
            result[key.strip()] = value.strip()
        else:
            result[token] = ""
    return result


def _parse_positive_float(raw: str | None) -> float | None:
    if raw is None or not raw.strip():
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    return value


def _ancestors(cell_id: str, parents: dict[str, str | None]) -> list[str]:
    """Return ancestors from immediate parent up to root, stopping on cycles."""
    chain: list[str] = []
    seen = {cell_id}
    current = parents.get(cell_id)
    while current is not None and current not in seen:
        seen.add(current)
        chain.append(current)
        current = parents.get(current)
    return chain


def _is_layer_or_root(cell_id: str, parents: dict[str, str | None]) -> bool:
    if cell_id == "0":
        return True
    return parents.get(cell_id) == "0"


def _validate_page(
    diagram: ET.Element,
    page_label: str,
    errors: list[str],
    warnings: list[str],
) -> None:
    models = [child for child in diagram if _local_name(child.tag) == "mxGraphModel"]
    if not models:
        body = (diagram.text or "").strip()
        if body:
            errors.append(
                f"{page_label}: compressed or encoded <diagram> content cannot be validated; "
                "use uncompressed <mxGraphModel> XML"
            )
        else:
            errors.append(f"{page_label}: missing <mxGraphModel>")
        return
    if len(models) > 1:
        errors.append(f"{page_label}: expected one <mxGraphModel>, found {len(models)}")
    model = models[0]

    roots = [child for child in model if _local_name(child.tag) == "root"]
    if not roots:
        errors.append(f"{page_label}: missing <root> inside <mxGraphModel>")
        return
    root = roots[0]

    # Collect cells, including <object>/<UserObject> wrappers around <mxCell>.
    cells: list[tuple[str | None, ET.Element, str | None]] = []
    for child in root:
        tag = _local_name(child.tag)
        if tag == "mxCell":
            cells.append((child.get("id"), child, child.get("value")))
        elif tag in ("object", "UserObject"):
            inner = next((c for c in child if _local_name(c.tag) == "mxCell"), None)
            if inner is None:
                errors.append(
                    f"{page_label}: <{tag} id={child.get('id')!r}> has no child <mxCell>"
                )
                continue
            cell_id = child.get("id") or inner.get("id")
            label = child.get("label")
            if label is None:
                label = inner.get("value")
            cells.append((cell_id, inner, label))

    seen_ids: set[str] = set()
    cell_by_id: dict[str, ET.Element] = {}
    parents: dict[str, str | None] = {}
    vertices: set[str] = set()

    for idx, (cell_id, cell, _label) in enumerate(cells):
        if not cell_id:
            errors.append(f"{page_label}: mxCell #{idx + 1} is missing an id attribute")
            continue
        if cell_id in seen_ids:
            errors.append(f"{page_label}: duplicate cell id {cell_id!r}")
            continue
        seen_ids.add(cell_id)
        cell_by_id[cell_id] = cell
        parents[cell_id] = cell.get("parent")
        if cell.get("vertex") == "1":
            vertices.add(cell_id)

    if "0" not in cell_by_id:
        errors.append(f"{page_label}: missing root cell id='0'")
    elif parents.get("0") is not None:
        errors.append(f"{page_label}: root cell id='0' must not declare a parent")

    if "1" not in cell_by_id:
        errors.append(f"{page_label}: missing default layer cell id='1'")
    elif parents.get("1") != "0":
        errors.append(
            f"{page_label}: default layer cell id='1' must have parent='0' "
            f"(found {parents.get('1')!r})"
        )

    # Validate parents, cycles, geometry, endpoints, and styles.
    for cell_id, cell, label in cells:
        if not cell_id or cell_by_id.get(cell_id) is not cell:
            continue

        parent_id = cell.get("parent")
        if cell_id != "0":
            if not parent_id:
                errors.append(f"{page_label}: cell {cell_id!r} is missing a parent attribute")
            elif parent_id == cell_id:
                errors.append(f"{page_label}: cell {cell_id!r} cannot be its own parent")
            elif parent_id not in cell_by_id:
                errors.append(
                    f"{page_label}: cell {cell_id!r} references missing parent {parent_id!r}"
                )
            else:
                # Cycle detection.
                visited = {cell_id}
                cur: str | None = parent_id
                while cur is not None:
                    if cur in visited:
                        errors.append(f"{page_label}: parent cycle involving cell {cell_id!r}")
                        break
                    visited.add(cur)
                    cur = parents.get(cur)

        is_vertex = cell.get("vertex") == "1"
        is_edge = cell.get("edge") == "1"
        if is_vertex and is_edge:
            errors.append(f"{page_label}: cell {cell_id!r} cannot be both vertex='1' and edge='1'")
        if (is_vertex or is_edge) and parent_id == "0":
            errors.append(
                f"{page_label}: cell {cell_id!r} cannot use root cell parent='0' directly; "
                "assign it to a layer (such as parent='1') or container"
            )

        geometries = [
            child
            for child in cell
            if _local_name(child.tag) == "mxGeometry" and child.get("as") == "geometry"
        ]

        if is_vertex:
            if not geometries:
                errors.append(
                    f"{page_label}: vertex {cell_id!r} is missing <mxGeometry as='geometry'>"
                )
            else:
                geom = geometries[0]
                if geom.get("relative") != "1":
                    w = _parse_positive_float(geom.get("width"))
                    h = _parse_positive_float(geom.get("height"))
                    if w is None or h is None:
                        warnings.append(
                            f"{page_label}: vertex {cell_id!r} has missing or non-positive "
                            "width/height in <mxGeometry>"
                        )

        if is_edge:
            if not geometries:
                errors.append(
                    f"{page_label}: edge {cell_id!r} is missing <mxGeometry as='geometry'> "
                    "(self-closing edge cells do not render)"
                )
            else:
                geom = geometries[0]
                point_roles = {
                    child.get("as")
                    for child in geom
                    if _local_name(child.tag) == "mxPoint"
                }
                source_id = cell.get("source")
                target_id = cell.get("target")

                if source_id is not None:
                    if source_id not in cell_by_id:
                        errors.append(
                            f"{page_label}: edge {cell_id!r} references missing source {source_id!r}"
                        )
                elif "sourcePoint" not in point_roles:
                    errors.append(
                        f"{page_label}: edge {cell_id!r} has neither source attribute nor "
                        "<mxPoint as='sourcePoint'>"
                    )

                if target_id is not None:
                    if target_id not in cell_by_id:
                        errors.append(
                            f"{page_label}: edge {cell_id!r} references missing target {target_id!r}"
                        )
                elif "targetPoint" not in point_roles:
                    errors.append(
                        f"{page_label}: edge {cell_id!r} has neither target attribute nor "
                        "<mxPoint as='targetPoint'>"
                    )

                # Container edge-parenting invariant: if both endpoints live in a
                # shared container (not a layer/root), the edge should belong to
                # the innermost shared container.
                if (
                    source_id in vertices
                    and target_id in vertices
                    and parent_id in cell_by_id
                ):
                    src_anc = [
                        a
                        for a in _ancestors(source_id, parents)
                        if not _is_layer_or_root(a, parents)
                    ]
                    tgt_anc_set = {
                        a
                        for a in _ancestors(target_id, parents)
                        if not _is_layer_or_root(a, parents)
                    }
                    shared_container = next((a for a in src_anc if a in tgt_anc_set), None)
                    if shared_container is not None and parent_id != shared_container:
                        edge_anc = _ancestors(cell_id, parents)
                        if shared_container not in edge_anc:
                            warnings.append(
                                f"{page_label}: edge {cell_id!r} connects {source_id!r} and "
                                f"{target_id!r} inside container {shared_container!r}, but has "
                                f"parent={parent_id!r}; set parent={shared_container!r} so moves "
                                "and auto-layout keep the edge's coordinate frame"
                            )

        if label and _HTML_TAG_RE.search(label):
            style_map = _parse_style(cell.get("style") or "")
            if style_map.get("html") != "1":
                warnings.append(
                    f"{page_label}: cell {cell_id!r} has HTML tags in its label without "
                    "html=1; in style (tags will render as literal text)"
                )


def validate_drawio(source: str | bytes) -> tuple[list[str], list[str]]:
    """Validate uncompressed .drawio XML and return (errors, warnings)."""
    data = source.encode("utf-8") if isinstance(source, str) else source
    errors: list[str] = []
    warnings: list[str] = []

    unsafe = _check_safe_xml(data)
    if unsafe is not None:
        return [unsafe], []

    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        return [f"XML parse error: {exc}"], []

    if _local_name(root.tag) != "mxfile":
        return [f"root element must be <mxfile>, found <{_local_name(root.tag)}>"], []

    diagrams = [child for child in root if _local_name(child.tag) == "diagram"]
    if not diagrams:
        return ["<mxfile> must contain at least one <diagram> page"], []

    seen_diagram_ids: set[str] = set()
    for index, diagram in enumerate(diagrams, start=1):
        diag_id = diagram.get("id")
        diag_name = diagram.get("name")
        page_label = f"page {index}" + (f" ({diag_name})" if diag_name else "")
        if not diag_id:
            warnings.append(f"{page_label}: <diagram> is missing an id attribute")
        elif diag_id in seen_diagram_ids:
            errors.append(f"{page_label}: duplicate <diagram> id {diag_id!r}")
        else:
            seen_diagram_ids.add(diag_id)
        if not diag_name:
            warnings.append(f"{page_label}: <diagram> is missing a name attribute")

        _validate_page(diagram, page_label, errors, warnings)

    return errors, warnings


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("drawio", type=Path, help="uncompressed .drawio XML file to check")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat WARN findings as errors",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        with args.drawio.open("rb") as handle:
            data = handle.read(MAX_INPUT_BYTES + 1)
    except FileNotFoundError:
        print(f"ERROR: file not found: {args.drawio}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"ERROR: cannot read {args.drawio}: {error}", file=sys.stderr)
        return 2
    if len(data) > MAX_INPUT_BYTES:
        print(f"ERROR: {args.drawio} is larger than {MAX_INPUT_BYTES} bytes", file=sys.stderr)
        return 2

    unsafe = _check_safe_xml(data)
    if unsafe is not None:
        print(f"ERROR: {unsafe}", file=sys.stderr)
        return 2

    errors, warnings = validate_drawio(data)
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    if errors or (args.strict and warnings):
        return 1
    print(f"OK: {args.drawio} ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
