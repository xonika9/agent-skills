#!/usr/bin/env python3
"""Validate the deterministic contract of an x9 architecture HTML report."""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


TAILWIND_URL = "https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4.3.3"
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@11.17.1/dist/mermaid.esm.min.mjs"
REQUIRED_SECTIONS = (
    "decision-question",
    "statuses",
    "conclusion",
    "evidence",
    "diagrams",
    "risks",
    "next-step",
)
CANONICAL_SECTION_ORDER = (
    "decision-question",
    "statuses",
    "conclusion",
    "comparison",
    "evidence",
    "diagrams",
    "risks",
    "next-step",
)
STATUS_ALLOWED_VALUES = {
    "method status": {"PASS", "DEGRADED", "BLOCKED"},
    "structure status": {"PASS", "PENDING", "NOT_PROVEN", "FAIL"},
    "render status": {"PASS", "DEGRADED", "NOT_PROVEN"},
}
STATUS_LABELS = tuple(STATUS_ALLOWED_VALUES)
MERMAID_START = re.compile(
    r"^\s*(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|"
    r"erDiagram|C4Context|C4Container|C4Component|architecture-beta)\b",
)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
UNSAFE_ELEMENTS = {
    "applet", "audio", "base", "button", "datalist", "dialog", "embed", "form",
    "math", "image", "animate", "animatecolor", "animatemotion", "animatetransform",
    "set", "foreignobject", "feimage", "discard",
    "frame", "frameset", "iframe", "img", "input", "object", "option", "optgroup", "select",
    "textarea", "video",
}
NETWORK_CAPABLE_ATTRIBUTES = {
    "action", "archive", "attributionsrc", "background", "cite", "classid", "codebase", "data",
    "dynsrc", "formaction", "href", "icon", "imagesrcset", "longdesc", "lowsrc", "manifest", "ping",
    "poster", "profile", "src", "srcset", "usemap", "xlink:href",
}
CSS_RESOURCE_ATTRIBUTES = {
    "fill", "stroke", "filter", "clip-path", "mask", "marker", "marker-start",
    "marker-mid", "marker-end", "cursor", "color-profile",
}
FALLBACK_CLASSES = {"mermaid-source", "diagram-text-equivalent"}
SVG_DRAWING_TAGS = {
    "path", "rect", "circle", "ellipse", "line", "polyline", "polygon",
    "text", "tspan", "g", "use",
}
MERMAID_MODULE_RE = re.compile(
    r'^\s*import\s+mermaid\s+from\s+(?P<q>["\'])'
    + re.escape(MERMAID_URL)
    + r'(?P=q)\s*;\s*mermaid\.initialize\(\s*(?P<cfg>\{[\s\S]*\})\s*\)\s*;?\s*$'
)
CSS_URL_RE = re.compile(r"url\s*\(\s*([\"']?)(.*?)\1\s*\)", re.IGNORECASE | re.DOTALL)
RESPONSIVE_MEDIA_RE = re.compile(
    r"@media\b(?P<cond>[^{]*)",
    re.IGNORECASE,
)
WIDTH_FEATURE_RE = re.compile(
    r"(?:"
    r"(?:min|max)-width\s*:\s*(?P<v1>-?\d+(?:\.\d+)?)(?:px|rem|em)\b"
    r"|width\s*(?:<=|>=|<|>)\s*(?P<v2>-?\d+(?:\.\d+)?)(?:px|rem|em)\b"
    r"|(?P<v3>-?\d+(?:\.\d+)?)(?:px|rem|em)\s*(?:<=|>=|<|>)\s*width\b"
    r")",
    re.IGNORECASE,
)
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
JS_TOKEN_RE = re.compile(
    r"""\s*(?:
        (?P<str>"(?:\\.|[^"\\\r\n])*"|'(?:\\.|[^'\\\r\n])*')
        |(?P<num>-?\d+(?:\.\d+)?)
        |(?P<ident>[A-Za-z_$][A-Za-z0-9_$-]*)
        |(?P<punct>[{}\[\]:,])
        |(?P<bad>.)
    )""",
    re.VERBOSE,
)


def class_set(attrs: dict[str, str]) -> set[str]:
    return set(attrs.get("class", "").split())


def allowed_anchor_href(value: str) -> bool:
    if not value or re.search(r"\s", value):
        return False
    if value.startswith("#"):
        return True
    if value.startswith("https://"):
        return len(value) > len("https://")
    if value.startswith("//"):
        return False
    if SCHEME_RE.match(value):
        return False
    # Relative repository path (e.g., src/app.ts, ./docs/adr.md#L10).
    return True


def normalized_mermaid_text(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")).strip()


def _valid_mermaid_config(cfg: str) -> bool:
    """Validate that mermaid.initialize(...) receives a static object with startOnLoad: true."""
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(cfg):
        match = JS_TOKEN_RE.match(cfg, pos)
        if not match:
            return False
        if match.end() == pos:
            break
        pos = match.end()
        kind = match.lastgroup
        if not kind or kind == "bad":
            return False
        tokens.append((kind, match.group(kind)))

    if not tokens or tokens[0] != ("punct", "{"):
        return False

    index = 0
    top_level_start_on_load = False

    def parse_value(depth: int) -> bool:
        nonlocal index
        if index >= len(tokens):
            return False
        kind, text = tokens[index]
        if kind == "str":
            if re.search(r"(?:(?:https?|ftp):)?//", text, re.IGNORECASE):
                return False
            index += 1
            return True
        if kind == "num":
            index += 1
            return True
        if kind == "ident" and text in {"true", "false", "null"}:
            index += 1
            return True
        if kind == "punct" and text == "{":
            return parse_object(depth + 1)
        if kind == "punct" and text == "[":
            return parse_array(depth + 1)
        return False

    def parse_array(depth: int) -> bool:
        nonlocal index
        index += 1  # consume '['
        if index < len(tokens) and tokens[index] == ("punct", "]"):
            index += 1
            return True
        while index < len(tokens):
            if not parse_value(depth):
                return False
            if index < len(tokens) and tokens[index] == ("punct", ","):
                index += 1
                if index < len(tokens) and tokens[index] == ("punct", "]"):
                    index += 1
                    return True
                continue
            if index < len(tokens) and tokens[index] == ("punct", "]"):
                index += 1
                return True
            return False
        return False

    def parse_object(depth: int) -> bool:
        nonlocal index, top_level_start_on_load
        index += 1  # consume '{'
        if index < len(tokens) and tokens[index] == ("punct", "}"):
            index += 1
            return True
        while index < len(tokens):
            if index >= len(tokens):
                return False
            kind, key_text = tokens[index]
            if kind not in {"ident", "str"}:
                return False
            key_name = key_text[1:-1] if kind == "str" else key_text
            index += 1
            if index >= len(tokens) or tokens[index] != ("punct", ":"):
                return False
            index += 1
            val_start = index
            if not parse_value(depth):
                return False
            if depth == 0 and key_name == "startOnLoad":
                if index == val_start + 1 and tokens[val_start] == ("ident", "true"):
                    top_level_start_on_load = True
            if index < len(tokens) and tokens[index] == ("punct", ","):
                index += 1
                if index < len(tokens) and tokens[index] == ("punct", "}"):
                    index += 1
                    return True
                continue
            if index < len(tokens) and tokens[index] == ("punct", "}"):
                index += 1
                return True
            return False
        return False

    return parse_object(0) and index == len(tokens) and top_level_start_on_load


def valid_mermaid_module(body: str) -> bool:
    match = MERMAID_MODULE_RE.fullmatch(body)
    if not match:
        return False
    return _valid_mermaid_config(match.group("cfg"))


def css_blocks(source: str) -> list[tuple[str, str]]:
    """Return bounded top-level CSS blocks."""
    blocks: list[tuple[str, str]] = []
    start = 0
    position = 0
    quote: str | None = None
    while position < len(source):
        character = source[position]
        if quote:
            if character == quote:
                quote = None
            position += 1
            continue
        if character in {'"', "'"}:
            quote = character
            position += 1
            continue
        if character != "{":
            position += 1
            continue

        prelude = source[start:position].strip()
        body_start = position + 1
        depth = 1
        position = body_start
        while position < len(source) and depth:
            character = source[position]
            if quote:
                if character == quote:
                    quote = None
            elif character in {'"', "'"}:
                quote = character
            elif character == "{":
                depth += 1
            elif character == "}":
                depth -= 1
            position += 1
        if depth:
            raise ValueError("unclosed CSS block")
        blocks.append((prelude, source[body_start : position - 1]))
        start = position
    if source[start:].strip():
        raise ValueError("unsupported CSS outside a block")
    return blocks


def css_declarations(body: str) -> list[tuple[str, str]]:
    """Split declarations without treating strings or function arguments as CSS."""
    declarations = []
    start = depth = 0
    quote = None
    for index, character in enumerate(body + ";"):
        if quote:
            if character == quote:
                quote = None
        elif character in {"'", '"'}:
            quote = character
        elif character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        elif character == ";" and depth == 0:
            name, separator, value = body[start:index].partition(":")
            if separator:
                declarations.append((name.strip().lower(), value.strip()))
            start = index + 1
    if quote or depth:
        raise ValueError("unclosed CSS declaration")
    return declarations


def _rightmost_compound(selector: str) -> str:
    """Extract the rightmost compound selector, stripping attribute/pseudo suffixes."""
    cleaned = re.sub(r"\[[^\]]*\]", "", selector)
    cleaned = re.sub(r":{1,2}[a-zA-Z][\w-]*(?:\([^)]*\))?", "", cleaned)
    parts = [part for part in re.split(r"[\s>+~]+", cleaned.strip()) if part]
    return parts[-1] if parts else ""


def compound_matches_node(selector: str, tag: str, attrs: dict[str, str]) -> bool:
    compound = _rightmost_compound(selector)
    if not compound:
        return False
    element = re.match(r"^[a-zA-Z][\w-]*", compound)
    ids = re.findall(r"#([\w-]+)", compound)
    classes = re.findall(r"\.([\w-]+)", compound)
    if not element and not ids and not classes:
        return compound == "*"
    if element and element[0].lower() != tag:
        return False
    if any(value != attrs.get("id") for value in ids):
        return False
    if not set(classes) <= class_set(attrs):
        return False
    return True


def selector_names(selector: str, class_name: str) -> bool:
    return bool(re.search(rf"\.{re.escape(class_name)}(?![\w-])", selector))


def _is_valid_responsive_media(prelude: str) -> bool:
    match = RESPONSIVE_MEDIA_RE.fullmatch(prelude.strip())
    if not match:
        return False
    cond = match.group("cond").strip()
    lowered = cond.lower()
    if re.search(r"\b(?:print|not\s+all)\b", lowered):
        return False
    widths = list(WIDTH_FEATURE_RE.finditer(cond))
    if not widths:
        return False
    for item in widths:
        raw = item.group("v1") or item.group("v2") or item.group("v3")
        if raw is None or float(raw) <= 0:
            return False
    return True


def responsive_hook_errors(css: str, *, has_tailwind: bool, has_diagram_container: bool) -> list[str]:
    """Check stylesheet well-formedness, responsive media presence (if no Tailwind), and diagram overflow."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found_responsive = has_tailwind
    found_overflow = not has_diagram_container
    try:
        for selector, body in css_blocks(css):
            if selector.startswith("@"):
                if _is_valid_responsive_media(selector):
                    # Ensure nested block parses cleanly too.
                    css_blocks(body)
                    found_responsive = True
                elif selector.lower().startswith("@media"):
                    css_blocks(body)
            else:
                if selector_names(selector, "diagram-container"):
                    for name, value in css_declarations(body):
                        value = re.sub(r"!\s*important\s*$", "", value, flags=re.I).strip().lower()
                        if (name == "overflow-x" and value == "auto") or (name == "overflow" and value.split()[:1] == ["auto"]):
                            found_overflow = True
    except ValueError:
        return ["stylesheet is not well-formed"]
    errors: list[str] = []
    if not found_responsive:
        errors.append("missing screen responsive @media width query (e.g. min-width, max-width, or width <=)")
    if not found_overflow:
        errors.append("missing rule: .diagram-container { overflow-x: auto }")
    return errors


def css_has_external_url(css: str) -> bool:
    compact = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    if re.search(r"@import\b|(?:-webkit-)?image-set\s*\(", compact, re.IGNORECASE):
        return True
    return any(not match.group(2).strip().startswith("#") for match in CSS_URL_RE.finditer(compact))


class ReportParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.counts: Counter[str] = Counter()
        self.viewports: list[tuple[dict[str, str], bool]] = []
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.ids: list[str] = []
        self.id_nodes: list[tuple[str, str]] = []
        self.section_stack: list[str] = []
        self.headings: list[tuple[int, str]] = []
        self.heading_level: int | None = None
        self.heading_parts: list[str] = []
        self.in_style = 0
        self.screen_style_count = 0
        self.styles: list[str] = []
        self.inline_styles: list[str] = []
        self.scripts: list[dict[str, str]] = []
        self.script_stack: list[dict[str, str]] = []
        self.network_attrs: list[tuple[str, str, str]] = []
        self.status_text: list[str] = []
        self.status_depth = 0
        self.has_status_dl = False
        self.status_pairs: list[tuple[str, str]] = []
        self.pending_status_label = ""
        self.status_term_parts: list[str] | None = None
        self.status_value_parts: list[str] | None = None
        self.tables: list[dict[str, object]] = []
        self.table_stack: list[dict[str, object]] = []
        self.figures: list[dict[str, object]] = []
        self.figure_stack: list[dict[str, object]] = []
        self.diagram_container_depths: list[int] = []
        self.has_diagram_container = False
        self.mermaid_source_stack: list[tuple[str, dict[str, object]]] = []
        self.mermaid_renderable_stack: list[tuple[str, dict[str, object]]] = []
        self.text_equivalent_stack: list[tuple[int, dict[str, object]]] = []
        self.svg_depth = 0
        self.svg_stack: list[dict[str, object]] = []
        self.repo_depth = 0
        self.repo_bad_tags: list[str] = []
        self.repo_evidence_count = 0
        self.attribute_stack: list[tuple[str, dict[str, str]]] = []
        self.fallback_ancestors: list[tuple[str, dict[str, str]]] = []

    def _process_start(self, tag: str, attrs: list[tuple[str, str | None]], *, self_closing: bool) -> None:
        tag = tag.lower()
        duplicates = sorted(name for name, count in Counter(name.lower() for name, _ in attrs).items() if count > 1)
        if duplicates:
            self.errors.append(f"duplicate attributes on <{tag}>: {', '.join(duplicates)}")
        values = {name.lower(): value or "" for name, value in attrs}
        self.counts[tag] += 1
        if self.repo_depth and tag not in {"pre", "code"}:
            self.repo_bad_tags.append(tag)

        in_svg = self.svg_depth > 0
        if self_closing and tag not in VOID and not in_svg and tag != "svg":
            # Non-void HTML element self-closed; allow handling cleanly without stack corruption.
            pass
        elif not self_closing and tag not in VOID:
            self.stack.append(tag)
            self.attribute_stack.append((tag, values))

        if tag == "svg":
            svg_info: dict[str, object] = {"has_content": False}
            if self.figure_stack and self.diagram_container_depths:
                self.figure_stack[-1]["svg_in_container"].append(svg_info)
            if not self_closing:
                self.svg_depth += 1
                self.svg_stack.append(svg_info)
        elif in_svg and tag in SVG_DRAWING_TAGS and self.svg_stack:
            self.svg_stack[-1]["has_content"] = True

        if tag == "style":
            if not self_closing:
                self.in_style += 1
            media = values.get("media", "").strip().lower()
            if media in {"", "all", "screen"}:
                self.screen_style_count += 1
            elif media != "print":
                self.errors.append("style blocks must apply to the screen or print")
            if values.get("type", "").strip().lower() not in {"", "text/css"}:
                self.errors.append("style blocks must use CSS")
        if tag in UNSAFE_ELEMENTS:
            self.errors.append(f"active or embedded element <{tag}> is not allowed")
        if tag == "meta" and values.get("name", "").strip().lower() == "viewport":
            self.viewports.append((values, "head" in self.stack))
        if tag == "meta" and values.get("http-equiv", "").strip().lower() == "refresh":
            self.errors.append("meta http-equiv=refresh is not allowed")
        for name, value in values.items():
            if name.startswith("on"):
                self.errors.append(f"event handler {name}= is not allowed")
            if value.strip().lower().startswith(("javascript:", "data:")):
                self.errors.append(f"unsafe URL in {name}=")
            if name in NETWORK_CAPABLE_ATTRIBUTES:
                self.network_attrs.append((tag, name, value))
            if name in CSS_RESOURCE_ATTRIBUTES and css_has_external_url(value):
                self.errors.append(f"external resource in {name}= on <{tag}> is not allowed")
            if name == "style":
                self.inline_styles.append(value)

        classes = class_set(values)
        if tag == "template":
            self.errors.append("inert template content is not allowed")
        if classes & FALLBACK_CLASSES:
            self.fallback_ancestors.extend(self.attribute_stack)
            if self_closing:
                self.fallback_ancestors.append((tag, values))
            for ancestor_tag, ancestor in self.attribute_stack:
                if "hidden" in ancestor or "hidden" in class_set(ancestor) or re.search(
                    r"(?:display\s*:\s*none|visibility\s*:\s*hidden)", ancestor.get("style", ""), re.I
                ):
                    self.errors.append(f"fallback ancestor <{ancestor_tag}> must remain visible")
        if classes & FALLBACK_CLASSES and ("hidden" in classes or "hidden" in values):
            self.errors.append("fallback content must not use the hidden class or attribute")
        if classes & FALLBACK_CLASSES and re.search(
            r"(?:display\s*:\s*none|visibility\s*:\s*hidden)", values.get("style", ""), re.IGNORECASE
        ):
            self.errors.append("fallback content must not be hidden inline")
        if tag == "code":
            for _, renderable in self.mermaid_renderable_stack:
                renderable["nested_code"] = True

        if "id" in values:
            self.ids.append(values["id"])
            self.id_nodes.append((values["id"], tag))
        if tag == "section" and not self_closing:
            self.section_stack.append(values.get("id", ""))
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and not self_closing:
            self.heading_level = int(tag[1])
            self.heading_parts = []
        if tag == "section" and values.get("id") == "statuses" and not self_closing:
            self.status_depth = 1
        elif self.status_depth and tag not in VOID and not self_closing:
            self.status_depth += 1
        if tag == "dl" and self.status_depth:
            self.has_status_dl = True
        if self.status_depth and tag == "dt" and not self_closing:
            self.status_term_parts = []
        if self.status_depth and tag == "dd" and not self_closing:
            self.status_value_parts = []

        if tag == "script":
            values["_body"] = ""
            self.scripts.append(values)
            if not self_closing:
                self.script_stack.append(values)
        if tag == "table":
            table = {
                "caption": False,
                "col_headers": 0,
                "row_headers": 0,
                "in_comparison": "comparison" in self.section_stack,
            }
            self.tables.append(table)
            if not self_closing:
                self.table_stack.append(table)
        elif self.table_stack and tag == "caption":
            self.table_stack[-1]["caption"] = True
        elif self.table_stack and tag == "th":
            scope = values.get("scope", "").lower()
            if scope == "col":
                self.table_stack[-1]["col_headers"] = int(self.table_stack[-1]["col_headers"]) + 1
            if scope == "row":
                self.table_stack[-1]["row_headers"] = int(self.table_stack[-1]["row_headers"]) + 1

        if tag == "figure" and "diagram" in class_set(values):
            figure: dict[str, object] = {
                "caption": False,
                "container": False,
                "source": [],
                "renderable": [],
                "svg_in_container": [],
                "fallback": [],
                "in_diagrams": "diagrams" in self.section_stack,
            }
            self.figures.append(figure)
            if not self_closing:
                self.figure_stack.append(figure)
        if self.figure_stack:
            figure = self.figure_stack[-1]
            if tag == "figcaption":
                figure["caption"] = True
            if "mermaid-source" in classes:
                source = {"parts": [], "outside_container": not self.diagram_container_depths}
                figure["source"].append(source)
                if not self_closing:
                    self.mermaid_source_stack.append((tag, source))
            if "mermaid" in classes:
                renderable = {
                    "parts": [],
                    "inside_container": bool(self.diagram_container_depths),
                    "nested_code": False,
                }
                figure["renderable"].append(renderable)
                if not self_closing:
                    self.mermaid_renderable_stack.append((tag, renderable))
            if "diagram-text-equivalent" in classes:
                equivalent = {"parts": [], "outside_container": not self.diagram_container_depths}
                figure["fallback"].append(equivalent)
                if not self_closing:
                    self.text_equivalent_stack.append((len(self.stack), equivalent))
            if "diagram-container" in classes and tag not in VOID and not self_closing:
                figure["container"] = True
                self.has_diagram_container = True
                self.diagram_container_depths.append(len(self.stack))

        if tag == "pre" and values.get("data-repository-evidence", "").lower() == "true" and not self_closing:
            self.repo_depth += 1
            self.repo_evidence_count += 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._process_start(tag, attrs, self_closing=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._process_start(tag, attrs, self_closing=True)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in VOID:
            self.errors.append(f"void element </{tag}> must not be closed")
        elif not self.stack:
            self.errors.append(f"unexpected closing tag </{tag}>")
        elif self.stack[-1] != tag:
            self.errors.append(f"closing tag </{tag}> does not match <{self.stack[-1]}>")
        else:
            self.stack.pop()
            self.attribute_stack.pop()
        if tag == "svg" and self.svg_depth:
            self.svg_depth -= 1
            if self.svg_stack:
                self.svg_stack.pop()
        if tag == "style" and self.in_style:
            self.in_style -= 1
        if tag == "script" and self.script_stack:
            self.script_stack.pop()
        if tag == "dt" and self.status_term_parts is not None:
            self.pending_status_label = "".join(self.status_term_parts).strip()
            self.status_term_parts = None
        if tag == "dd" and self.status_value_parts is not None:
            self.status_pairs.append((self.pending_status_label, "".join(self.status_value_parts).strip()))
            self.status_value_parts = None
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and self.heading_level:
            self.headings.append((self.heading_level, "".join(self.heading_parts).strip()))
            self.heading_level = None
            self.heading_parts = []
        if self.status_depth:
            self.status_depth -= 1
        if tag == "table" and self.table_stack:
            self.table_stack.pop()
        if self.mermaid_source_stack and self.mermaid_source_stack[-1][0] == tag:
            self.mermaid_source_stack.pop()
        if self.mermaid_renderable_stack and self.mermaid_renderable_stack[-1][0] == tag:
            self.mermaid_renderable_stack.pop()
        while self.text_equivalent_stack and self.text_equivalent_stack[-1][0] > len(self.stack):
            self.text_equivalent_stack.pop()
        while self.diagram_container_depths and self.diagram_container_depths[-1] > len(self.stack):
            self.diagram_container_depths.pop()
        if tag == "figure" and self.figure_stack:
            self.figure_stack.pop()
        if tag == "pre" and self.repo_depth:
            self.repo_depth -= 1
        if tag == "section" and self.section_stack:
            self.section_stack.pop()

    def handle_data(self, data: str) -> None:
        if self.in_style:
            self.styles.append(data)
        if self.script_stack:
            self.script_stack[-1]["_body"] += data
        if self.heading_level:
            self.heading_parts.append(data)
        if self.status_depth:
            self.status_text.append(data)
        if self.status_term_parts is not None:
            self.status_term_parts.append(data)
        if self.status_value_parts is not None:
            self.status_value_parts.append(data)
        for _, source in self.mermaid_source_stack:
            source["parts"].append(data)
        for _, renderable in self.mermaid_renderable_stack:
            renderable["parts"].append(data)
        for _, equivalent in self.text_equivalent_stack:
            equivalent["parts"].append(data)


def fallback_visibility_errors(css: str, ancestors: list[tuple[str, dict[str, str]]]) -> list[str]:
    errors: list[str] = []

    def visit(source: str) -> None:
        for selector, body in css_blocks(source):
            if selector.startswith("@"):
                if re.match(r"@media\s+print\b", selector, re.IGNORECASE):
                    continue
                if re.search(r"(?:^|[;{])\s*(?:display|visibility)\s*:\s*(?:none|hidden)\b", body, re.I):
                    visit(body)
                continue
            hidden = any(
                name in {"display", "visibility"}
                and re.fullmatch(r"(?:none|hidden)(?:\s*!\s*important)?", value, re.I)
                for name, value in css_declarations(body)
            )
            if hidden:
                for part in selector.split(","):
                    if any(compound_matches_node(part.strip(), tag, attrs) for tag, attrs in ancestors):
                        errors.append("fallback content or its ancestor must not be hidden by CSS")
                        break

    try:
        visit(css)
    except ValueError:
        errors.append("stylesheet is not well-formed")
    return errors


def css_contract_errors(css: str, inline_styles: list[str], fallback_ancestors: list[tuple[str, dict[str, str]]]) -> list[str]:
    errors: list[str] = []
    all_css = css + "\n" + "\n".join(inline_styles)
    if "\\" in all_css:
        errors.append("CSS must not contain backslash escapes")
    compact = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    if css_has_external_url(all_css):
        errors.append("CSS must not load resources or use url()/image-set()")
    errors.extend(fallback_visibility_errors(compact, fallback_ancestors))
    return errors


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    if path.suffix.lower() != ".html":
        return ["report path must end in .html"]
    try:
        source = path.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError):
        return [f"report does not exist: {path}"]
    except UnicodeDecodeError:
        return ["report is not valid UTF-8"]

    parser = ReportParser()
    try:
        parser.feed(source)
        parser.close()
    except Exception as exc:
        return [f"HTML parsing failed: {exc}"]
    errors.extend(parser.errors)
    if parser.stack:
        errors.append("unclosed HTML elements: " + ", ".join(parser.stack))
    for tag in ("html", "head", "body"):
        if parser.counts[tag] != 1:
            errors.append(f"expected exactly one <{tag}>, found {parser.counts[tag]}")
    if (
        len(parser.viewports) != 1
        or not parser.viewports[0][1]
        or parser.viewports[0][0].get("content", "").strip() != "width=device-width, initial-scale=1"
    ):
        errors.append("head must contain exactly one contract viewport meta element")
    if parser.counts["main"] != 1:
        errors.append(f"expected exactly one <main>, found {parser.counts['main']}")
    if parser.counts["h1"] != 1:
        errors.append(f"expected exactly one <h1>, found {parser.counts['h1']}")
    for previous, current in zip(parser.headings, parser.headings[1:]):
        if current[0] > previous[0] + 1:
            errors.append(f"heading level jumps from h{previous[0]} to h{current[0]}")
    duplicate_ids = sorted({item for item, count in Counter(parser.ids).items() if count > 1})
    if duplicate_ids:
        errors.append("duplicate IDs: " + ", ".join(duplicate_ids))

    for section in REQUIRED_SECTIONS:
        matching_nodes = [tag for identifier, tag in parser.id_nodes if identifier == section]
        if not matching_nodes:
            errors.append(f"missing required section #{section}")
        elif "section" not in matching_nodes:
            errors.append(f"required ID #{section} must be on a <section>")

    has_comparison_id = any(identifier == "comparison" for identifier, _ in parser.id_nodes)
    has_comparison_section = any(node == ("comparison", "section") for node in parser.id_nodes)
    if has_comparison_id and not has_comparison_section:
        errors.append("optional ID #comparison must be on a <section>")

    present_order_indices = [
        next(index for index, node in enumerate(parser.id_nodes) if node == (section, "section"))
        for section in CANONICAL_SECTION_ORDER
        if (section, "section") in parser.id_nodes
    ]
    if present_order_indices != sorted(present_order_indices):
        errors.append("required sections are not in contract order")

    status = " ".join(parser.status_text).casefold()
    if not parser.has_status_dl:
        errors.append("#statuses must contain a definition list")
    for label in STATUS_LABELS:
        if label not in status:
            errors.append(f"missing textual status label: {label}")
    for label, allowed in STATUS_ALLOWED_VALUES.items():
        values = [value.upper() for term, value in parser.status_pairs if term.casefold() == label]
        if len(values) != 1:
            errors.append(f"expected exactly one value for {label}, found {len(values)}")
        elif values[0] not in allowed:
            errors.append(f"{label} must have one of: {', '.join(sorted(allowed))}")
        elif label == "structure status" and values[0] == "FAIL":
            errors.append("structure status must not be FAIL when the report validates")

    if has_comparison_section:
        comparison_tables = [table for table in parser.tables if table["in_comparison"]]
        if not comparison_tables:
            errors.append("#comparison must contain a native table")
        elif not any(table["caption"] and table["col_headers"] and table["row_headers"] for table in comparison_tables):
            errors.append("comparison table needs caption, column headers, and row headers")

    tailwind_scripts = [script for script in parser.scripts if script.get("src") == TAILWIND_URL]
    if parser.screen_style_count == 0 and not tailwind_scripts:
        errors.append("report must include at least one screen-applicable <style> block")
    errors.extend(
        responsive_hook_errors(
            "\n".join(parser.styles),
            has_tailwind=bool(tailwind_scripts),
            has_diagram_container=parser.has_diagram_container,
        )
    )
    if parser.repo_bad_tags:
        errors.append("repository evidence contains unescaped HTML: " + ", ".join(sorted(set(parser.repo_bad_tags))))

    uses_mermaid = False
    for figure in parser.figures:
        if not figure["in_diagrams"]:
            errors.append("each figure.diagram must be inside #diagrams")
        if not figure["caption"] or not figure["container"]:
            errors.append("each .diagram figure needs figcaption and .diagram-container")
        fallback_text = " ".join("".join(item["parts"]).strip() for item in figure["fallback"])
        if any(not item["outside_container"] for item in figure["fallback"]):
            errors.append("diagram text equivalents must be outside .diagram-container")
        if not fallback_text:
            errors.append("each diagram needs a textual equivalent")

        svg_in_container = figure["svg_in_container"]
        has_valid_svg = any(item["has_content"] for item in svg_in_container)
        has_mermaid_parts = bool(figure["source"] or figure["renderable"])

        if svg_in_container and not has_mermaid_parts:
            if not has_valid_svg:
                errors.append("each inline SVG diagram must contain non-empty drawing content")
            continue

        uses_mermaid = True
        if len(figure["source"]) != 1:
            errors.append("each diagram needs exactly one Mermaid source")
        if len(figure["renderable"]) != 1:
            errors.append("each diagram needs exactly one Mermaid-renderable element")
        source_node = figure["source"][0] if len(figure["source"]) == 1 else None
        renderable_node = figure["renderable"][0] if len(figure["renderable"]) == 1 else None
        source_text = normalized_mermaid_text("".join(source_node["parts"])) if source_node else ""
        render_target = normalized_mermaid_text("".join(renderable_node["parts"])) if renderable_node else ""
        if not source_node or not source_node["outside_container"] or not source_text or not MERMAID_START.search(source_text):
            errors.append("each diagram needs one separately visible supported Mermaid source outside .diagram-container")
        if (
            not renderable_node
            or not renderable_node["inside_container"]
            or renderable_node["nested_code"]
            or not render_target
            or not MERMAID_START.search(render_target)
        ):
            errors.append("each diagram needs one non-empty valid Mermaid-renderable element inside .diagram-container")
        if source_text and render_target and source_text != render_target:
            errors.append("each Mermaid source must match its render target")
        if any(renderable["nested_code"] for renderable in figure["renderable"]):
            errors.append("Mermaid-renderable elements must not contain nested <code>")
        if any(not renderable["inside_container"] for renderable in figure["renderable"]):
            errors.append("Mermaid-renderable elements must be inside .diagram-container")

    diagram_figures = [figure for figure in parser.figures if figure["in_diagrams"]]
    if parser.counts["section"] and "diagrams" in parser.ids and not diagram_figures:
        errors.append("#diagrams must contain at least one .diagram figure")

    mermaid_scripts = [script for script in parser.scripts if script.get("type", "").lower() == "module"]
    expected_scripts = len(tailwind_scripts) + len(mermaid_scripts)
    if len(parser.scripts) != expected_scripts:
        errors.append("report must contain only approved Mermaid and optional Tailwind scripts")
    if len(tailwind_scripts) > 1 or any(
        script.get("type", "") not in {"", "text/javascript", "application/javascript"} for script in tailwind_scripts
    ):
        errors.append("Tailwind must use its exact pinned URL in one classic script")
    if uses_mermaid and len(mermaid_scripts) != 1:
        errors.append("Mermaid diagrams require one approved Mermaid module script")
    elif len(mermaid_scripts) > 1:
        errors.append("Mermaid must use at most one module script")
    if len(mermaid_scripts) == 1:
        mermaid_script = mermaid_scripts[0]
        body = mermaid_script.get("_body", "")
        if mermaid_script.get("src"):
            errors.append("Mermaid module must import the pinned ESM URL and initialize it")
        elif not valid_mermaid_module(body):
            errors.append("Mermaid module must import the pinned URL and call mermaid.initialize({ startOnLoad: true, ... })")
    for script in parser.scripts:
        body = script.get("_body", "")
        urls = re.findall(r"(?:(?:https?|ftp):)?//[^'\"\s)]+", body)
        imports = re.findall(r"\bimport\s*(?:[^'\";]*?\s+from\s+)?['\"]([^'\"]+)['\"]", body)
        if any(url != MERMAID_URL for url in urls) or any(url != MERMAID_URL for url in imports):
            errors.append("scripts must not reference unapproved external URLs")
    if parser.counts["link"]:
        errors.append("link elements are not allowed")
    for tag, name, value in parser.network_attrs:
        if tag == "script" and name == "src" and value == TAILWIND_URL:
            continue
        if tag == "a" and name == "href" and allowed_anchor_href(value):
            continue
        if tag != "a" and name in {"href", "xlink:href"} and value.strip().startswith("#"):
            continue
        errors.append(f"unapproved URI: {tag} {name}={value}")
    script_urls = [
        *[script.get("src", "") for script in parser.scripts],
        *[
            url
            for script in parser.scripts
            for url in re.findall(r"https?://[^'\"\s)]+", script.get("_body", ""))
        ],
    ]
    if any(re.search(r"(?:@|/)latest(?:[/?#]|$)", url, re.IGNORECASE) for url in script_urls):
        errors.append("latest aliases are not allowed")
    errors.extend(css_contract_errors("\n".join(parser.styles), parser.inline_styles, parser.fallback_ancestors))
    return errors


def main(argv: list[str] | None = None) -> int:
    argument_parser = argparse.ArgumentParser(description=__doc__)
    argument_parser.add_argument("report", type=Path)
    args = argument_parser.parse_args(argv)
    errors = validate(args.report)
    if errors:
        print("FAIL")
        for error in errors:
            print(f"- {error}")
        return 1
    print("PASS: report structure and safety contract validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
