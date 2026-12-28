#!/usr/bin/env python3
"""Regression tests for validate_html.py."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from validate_html import main, validate_pair


SOURCE = "https://example.com/source?item=1&view=full"


def valid_html(*, language: str = "en") -> str:
    return f"""<!doctype html>
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Checked research</title>
  <style>
    :root {{ color-scheme: light; }}
    @media (max-width: 760px) {{ main {{ width: 100%; }} }}
    @media print {{ nav {{ display: none; }} }}
  </style>
</head>
<body>
  <nav><a href="#finding">Finding</a></nav>
  <main id="finding">
    <h1>Checked finding</h1>
    <p><a href="{SOURCE.replace('&', '&amp;')}">Primary source</a></p>
  </main>
</body>
</html>
"""


class ValidateHtmlTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)
        self.markdown = self.directory / "report.md"
        self.html = self.directory / "report.html"
        self.markdown.write_text(f"[Primary source]({SOURCE})\n", encoding="utf-8")
        self.html.write_text(valid_html(), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def errors(self, *, language: str | None = "en") -> list[str]:
        return validate_pair(self.markdown, self.html, language=language)

    def test_accepts_valid_pair(self) -> None:
        self.assertEqual(self.errors(), [])

    def test_language_flag_is_optional_and_accepts_subtags(self) -> None:
        self.html.write_text(valid_html(language="ru-RU"), encoding="utf-8")
        self.assertEqual(self.errors(language=None), [])
        self.assertEqual(self.errors(language="ru"), [])
        self.assertEqual(self.errors(language="ru-RU"), [])
        self.assertTrue(any("html lang" in e for e in self.errors(language="en")))
        # CLI without --language passes
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main([str(self.markdown), str(self.html)])
        self.assertEqual(rc, 0)
        self.assertIn("PASS", out.getvalue())

    def test_rejects_invalid_or_missing_html_lang_without_flag(self) -> None:
        self.html.write_text(valid_html().replace('lang="en"', 'lang="bad tag!"'), encoding="utf-8")
        self.assertTrue(any("BCP 47" in e for e in self.errors(language=None)))

    def test_accepts_entity_like_parameters_and_sk_slugs(self) -> None:
        for source in (
            "https://example.com/p?a=1&region=ru&currency=usd",
            # Split so the repository secret scan does not flag the slug itself.
            "https://example.com/news/sk-" "hynix-reports-record-quarterly-profit",
        ):
            with self.subTest(source=source):
                self.markdown.write_text(f"[Primary source]({source})\n", encoding="utf-8")
                self.html.write_text(
                    valid_html().replace(SOURCE.replace("&", "&amp;"), source.replace("&", "&amp;")),
                    encoding="utf-8",
                )
                self.assertEqual(self.errors(), [])

    def test_rejects_wrong_language(self) -> None:
        self.assertTrue(any("html lang" in error for error in self.errors(language="ru")))

    def test_rejects_unresolved_anchor(self) -> None:
        self.html.write_text(
            valid_html().replace('href="#finding"', 'href="#missing"'),
            encoding="utf-8",
        )
        self.assertTrue(
            any("unresolved internal anchors" in error for error in self.errors())
        )

    def test_rejects_external_runtime_asset(self) -> None:
        self.html.write_text(
            valid_html().replace("</head>", '<script src="app.js"></script></head>'),
            encoding="utf-8",
        )
        self.assertTrue(any("<script>" in error for error in self.errors()))

    def test_rejects_svg_resource_dependencies_and_refresh(self) -> None:
        for fragment in (
            '<svg><image href="https://example.invalid/pixel.png"></image></svg>',
            '<svg><use xlink:href="other.svg#icon"></use></svg>',
            '<svg><feImage href="//example.invalid/pixel.png"></feImage></svg>',
            '<meta http-equiv=" Refresh " content="0;url=https://example.invalid/">',
            '<svg><image href="#local"><set attributeName="href" to="https://example.invalid/pixel.png"></set></image></svg>',
            '<svg><image href="#local"><animate attributeName="href" values="#local;https://example.invalid/pixel.png"></animate></image></svg>',
        ):
            with self.subTest(fragment=fragment):
                self.html.write_text(valid_html().replace("</head>", fragment + "</head>"))
                self.assertTrue(any("external/runtime" in error for error in self.errors()))

    def test_allows_local_svg_references_and_self_closing_svg_children(self) -> None:
        self.html.write_text(
            valid_html().replace(
                "</main>",
                '<svg viewBox="0 0 100 40"><defs><path id="icon" d="M0 0 L10 10" /></defs>'
                '<circle cx="20" cy="20" r="10" /><rect x="40" y="10" width="20" height="20" />'
                '<use href="#icon" xlink:href="#icon" fill="url(#icon)" '
                'style="filter:url(#icon)" /></svg></main>',
            )
        )
        self.assertEqual(self.errors(), [])

    def test_rejects_html_resource_attributes(self) -> None:
        for original, replacement in (
            ("</main>", '<input type="image" src="https://example.invalid/pixel.png"></main>'),
            ("</main>", '<input type="IMAGE" src="pixel.png"></main>'),
            ("<body>", '<body background="https://example.invalid/pixel.png">'),
            ("</main>", '<table background="pixel.png"><tr><td>Finding</td></tr></table></main>'),
            ('<html lang="en">', '<html lang="en" manifest="report.appcache">'),
            ("</main>", '<a href="https://example.com/source" ping="https://example.invalid/track">Source</a></main>'),
        ):
            with self.subTest(replacement=replacement):
                self.html.write_text(valid_html().replace(original, replacement), encoding="utf-8")
                self.assertTrue(any("external/runtime" in error for error in self.errors()))

    def test_rejects_svg_presentation_resource_dependencies(self) -> None:
        for attribute in ("fill", "filter", "cursor"):
            with self.subTest(attribute=attribute):
                self.html.write_text(
                    valid_html().replace(
                        "</main>",
                        f'<svg><path {attribute}="url(https://example.invalid/resource.svg#item)" /></svg></main>',
                    ),
                    encoding="utf-8",
                )
                self.assertTrue(any("external/runtime" in error for error in self.errors()))

    def test_duplicate_attributes_cannot_hide_resource_or_refresh(self) -> None:
        for fragment in (
            '<svg><image href="https://example.invalid/pixel.png" href="#local"></image></svg>',
            '<meta http-equiv="refresh" http-equiv="ignored" content="0;url=https://example.invalid/">',
        ):
            with self.subTest(fragment=fragment):
                self.html.write_text(valid_html().replace("</head>", fragment + "</head>"))
                self.assertTrue(any("duplicate attributes" in error for error in self.errors()))

    def test_rejects_missing_markdown_source(self) -> None:
        self.html.write_text(
            valid_html().replace(SOURCE.replace("&", "&amp;"), "https://example.com"),
            encoding="utf-8",
        )
        self.assertTrue(
            any("missing Markdown source URLs" in error for error in self.errors())
        )

    def test_tight_markdown_table_pipe_url_extraction(self) -> None:
        table_url = "https://example.com/plan-a"
        self.markdown.write_text(
            f"| Plan | Source | Price |\n|---|---|---|\n| A |{table_url}| 5 |\n",
            encoding="utf-8",
        )
        self.html.write_text(valid_html(), encoding="utf-8")
        self.assertIn(f"HTML is missing Markdown source URLs: {table_url}", self.errors())
        self.html.write_text(
            valid_html().replace(SOURCE.replace("&", "&amp;"), table_url),
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])

    def test_excludes_frontmatter_html_comments_and_update_log_urls(self) -> None:
        self.markdown.write_text(
            "---\n"
            "title: Test\n"
            "source: https://example.invalid/frontmatter-only\n"
            "---\n\n"
            f"[Primary source]({SOURCE})\n\n"
            "<!-- draft note https://example.invalid/comment-only -->\n\n"
            "## Update log\n\n"
            "- Replaced superseded link https://example.invalid/old-dead-url\n\n"
            "## История обновлений\n\n"
            "- Заменена устаревшая ссылка https://example.invalid/old-ru-url\n",
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])

    def test_css_allows_level4_and_mobile_first_and_ignores_comments(self) -> None:
        # Level 4 media query & mobile-first pass cleanly
        for media_rule in (
            "@media (width <= 40rem) { main { width: 100%; } }",
            "@media (min-width: 48rem) { main { max-width: 46rem; } }",
            "",
        ):
            with self.subTest(media_rule=media_rule):
                self.html.write_text(
                    valid_html().replace("@media (max-width: 760px) { main { width: 100%; } }", media_rule),
                    encoding="utf-8",
                )
                self.assertEqual(self.errors(), [])

        # Commented-out color-scheme: light or print must fail
        self.html.write_text(
            valid_html().replace(
                ":root { color-scheme: light; }",
                "/* :root { color-scheme: light; } */",
            ),
            encoding="utf-8",
        )
        self.assertTrue(any("color-scheme: light" in e for e in self.errors()))

        self.html.write_text(
            valid_html().replace(
                ":root { color-scheme: light; }",
                ":root { color-scheme: light dark; }",
            ),
            encoding="utf-8",
        )
        self.assertTrue(any("color-scheme: light" in e for e in self.errors()))

        self.html.write_text(
            valid_html().replace(
                "@media print { nav { display: none; } }",
                "/* @media print { nav { display: none; } } */",
            ),
            encoding="utf-8",
        )
        self.assertTrue(any("print rules" in e for e in self.errors()))

    def test_requires_bare_source_urls(self) -> None:
        source = "https://example.com/article_(research)?item=1&view=full"
        for text in (
            f"Primary source: {source}\n",
            f"Primary source: ({source}).\n",
            f"- Primary source: {source};\n",
            f"- Primary source:\n\n    {source}\n",
            f"> Primary source:\n    {source}\n",
            f"**{source}**\n",
            f"**({source})**\n",
            f"(**{source}**)\n",
            f"*{source}*\n",
            f"_{source}_\n",
            f"__{source}__\n",
            f"~~{source}~~\n",
        ):
            with self.subTest(text=text):
                self.markdown.write_text(text, encoding="utf-8")
                self.html.write_text(valid_html(), encoding="utf-8")
                self.assertIn(f"HTML is missing Markdown source URLs: {source}", self.errors())
                self.html.write_text(
                    valid_html().replace(SOURCE.replace("&", "&amp;"), source.replace("&", "&amp;")),
                    encoding="utf-8",
                )
                self.assertEqual(self.errors(), [])

    def test_isolated_backticks_cannot_hide_sources_in_later_blocks(self) -> None:
        literal = "A literal backtick: `."
        for source in (SOURCE, f"[Source]({SOURCE})"):
            for opening, before, after in (
                (literal, "\n\n", "\n\n"),
                (literal, "\n# Sources\n", "\n# Other\n"),
                (literal, "\n- Source: ", "\n- Other: "),
                (literal, "\n1. Source: ", "\n1. Other: "),
                (literal, "\n\n2. Source: ", "\n\n2. Other: "),
                (literal, "\n> Source: ", "\n> Other: "),
                (literal, "\n>> Source: ", "\n> Other: "),
                (literal, "\n---\n", "\n---\n"),
                (literal, "\n-\n", "\n=\n"),
                ("1. " + literal, "\n2. ", "\n3. "),
                ("1. Outer:\n   1. " + literal, "\n   2. ", "\n   3. "),
            ):
                with self.subTest(source=source, opening=opening, before=before, after=after):
                    text = f"{opening}{before}{source}{after}Another literal backtick: `.\n"
                    self.markdown.write_text(text, encoding="utf-8")
                    self.html.write_text(
                        valid_html().replace(SOURCE.replace("&", "&amp;"), "https://example.com"),
                        encoding="utf-8",
                    )
                    self.assertIn(f"HTML is missing Markdown source URLs: {SOURCE}", self.errors())
                    self.html.write_text(valid_html(), encoding="utf-8")
                    self.assertEqual(self.errors(), [])

    def test_link_labels_are_not_additional_sources(self) -> None:
        for text in (
            f"[https://example.invalid/label]({SOURCE})\n",
            f"[Claim][https://example.invalid/label]\n\n[https://example.invalid/label]: {SOURCE}\n",
        ):
            with self.subTest(text=text):
                self.markdown.write_text(text, encoding="utf-8")
                self.assertEqual(self.errors(), [])

    def test_code_urls_are_not_source_links(self) -> None:
        for snippet in (
            "`https://example.invalid/example`",
            "``code ` https://example.invalid/example ``",
            "`code spanning\nhttps://example.invalid/example`",
            "Example `one\n2. https://example.invalid/example`",
            "1. Example `one\n   2. https://example.invalid/example`",
            "Example `one\n1. \nhttps://example.invalid/example`",
            "Example `one\n+ \nhttps://example.invalid/example`",
            "```python\nurl = 'https://example.invalid/example'\n```",
            "~~~text\n[Example](https://example.invalid/example)\n~~~",
            "    https://example.invalid/example\n",
            "> # Example\n    https://example.invalid/example\n",
            "# Example `https://example.invalid/example`\n",
            "- Example `https://example.invalid/example`\n",
            "> Example `https://example.invalid/example`\n",
            "- Example `wrapped\n  https://example.invalid/example`\n",
            "> Example `wrapped\n> https://example.invalid/example`\n",
            "> ```text\n> https://example.invalid/example\n> ```\n",
            ">     https://example.invalid/example\n",
            "- Example:\n\n      https://example.invalid/example\n",
            "```text\n<https://example.invalid/example>\n[example]: https://example.invalid/reference\n```",
        ):
            with self.subTest(snippet=snippet):
                self.markdown.write_text(f"[Source]({SOURCE})\n\n{snippet}\n", encoding="utf-8")
                self.assertEqual(self.errors(), [])

    def test_rejects_chat_citation_marker(self) -> None:
        self.html.write_text(
            valid_html().replace("Checked finding", "Checked finding turn1search2"),
            encoding="utf-8",
        )
        self.assertTrue(any("chat/tool citation" in error for error in self.errors()))

    def test_rejects_visible_placeholder_but_allows_td_tbd(self) -> None:
        self.html.write_text(
            valid_html().replace("Checked finding", "TODO: add the final finding"),
            encoding="utf-8",
        )
        self.assertTrue(any("placeholder token" in error for error in self.errors()))

        # Vendor-stated TBD in a table cell is allowed
        self.html.write_text(
            valid_html().replace("</main>", "<table><tr><th>Launch</th><td>TBD</td></tr></table></main>"),
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])

        # TODO inside a table cell is still rejected
        self.html.write_text(
            valid_html().replace("</main>", "<table><tr><td>TODO: fill price</td></tr></table></main>"),
            encoding="utf-8",
        )
        self.assertTrue(any("placeholder token" in error for error in self.errors()))

    def test_allows_todo_as_research_subject(self) -> None:
        self.html.write_text(
            valid_html().replace("Checked finding", "How TODO comments are indexed"),
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])

    def test_rejects_non_matching_pair(self) -> None:
        other = self.directory / "other.html"
        other.write_text(valid_html(), encoding="utf-8")
        errors = validate_pair(self.markdown, other, language="en")
        self.assertTrue(any("same basename" in error for error in errors))

    def test_preserves_source_url_with_parentheses(self) -> None:
        source = "https://example.com/article_(research)"
        self.markdown.write_text(f"[Source]({source})\n", encoding="utf-8")
        self.html.write_text(
            valid_html().replace(SOURCE.replace("&", "&amp;"), source),
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])

    def test_allows_non_runtime_link_metadata(self) -> None:
        self.html.write_text(
            valid_html().replace(
                "</head>",
                '<link rel="canonical" href="https://example.com/report"></head>',
            ),
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])

    def test_rejects_malformed_structure(self) -> None:
        self.html.write_text(
            valid_html().replace("</main>", "</section>"),
            encoding="utf-8",
        )
        self.assertTrue(
            any("does not match" in error for error in self.errors())
        )

    def test_rejects_self_closed_non_void_element_outside_svg(self) -> None:
        self.html.write_text(
            valid_html().replace("<h1>Checked finding</h1>", "<h1/>"),
            encoding="utf-8",
        )
        self.assertTrue(
            any("non-void element" in error for error in self.errors())
        )

    def test_rejects_nonlocal_css_dependencies(self) -> None:
        cases = [
            valid_html().replace("</style>", "body { background: url(//example.invalid/x.png); }</style>"),
            valid_html().replace("</style>", "body { background: url(x.png); }</style>"),
            valid_html().replace("<body>", '<body style="background:url(https://example.invalid/x.png)">'),
            valid_html().replace("</style>", r"body { background: u\72l(//example.invalid/x.png); }</style>"),
            valid_html().replace("</style>", 'body { background-image: image-set("https://example.invalid/x.png" 1x); }</style>'),
            valid_html().replace("</style>", "body { background-image: -webkit-image-set('x.png' 1x); }</style>"),
            valid_html().replace("</style>", r'body { background-image: -webkit-ima\67 e-set("//example.invalid/x.png" 1x); }</style>'),
            valid_html().replace("<body>", '<body style="background-image:IMAGE-SET(&quot;x.png&quot; 1x)">'),
        ]
        for candidate in cases:
            with self.subTest(candidate=candidate):
                self.html.write_text(candidate, encoding="utf-8")
                self.assertTrue(any("network dependency" in error for error in self.errors()))

    def test_requires_reference_definition_urls(self) -> None:
        for definition in (
            "[primary]: https://example.com/primary",
            "[primary]: <https://example.com/primary>",
            "[primary]:\n  https://example.com/primary",
        ):
            with self.subTest(definition=definition):
                self.markdown.write_text("[Claim][primary]\n\n" + definition + "\n", encoding="utf-8")
                self.assertTrue(any("https://example.com/primary" in error for error in self.errors()))
                self.html.write_text(
                    valid_html().replace(SOURCE.replace("&", "&amp;"), "https://example.com/primary"),
                    encoding="utf-8",
                )
                self.assertEqual(self.errors(), [])
                self.html.write_text(valid_html(), encoding="utf-8")

    def test_rejects_script_without_script_element(self) -> None:
        cases = [
            valid_html().replace("<body>", '<body onload="document.body.dataset.audit=1">'),
            valid_html().replace("</main>", '<a href="javascript:void(0)">Extra</a></main>'),
            valid_html().replace("</main>", '<a href="java&#10;script:void(0)">Extra</a></main>'),
        ]
        for candidate in cases:
            with self.subTest(candidate=candidate):
                self.html.write_text(candidate, encoding="utf-8")
                self.assertTrue(any("event handler" in e or "JavaScript URL" in e for e in self.errors()))

    def test_rejects_leaked_secrets_in_markdown_and_html_prose(self) -> None:
        # Assemble synthetic tokens dynamically so repository secret scanners stay clean.
        samples = [
            "Authorization: Bearer " + "a" * 24,
            "https://alice:" + "supersecret" + "@" + "example.invalid/private",
            "eyJ" + "a" * 12 + ".eyJ" + "b" * 12 + "." + "c" * 12,
            "AK" + "IA" + "0123456789ABCDEF",
            "gh" + "p_" + "a" * 36,
            "sk-" + "proj-" + "a" * 24,
            "xo" + "xb-" + "1234567890-abcdef",
            "-----BEGIN " + "RSA PRIVATE KEY-----",
        ]
        for sample in samples:
            with self.subTest(target="markdown", sample=sample[:12]):
                self.markdown.write_text(f"[Primary source]({SOURCE})\n\nLeaked: {sample}\n", encoding="utf-8")
                self.html.write_text(valid_html(), encoding="utf-8")
                self.assertTrue(any("Markdown contains a potential leaked secret" in e for e in self.errors()))
            with self.subTest(target="html", sample=sample[:12]):
                self.markdown.write_text(f"[Primary source]({SOURCE})\n", encoding="utf-8")
                self.html.write_text(valid_html().replace("Checked finding", f"Leaked: {sample}"), encoding="utf-8")
                self.assertTrue(any("HTML contains a potential leaked secret" in e for e in self.errors()))

    def test_rejects_token_bearing_source_urls(self) -> None:
        long_val = "abcdef1234567890"
        for signed_url in (
            "https://example.com/file.pdf?X-Amz-Signature=" + long_val,
            "https://example.com/doc?access_" + "token=abc123",
            "https://example.com/doc?sig=" + long_val,
            "https://example.com/callback#access_" + "token=" + long_val,
        ):
            with self.subTest(signed_url=signed_url):
                self.markdown.write_text(f"[Doc]({signed_url})\n", encoding="utf-8")
                self.html.write_text(
                    valid_html().replace(SOURCE.replace("&", "&amp;"), signed_url.replace("&", "&amp;")),
                    encoding="utf-8",
                )
                errors = self.errors()
                self.assertTrue(any("token or signature parameters" in e for e in errors))
                self.assertFalse(any(long_val in e for e in errors))

    def test_missing_url_diagnostic_never_echoes_secret_values(self) -> None:
        sentinel = "SYNTHETIC_" + "VAL_9876543210"
        for sensitive_url in (
            f"https://example.com/file.pdf?sig={sentinel}",
            f"https://example.com/file.pdf?X-Amz-Signature={sentinel}",
            f"https://alice:{sentinel}@example.invalid/private",
        ):
            with self.subTest(sensitive_url=sensitive_url[:32]):
                # URL is ONLY in Markdown (missing from HTML) to trigger missing-URL diagnostic
                self.markdown.write_text(
                    f"[Primary source]({SOURCE})\n\n[Sensitive]({sensitive_url})\n",
                    encoding="utf-8",
                )
                self.html.write_text(valid_html(), encoding="utf-8")
                out = io.StringIO()
                err = io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    rc = main([str(self.markdown), str(self.html)])
                self.assertEqual(rc, 1)
                combined = out.getvalue() + "\n" + err.getvalue()
                self.assertIn("missing Markdown source URLs", combined)
                self.assertNotIn(sentinel, combined)

    def test_allows_redacted_placeholders_benign_params_and_code_examples(self) -> None:
        fake_key = "sk-" + "proj-" + "a" * 24
        benign_url = "https://example.com/rates?token=arbitrum&session=keynote-2026&sid=track-12345"
        self.markdown.write_text(
            f"[Rates]({benign_url})\n\n"
            "Authorization: Bearer <REDACTED:TOKEN>\n\n"
            f"```text\nexample_key = {fake_key}\n```\n",
            encoding="utf-8",
        )
        self.html.write_text(
            valid_html()
            .replace(SOURCE.replace("&", "&amp;"), benign_url.replace("&", "&amp;"))
            .replace("</main>", f"<p>Authorization: Bearer &lt;REDACTED:TOKEN&gt;</p><pre><code>{fake_key}</code></pre></main>"),
            encoding="utf-8",
        )
        self.assertEqual(self.errors(), [])


if __name__ == "__main__":
    unittest.main()
