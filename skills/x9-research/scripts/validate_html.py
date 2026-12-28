#!/usr/bin/env python3
"""Validate deterministic parts of an x9-research Markdown/HTML pair."""

from __future__ import annotations

import argparse
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit


LANGUAGE_TAG = re.compile(r"^[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*$")
MARKDOWN_AUTOLINK = re.compile(r"<(https?://[^>\s]+)>")
PLACEHOLDER = re.compile(
    r"(?im)^\s*(?:TODO|TBD|FIXME|PLACEHOLDER)(?:\s*:.*)?\s*$"
    r"|\{\{[^}\n]*(?:TODO|TBD|FIXME|PLACEHOLDER)[^}\n]*\}\}"
    r"|\[\[[^\]\n]*(?:TODO|TBD|FIXME|PLACEHOLDER)[^\]\n]*\]\]"
)
# Inside table cells (<td>), bare "TBD" can report a real vendor-stated date/status.
TD_PLACEHOLDER = re.compile(
    r"(?im)^\s*(?:(?:TODO|FIXME|PLACEHOLDER)(?:\s*:.*)?|TBD\s*:\s*\S.*)\s*$"
    r"|\{\{[^}\n]*(?:TODO|TBD|FIXME|PLACEHOLDER)[^}\n]*\}\}"
    r"|\[\[[^\]\n]*(?:TODO|TBD|FIXME|PLACEHOLDER)[^\]\n]*\]\]"
)
CHAT_CITATION = re.compile(
    r"(?:turn\d+(?:search|fetch|view|open)\d+|cite[^]+|【\d+†[^】]+】)"
)
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "Bearer authorization token",
        re.compile(
            r"\bAuthorization\s*:\s*Bearer\s+(?!<REDACTED\b)[A-Za-z0-9._~+/=-]{16,}",
            re.IGNORECASE,
        ),
    ),
    (
        "URL credentials",
        re.compile(r"https?://[^/\s:@\"'<>]+:[^/\s@\"'<>]+@", re.IGNORECASE),
    ),
    (
        "JWT token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "GitHub token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    ),
    (
        "API secret key",
        # Keys contain a long unbroken run; hyphenated URL slugs (sk-hynix-...) do not.
        re.compile(r"\bsk-(?=[A-Za-z0-9_-]*[A-Za-z0-9]{16})[A-Za-z0-9_-]{20,}\b"),
    ),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("private key block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
)
SIGNED_URL_PARAMS = {
    "x-amz-signature",
    "x-amz-security-token",
    "x-amz-credential",
    "x-goog-signature",
    "access_token",
    "auth_token",
    "id_token",
    "api_key",
    "apikey",
    "secret",
}
LONG_TOKEN_URL_PARAMS = {
    "sig",
    "signature",
    "jwt",
}
REDACTED_VALUE = re.compile(r"^<REDACTED(?::[A-Za-z0-9_.-]+)?>$")
CSS_ESCAPE = re.compile(r"\\(?:([0-9a-fA-F]{1,6})[ \t\r\n\f]?|([^\r\n\f])|[\r\n\f]+)")
CSS_URL = re.compile(r"url\s*\(\s*([\"']?)(.*?)\1\s*\)", re.IGNORECASE | re.DOTALL)
YAML_FRONTMATTER = re.compile(r"\A---\r?\n[\s\S]*?\r?\n---(?:\r?\n|\Z)")
HTML_COMMENT = re.compile(r"<!--[\s\S]*?-->")
EXCLUDED_SECTION_HEADING = re.compile(
    r"^(?:update\s+log|changelog|revision\s+history|superseded(?:\s+(?:sources|links|claims))?"
    r"|история\s+обновлений|лог\s+обновлений|журнал\s+обновлений|устаревшие(?:\s+(?:источники|ссылки))?)\b",
    re.IGNORECASE,
)


def strip_css_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)


def css_has_dependency(css: str) -> bool:
    def decode(match: re.Match[str]) -> str:
        if match.group(1):
            point = int(match.group(1), 16)
            return chr(point) if 0 < point <= 0x10FFFF else "\ufffd"
        return match.group(2) or ""

    css = strip_css_comments(css)
    css = CSS_ESCAPE.sub(decode, css)
    # image-set also accepts bare string URLs; reports do not need this function.
    if re.search(r"@import\b|(?:-webkit-)?image-set\s*\(", css, re.IGNORECASE):
        return True
    return any(not match.group(2).strip().startswith("#") for match in CSS_URL.finditer(css))


# Resource-bearing attributes are unnecessary in the standalone report format.
# href/xlink:href remain separate so source anchors and local SVG references work.
RESOURCE_ATTRIBUTES = {
    "src", "srcset", "imagesrcset", "background", "poster", "data", "manifest",
    "code", "codebase", "classid", "archive", "ping",
}
CSS_RESOURCE_ATTRIBUTES = {
    "fill", "stroke", "filter", "clip-path", "mask", "marker", "marker-start",
    "marker-mid", "marker-end", "cursor", "color-profile",
}
FORBIDDEN_RUNTIME_TAGS = {
    "script",
    "img",
    "iframe",
    "embed",
    "object",
    "video",
    "audio",
    "source",
    # Declarative SVG animation can replace a safe fragment or style with a URL.
    "set",
    "animate",
    "animatecolor",
    "animatemotion",
    "animatetransform",
    "discard",
}
RUNTIME_LINK_RELATIONS = {
    "stylesheet",
    "preload",
    "modulepreload",
    "prefetch",
    "preconnect",
    "dns-prefetch",
    "icon",
    "manifest",
}
VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
}


class ReportParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: set[str] = set()
        self.tag_counts: dict[str, int] = {}
        self.open_tags: list[str] = []
        self.structure_errors: list[str] = []
        self.ids: set[str] = set()
        self.duplicate_ids: set[str] = set()
        self.hrefs: set[str] = set()
        self.internal_hrefs: list[str] = []
        self.html_language: str | None = None
        self.has_utf8 = False
        self.has_viewport = False
        self.runtime_dependencies: list[str] = []
        self.style_depth = 0
        self.code_depth = 0
        self.svg_depth = 0
        self.td_depth = 0
        self.style_chunks: list[str] = []
        self.inline_style_chunks: list[str] = []
        self.text_chunks: list[str] = []
        self.td_text_chunks: list[str] = []
        self.prose_chunks: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        self._handle_tag(tag, attrs)
        tag = tag.lower()
        if tag not in VOID_TAGS:
            self.open_tags.append(tag)
        if tag == "style":
            self.style_depth += 1
        if tag in {"code", "pre"}:
            self.code_depth += 1
        if tag == "svg":
            self.svg_depth += 1
        if tag == "td":
            self.td_depth += 1

    def handle_startendtag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        self._handle_tag(tag, attrs)
        lowered = tag.lower()
        if lowered not in VOID_TAGS and self.svg_depth == 0 and lowered != "svg":
            self.structure_errors.append(
                f"non-void element <{lowered}/> must use an explicit closing tag"
            )

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in VOID_TAGS:
            self.structure_errors.append(f"void element </{tag}> must not be closed")
        elif not self.open_tags:
            self.structure_errors.append(f"unexpected closing tag </{tag}>")
        elif self.open_tags[-1] != tag:
            self.structure_errors.append(
                f"closing tag </{tag}> does not match <{self.open_tags[-1]}>"
            )
        else:
            self.open_tags.pop()
        if tag == "style" and self.style_depth:
            self.style_depth -= 1
        if tag in {"code", "pre"} and self.code_depth:
            self.code_depth -= 1
        if tag == "svg" and self.svg_depth:
            self.svg_depth -= 1
        if tag == "td" and self.td_depth:
            self.td_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.style_depth:
            self.style_chunks.append(data)
        else:
            if self.td_depth:
                self.td_text_chunks.append(data)
            else:
                self.text_chunks.append(data)
            if not self.code_depth:
                self.prose_chunks.append(data)

    def _handle_tag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        tag = tag.lower()
        names = [name.lower() for name, _value in attrs]
        if len(names) != len(set(names)):
            self.structure_errors.append(f"duplicate attributes on <{tag}>")
        values = {name.lower(): value or "" for name, value in attrs}
        if values.get("style"):
            self.inline_style_chunks.append(values["style"])
        self.tags.add(tag)
        self.tag_counts[tag] = self.tag_counts.get(tag, 0) + 1

        element_id = values.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicate_ids.add(element_id)
            self.ids.add(element_id)

        if tag == "html":
            self.html_language = values.get("lang") or None

        if tag == "meta":
            if values.get("http-equiv", "").strip().lower() == "refresh":
                self.runtime_dependencies.append("<meta refresh>")
            if values.get("charset", "").lower() == "utf-8":
                self.has_utf8 = True
            if (
                values.get("http-equiv", "").lower() == "content-type"
                and "charset=utf-8" in values.get("content", "").lower()
            ):
                self.has_utf8 = True
            if (
                values.get("name", "").lower() == "viewport"
                and "width=device-width" in values.get("content", "").lower()
            ):
                self.has_viewport = True

        href = values.get("href")
        if tag == "a" and href:
            self.hrefs.add(href)
            if href.startswith("#"):
                self.internal_hrefs.append(href)

        for name, value in values.items():
            if name in RESOURCE_ATTRIBUTES and value.strip():
                self.runtime_dependencies.append(f"resource attribute {name} on <{tag}>")
            if name in CSS_RESOURCE_ATTRIBUTES and css_has_dependency(value):
                self.runtime_dependencies.append(f"CSS resource in {name} on <{tag}>")
            if name.startswith("on"):
                self.runtime_dependencies.append(f"event handler {name}")
            if name in {"href", "src", "action", "formaction", "xlink:href"}:
                normalized = value.translate(dict.fromkeys(map(ord, "\t\r\n"))).lstrip().lower()
                if normalized.startswith("javascript:"):
                    self.runtime_dependencies.append(f"JavaScript URL in {name}")
            if (
                name in {"href", "xlink:href"}
                and tag not in {"a", "link"}
                and value.strip()
                and not value.strip().startswith("#")
            ):
                self.runtime_dependencies.append(f"nonlocal {name} on <{tag}>")

        if tag in FORBIDDEN_RUNTIME_TAGS:
            self.runtime_dependencies.append(f"<{tag}>")
        if tag == "link" and (
            set(values.get("rel", "").lower().split()) & RUNTIME_LINK_RELATIONS
        ):
            self.runtime_dependencies.append("<link>")


def markdown_without_code(markdown: str) -> str:
    """Exclude code without letting inline spans cross Markdown blocks."""
    lines = []
    fence = None
    paragraph = False
    quote_depth = 0
    list_indents = []
    for line in markdown.splitlines(keepends=True):
        expanded = line.expandtabs(4)
        quote = re.match(r"^(?: {0,3}> ?)+", expanded)
        depth = quote[0].count(">") if quote else 0
        container = expanded[quote.end():] if quote else expanded
        indent = len(container) - len(container.lstrip(" "))
        if fence:
            char, length, margin, fence_quote = fence
            if depth == fence_quote and (not container.strip() or indent >= margin):
                if re.fullmatch(r" {0,3}" + re.escape(char) + r"{" + str(length) + r",}[ \t]*\n?", container[margin:]):
                    fence = None
                lines.append("\n")
                continue
            fence = None
        left_list_item = False
        if container.strip():
            while list_indents and indent < list_indents[-1]:
                list_indents.pop()
                left_list_item = True
        margin = list_indents[-1] if list_indents else 0
        content = container[margin:]
        item = re.match(r"^ {0,3}([-+*]|[0-9]{1,9}[.)])( +|$)", content)
        # Siblings start after leaving the previous item's content margin;
        # the paragraph-interruption restriction applies within a paragraph.
        if item and paragraph and not left_list_item and (
            not content[item.end():].strip()
            or (item[1][0].isdigit() and int(item[1][:-1]) != 1)
        ):
            item = None
        if item:
            margin += item.end()
            list_indents.append(margin)
            content = container[margin:]
        heading = bool(re.match(r"^ {0,3}#{1,6}(?:[ \t]|$)", content))
        separator = bool(
            re.fullmatch(r" {0,3}(?:(?:- *){3,}|(?:\* *){3,}|(?:_ *){3,})\s*", content)
            or (paragraph and re.fullmatch(r" {0,3}(?:-+|=+)\s*", content))
        )
        # A plain line can lazily continue quoted prose; headings and new list
        # items start blocks even when no blank line separates them.
        active_quote = depth or (quote_depth if paragraph and not (heading or separator or item) else 0)
        if heading or separator or item or active_quote != quote_depth:
            lines.append("\n")
        quote_depth = active_quote if container.strip() else 0
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)", content)
        if opening and not (opening[1][0] == "`" and "`" in opening[2]):
            fence = opening[1][0], len(opening[1]), margin, depth
            paragraph = False
            lines.append("\n\n")
        elif content.startswith("    ") and not paragraph:
            lines.append("\n\n")
        else:
            lines.append(line)
            if heading or separator:
                lines.append("\n")
            paragraph = bool(container.strip()) and not (heading or separator or re.match(r"^ {0,3}<", content))
    # Hard block boundaries above become blank lines. Soft line breaks within
    # the same paragraph, list item, or quote still permit real inline code.
    return re.sub(
        r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n)[\s\S])*?(?<!`)\1(?!`)",
        lambda match: " " * len(match[0]),
        "".join(lines),
    )


def strip_non_active_markdown(markdown_no_code: str) -> str:
    """Remove HTML comments and update-log/superseded sections from code-stripped Markdown."""
    cleaned = HTML_COMMENT.sub("", markdown_no_code)
    kept: list[str] = []
    skip_level: int | None = None
    for line in cleaned.splitlines(keepends=True):
        heading = re.match(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*\r?\n?$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip()
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and EXCLUDED_SECTION_HEADING.match(title):
                skip_level = level
                continue
        if skip_level is None:
            kept.append(line)
    return "".join(kept)


def decode_entities(url: str) -> str:
    # Markdown decodes only semicolon-terminated references; html.unescape also
    # rewrites query parameters such as &region= and &currency=.
    return re.sub(
        r"&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]*);",
        lambda match: unescape(match[0]),
        url,
    )


def extract_urls_from_prose(markdown_no_code: str) -> set[str]:
    markdown = markdown_no_code
    urls = {decode_entities(url) for url in MARKDOWN_AUTOLINK.findall(markdown)}
    # Mask destinations already parsed below before scanning plain prose. This
    # keeps Markdown destination delimiters out of bare URL candidates.
    bare_text = list(markdown)
    for match in MARKDOWN_AUTOLINK.finditer(markdown):
        bare_text[match.start():match.end()] = " " * len(match[0])
    definitions = list(re.finditer(
        r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*(?:\n[ \t]*)?", markdown
    ))
    positions = [match.end() for match in definitions]
    for match in definitions:
        bare_text[match.start():match.end()] = " " * len(match[0])
    cursor = 0
    while True:
        marker = markdown.find("](", cursor)
        if marker < 0:
            break
        positions.append(marker + 2)
        label_start = markdown.rfind("[", 0, marker)
        if label_start >= 0:
            bare_text[label_start:marker + 2] = " " * (marker + 2 - label_start)
        cursor = marker + 2
    for position in positions:
        while position < len(markdown) and markdown[position].isspace():
            position += 1

        if position < len(markdown) and markdown[position] == "<":
            end = markdown.find(">", position + 1)
            if end >= 0:
                candidate = markdown[position + 1 : end]
                if candidate.startswith(("http://", "https://")):
                    urls.add(decode_entities(candidate))
                bare_text[position:end + 1] = " " * (end + 1 - position)
            continue

        start = position
        depth = 0
        while position < len(markdown):
            char = markdown[position]
            if char == "\\" and position + 1 < len(markdown):
                position += 2
                continue
            if char == "(":
                depth += 1
            elif char == ")":
                if depth == 0:
                    break
                depth -= 1
            elif char.isspace() and depth == 0:
                break
            position += 1
        candidate = markdown[start:position].replace(r"\(", "(").replace(r"\)", ")")
        if candidate.startswith(("http://", "https://")):
            urls.add(decode_entities(candidate))
        bare_text[start:position] = " " * (position - start)
    for match in re.finditer(r"\[[^\]\n]*\]\[[^\]\n]*\]", markdown):
        bare_text[match.start():match.end()] = " " * len(match[0])
    bare_prose = "".join(bare_text)
    for match in re.finditer(r"https?://[^\s<>\"'`\[\]|]+", bare_prose):
        candidate = decode_entities(match[0])
        emphasis = re.search(r"(\*{1,3}|_{1,3}|~~)[({]*$", bare_prose[:match.start()])
        # Peel paired Markdown emphasis and surrounding sentence punctuation
        # in either nesting order, preserving balanced URL path parentheses.
        while candidate:
            previous = candidate
            candidate = candidate.rstrip(".,;:!?")
            if emphasis and candidate.endswith(emphasis[1]):
                candidate = candidate[:-len(emphasis[1])]
                emphasis = None
            if candidate and candidate[-1] in ")}":
                closing = candidate[-1]
                opening = {")": "(", "}": "{"}[closing]
                if candidate.count(closing) > candidate.count(opening):
                    candidate = candidate[:-1]
            if candidate == previous:
                break
        urls.add(candidate)
    return urls


def markdown_urls(markdown: str) -> set[str]:
    without_frontmatter = YAML_FRONTMATTER.sub("", markdown, count=1)
    active = strip_non_active_markdown(markdown_without_code(without_frontmatter))
    return extract_urls_from_prose(active)


def find_secret_leaks(text: str) -> list[str]:
    return sorted(
        {label for label, pattern in SECRET_PATTERNS if pattern.search(text)}
    )


def _flagged_params_for_url(url: str) -> list[str]:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"}:
        return []
    flagged: list[str] = []
    param_sources = [parsed.query]
    if "=" in parsed.fragment:
        param_sources.append(parsed.fragment)
    for raw_params in param_sources:
        for key, value in parse_qsl(raw_params, keep_blank_values=False):
            lowered = key.lower()
            stripped = value.strip()
            if not stripped or REDACTED_VALUE.fullmatch(stripped):
                continue
            if lowered in SIGNED_URL_PARAMS or (
                lowered in LONG_TOKEN_URL_PARAMS and len(stripped) >= 8
            ):
                if key not in flagged:
                    flagged.append(key)
    return flagged


def find_token_bearing_urls(urls: set[str]) -> list[str]:
    flagged: set[str] = set()
    for url in urls:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"}:
            continue
        host = parsed.hostname or parsed.netloc
        location = f"{host}{parsed.path}" or host
        for key in _flagged_params_for_url(url):
            flagged.add(f"{key} parameter on {location}")
    return sorted(flagged)


def redact_url_for_diagnostic(url: str) -> str:
    """Return URL safe for error output without ever echoing credentials or sensitive token values."""
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if parsed.port:
        host = f"{host}:{parsed.port}"
    location = f"{parsed.scheme}://{host}{parsed.path}" if parsed.scheme and host else "<redacted-url>"
    reasons: list[str] = []
    if parsed.username is not None or parsed.password is not None:
        reasons.append("credentials")
    flagged_params = _flagged_params_for_url(url)
    if flagged_params:
        reasons.append("param: " + ", ".join(flagged_params))
    secret_hits = find_secret_leaks(url)
    if secret_hits and not reasons:
        reasons.append(", ".join(secret_hits))
    if reasons:
        return f"{location} (redacted: {'; '.join(reasons)})"
    return url


def _language_matches(actual: str, expected: str) -> bool:
    actual_norm = actual.lower()
    expected_norm = expected.lower()
    return actual_norm == expected_norm or actual_norm.startswith(expected_norm + "-")


def validate_pair(
    markdown_path: Path,
    html_path: Path,
    *,
    language: str | None = None,
) -> list[str]:
    errors: list[str] = []

    if language is not None and not LANGUAGE_TAG.fullmatch(language):
        errors.append(f"invalid BCP 47 language tag: {language!r}")
    if markdown_path.suffix.lower() != ".md":
        errors.append("Markdown path must end in .md")
    if html_path.suffix.lower() != ".html":
        errors.append("HTML path must end in .html")
    if markdown_path.stem != html_path.stem:
        errors.append("Markdown and HTML files must have the same basename")
    if markdown_path.parent.resolve() != html_path.parent.resolve():
        errors.append("Markdown and HTML files must be beside each other")
    if not markdown_path.is_file():
        errors.append(f"Markdown file does not exist: {markdown_path}")
    if not html_path.is_file():
        errors.append(f"HTML file does not exist: {html_path}")
    if errors:
        return errors

    try:
        markdown = markdown_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        errors.append("Markdown file is not valid UTF-8")
        return errors
    try:
        html = html_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        errors.append("HTML file is not valid UTF-8")
        return errors

    parser = ReportParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:  # HTMLParser can surface malformed entities.
        errors.append(f"HTML parsing failed: {exc}")
        return errors

    for required_tag in ("html", "head", "body"):
        count = parser.tag_counts.get(required_tag, 0)
        if count != 1:
            errors.append(f"expected exactly one <{required_tag}>, found {count}")
    errors.extend(parser.structure_errors)
    if parser.open_tags:
        errors.append("unclosed HTML elements: " + ", ".join(parser.open_tags))

    if not parser.html_language or not LANGUAGE_TAG.fullmatch(parser.html_language):
        errors.append(
            f"html lang must be a valid BCP 47 language tag, got {parser.html_language!r}"
        )
    elif language is not None and not _language_matches(parser.html_language, language):
        errors.append(
            f"html lang must match {language!r}, got {parser.html_language!r}"
        )
    if not parser.has_utf8:
        errors.append("missing UTF-8 meta declaration")
    if not parser.has_viewport:
        errors.append("missing viewport metadata with width=device-width")
    if parser.duplicate_ids:
        errors.append(f"duplicate ids: {', '.join(sorted(parser.duplicate_ids))}")

    unresolved = sorted(
        {
            unquote(href[1:])
            for href in parser.internal_hrefs
            if unquote(href[1:]) not in parser.ids
        }
    )
    if unresolved:
        errors.append(f"unresolved internal anchors: {', '.join(unresolved)}")

    if parser.runtime_dependencies:
        errors.append(
            "external/runtime asset tags are not allowed: "
            + ", ".join(sorted(set(parser.runtime_dependencies)))
        )

    css = "\n".join(parser.style_chunks)
    css_clean = strip_css_comments(css)
    if not css_clean.strip():
        errors.append("missing inline <style> rules")
    if not re.search(r"\bcolor-scheme\s*:\s*light(?:\s*!\s*important)?\s*(?:;|\}|$)", css_clean, re.IGNORECASE):
        errors.append("inline CSS must declare color-scheme: light")
    if not re.search(r"@media\b[^{]*\bprint\b", css_clean, re.IGNORECASE):
        errors.append("inline CSS must include print rules")
    if any(css_has_dependency(chunk) for chunk in [css, *parser.inline_style_chunks]):
        errors.append("inline CSS contains an external network dependency")

    if PLACEHOLDER.search("\n".join(parser.text_chunks)) or TD_PLACEHOLDER.search(
        "\n".join(parser.td_text_chunks)
    ):
        errors.append("HTML contains a placeholder token")
    if CHAT_CITATION.search(html):
        errors.append("HTML contains an accidental chat/tool citation marker")

    md_no_code = markdown_without_code(markdown)
    md_secret_leaks = find_secret_leaks(md_no_code)
    if md_secret_leaks:
        errors.append(
            "Markdown contains a potential leaked secret: "
            + ", ".join(md_secret_leaks)
        )
    html_secret_leaks = find_secret_leaks(
        "\n".join([*parser.prose_chunks, *sorted(parser.hrefs)])
    )
    if html_secret_leaks:
        errors.append(
            "HTML contains a potential leaked secret: "
            + ", ".join(html_secret_leaks)
        )

    without_frontmatter = YAML_FRONTMATTER.sub("", markdown, count=1)
    active_md_no_code = strip_non_active_markdown(
        markdown_without_code(without_frontmatter)
        if without_frontmatter != markdown
        else md_no_code
    )
    md_urls = extract_urls_from_prose(active_md_no_code)

    token_urls = find_token_bearing_urls(md_urls | parser.hrefs)
    if token_urls:
        errors.append(
            "source URLs contain token or signature parameters: "
            + ", ".join(token_urls)
        )

    # Older Python parsers also expand a bare "&region=" inside href values.
    missing_urls = sorted(
        redact_url_for_diagnostic(url)
        for url in md_urls
        if not {url, unescape(url)} & parser.hrefs
    )
    if missing_urls:
        errors.append(
            "HTML is missing Markdown source URLs: " + ", ".join(missing_urls)
        )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate an x9-research Markdown/HTML pair."
    )
    parser.add_argument(
        "--language",
        default=None,
        help="Optional expected BCP 47 language tag (accepts subtags like ru-RU for ru)",
    )
    parser.add_argument("markdown", type=Path)
    parser.add_argument("html", type=Path)
    args = parser.parse_args(argv)

    errors = validate_pair(args.markdown, args.html, language=args.language)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("PASS — research HTML pair is structurally valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
