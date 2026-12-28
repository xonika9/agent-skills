#!/usr/bin/env python3
"""Regression checks for the architecture report validator."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from validate_report import validate


VALIDATOR = Path(__file__).with_name("validate_report.py")
TAILWIND_URL = "https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4.3.3"
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@11.17.1/dist/mermaid.esm.min.mjs"
COMPARISON_TABLE = """<table class="comparison-table"><caption>Candidate comparison</caption><thead><tr><th scope="col">Criterion</th><th scope="col">Extract</th></tr></thead><tbody><tr><th scope="row">Coupling</th><td>Lower</td></tr></tbody></table>"""
INLINE_SVG_FIGURE = """<figure class="diagram"><figcaption>Dependency direction</figcaption><div class="diagram-container"><svg viewBox="0 0 240 80" role="img" aria-label="Client to Service"><rect x="10" y="20" width="80" height="40" /><path d="M90 40 L150 40" /><rect x="150" y="20" width="80" height="40" /></svg></div><p class="diagram-text-equivalent">Client depends on Service; no reverse dependency exists.</p></figure>"""


def diagram_figure(
    diagram: str,
    *,
    include_renderable: bool = True,
    renderable_in_container: bool = True,
    empty_renderable_inside: bool = False,
    extra_invalid_renderable: bool = False,
    renderable_with_code: bool = False,
    source_outside_container: bool = True,
    source_diagram: str | None = None,
    extra_source: bool = False,
    wrap_source_details: bool = False,
) -> str:
    renderable_contents = f"<code>{diagram}</code>" if renderable_with_code else diagram
    renderable = f'<pre class="mermaid">{renderable_contents}</pre>' if include_renderable else ""
    source = f'<pre class="mermaid-source"><code>{source_diagram if source_diagram is not None else diagram}</code></pre>'
    if wrap_source_details:
        source = f"<details><summary>Mermaid source</summary>{source}</details>"
    container_contents = ""
    outside_contents = ""
    if empty_renderable_inside:
        container_contents += '<pre class="mermaid"></pre>'
    if extra_invalid_renderable:
        container_contents += '<pre class="mermaid">not a Mermaid declaration</pre>'
    if renderable_in_container:
        container_contents += renderable
    else:
        outside_contents += renderable
    if source_outside_container:
        outside_contents += source
        if extra_source:
            outside_contents += source
    else:
        container_contents += source
    return f"""<figure class="diagram"><figcaption>Dependency direction</figcaption><div class="diagram-container">{container_contents}</div>{outside_contents}<p class="diagram-text-equivalent">Client depends on Service; no reverse dependency exists.</p></figure>"""


def report(
    *,
    tailwind: str | None = TAILWIND_URL,
    mermaid: str | None = MERMAID_URL,
    module_body: str | None = None,
    css: str | None = None,
    extra: str = "",
    extra_body: str = "",
    evidence: str = "const html = &lt;main&gt;safe&lt;/main&gt;;",
    diagram: str = "flowchart LR\n  A[Client] --> B[Service]",
    comparison: str | None = COMPARISON_TABLE,
    diagram_contents: str | None = None,
    method_status: str = "PASS",
    structure_status: str = "PASS",
) -> str:
    diagram_contents = diagram_figure(diagram) if diagram_contents is None else diagram_contents
    css_body = css if css is not None else (
        ".report-grid { display:grid; grid-template-columns: 2fr 1fr; }\n"
        ".diagram-container { overflow-x: auto; }\n"
        "@media (max-width: 600px) { .report-grid { grid-template-columns: 1fr; } .comparison-table { display:block; } }"
    )
    tailwind_tag = f'<script src="{tailwind}"></script>' if tailwind else ""
    if module_body is not None:
        mermaid_tag = f'<script type="module">{module_body}</script>'
    elif mermaid:
        mermaid_tag = f'<script type="module">import mermaid from "{mermaid}"; mermaid.initialize({{ startOnLoad: true }});</script>'
    else:
        mermaid_tag = ""
    comparison_section = (
        f'<section id="comparison"><h2>Comparison</h2>{comparison}</section>\n'
        if comparison is not None
        else ""
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
{css_body}
</style>{tailwind_tag}{mermaid_tag}{extra}</head>
<body><main class="report-grid"><h1>Architecture audit</h1>
<section id="decision-question"><h2>Decision question</h2><p>Which boundary should change?</p></section>
<section id="statuses"><h2>Status</h2><dl><dt>Method status</dt><dd>{method_status}</dd><dt>Structure status</dt><dd>{structure_status}</dd><dt>Render status</dt><dd>NOT_PROVEN</dd></dl></section>
<section id="conclusion"><h2>Conclusion</h2><p>Extract the adapter. Confidence: medium.</p></section>
{comparison_section}<section id="evidence"><h2>Evidence</h2><pre data-repository-evidence="true"><code>{evidence}</code></pre></section>
<section id="diagrams"><h2>Diagram</h2>{diagram_contents}</section>{extra_body}
<section id="risks"><h2>Risks</h2><p>More modules may increase coordination.</p></section>
<section id="next-step"><h2>Next step</h2><p>Plan the selected candidate.</p></section>
</main></body></html>"""


def run_cli(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(VALIDATOR), str(path)], text=True, capture_output=True)


def expect_valid(label: str, path: Path) -> None:
    errors = validate(path)
    if errors:
        raise AssertionError(f"{label}: expected PASS, got errors: {errors}")


def expect_invalid(label: str, path: Path, expected_substring: str) -> None:
    errors = validate(path)
    if not errors:
        raise AssertionError(f"{label}: expected FAIL containing {expected_substring!r}, got PASS")
    if not any(expected_substring in err for err in errors):
        raise AssertionError(
            f"{label}: expected error containing {expected_substring!r}, got: {errors}"
        )


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)

        # Positive cases
        passing_cases: dict[str, str] = {
            "valid report": report(),
            "valid report without optional Tailwind": report(tailwind=None),
            "mobile-first CSS min-width px": report(
                tailwind=None,
                css=".diagram-container { overflow-x: auto; }\n@media (min-width: 768px) { .report-grid { grid-template-columns: 2fr 1fr; } }",
            ),
            "mobile-first CSS min-width rem": report(
                tailwind=None,
                css=".diagram-container { overflow-x: auto; }\n@media (min-width: 48rem) { .report-grid { grid-template-columns: 2fr 1fr; } }",
            ),
            "Level 4 CSS width <=": report(
                tailwind=None,
                css=".diagram-container { overflow-x: auto; }\n@media (width <= 40rem) { .report-grid { grid-template-columns: 1fr; } }",
            ),
            "Level 4 CSS width >=": report(
                tailwind=None,
                css=".diagram-container { overflow-x: auto; }\n@media (width >= 48rem) { .report-grid { grid-template-columns: 2fr 1fr; } }",
            ),
            "collapsible Mermaid source in details/summary": report(
                diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", wrap_source_details=True),
            ),
            "offline inline SVG diagram without Mermaid script": report(
                tailwind=None,
                mermaid=None,
                diagram_contents=INLINE_SVG_FIGURE,
            ),
            "inline SVG with local fragment use": report(
                tailwind=None,
                mermaid=None,
                diagram_contents=INLINE_SVG_FIGURE.replace(
                    "</svg>",
                    '<defs><path id="arrow" d="M0 0 L6 3 L0 6 Z" /></defs><use href="#arrow" /></svg>',
                ),
            ),
            "Mermaid initialize with config options": report(
                module_body=f'import mermaid from "{MERMAID_URL}"; mermaid.initialize({{ startOnLoad: true, theme: "neutral", securityLevel: "strict", flowchart: {{ curve: "basis" }} }});',
            ),
            "non-comparative single-system audit without #comparison": report(comparison=None),
            "descendant and print hiding CSS selectors": report(
                extra='<style>.nav a { display: none; } @media print { header > nav a { display: none; } }</style>',
                extra_body='<nav class="nav"><a href="#conclusion">Summary</a></nav>',
            ),
            "relative repository links": report(
                extra_body='<p><a href="src/app.ts">app.ts</a> <a href="./docs/adr/001.md#L12">ADR</a></p>',
            ),
            "draft structure status NOT_PROVEN": report(structure_status="NOT_PROVEN"),
            "draft structure status PENDING": report(structure_status="PENDING"),
            "unrelated hidden content is allowed": report(
                extra='<style>.unrelated { display:none; }</style>',
                extra_body='<p class="unrelated">Optional decoration</p>',
            ),
            "nested div before Mermaid target": report().replace('<pre class="mermaid">', '<div>API</div><pre class="mermaid">'),
            "ordinary inline style preserves stylesheet parsing": report(extra_body='<p style="color: red">Note</p>'),
            "stylesheet explicitly applies to screen": report().replace("<style>", '<style media="screen" type="text/css">'),
            "supplementary print stylesheet block": report(extra='<style media="print">.nav { display: none; }</style>'),
            "self-closing void metadata": report().replace('<meta charset="utf-8">', '<meta charset="utf-8" />'),
            "overflow shorthand supplies diagram hook": report().replace(
                ".diagram-container { overflow-x: auto; }",
                ".diagram-container { overflow: auto; }",
            ),
        }

        # Negative cases with exact expected error substring
        failing_cases: dict[str, tuple[str, str]] = {
            "Tailwind module is forbidden": (
                report().replace(f'<script src="{TAILWIND_URL}">', f'<script type="module" src="{TAILWIND_URL}">'),
                "Tailwind must use its exact pinned URL",
            ),
            "duplicate Tailwind is forbidden": (
                report(extra=f'<script src="{TAILWIND_URL}"></script>'),
                "Tailwind must use its exact pinned URL",
            ),
            "missing required Mermaid module": (
                report(mermaid=None),
                "Mermaid diagrams require one approved Mermaid module script",
            ),
            "Mermaid config missing startOnLoad true": (
                report(module_body=f'import mermaid from "{MERMAID_URL}"; mermaid.initialize({{ theme: "neutral" }});'),
                "Mermaid module must import",
            ),
            "relative fetch in Mermaid module": (
                report(module_body=f'import mermaid from "{MERMAID_URL}"; mermaid.initialize({{ startOnLoad: true }}); fetch("./extra.json");'),
                "Mermaid module must import",
            ),
            "additional Mermaid module statement": (
                report(module_body=f'import mermaid from "{MERMAID_URL}"; mermaid.initialize({{ startOnLoad: true }}); const extra = true;'),
                "Mermaid module must import",
            ),
            "Mermaid config function call injection": (
                report(module_body=f'import mermaid from "{MERMAID_URL}"; mermaid.initialize({{ startOnLoad: true, x: alert(1) }});'),
                "Mermaid module must import",
            ),
            "string image-set resource": (
                report(extra='<style>body { background-image:image-set("https://example.invalid/pixel.png" 1x); }</style>'),
                "url()/image-set()",
            ),
            "prefixed string image-set resource": (
                report(extra="<style>body { background-image:-webkit-image-set('pixel.png' 1x); }</style>"),
                "url()/image-set()",
            ),
            "inline mixed-case image-set resource": (
                report(extra_body='<p style="background-image:ImAgE-SeT(&quot;//example.invalid/pixel.png&quot; 1x)">Note</p>'),
                "url()/image-set()",
            ),
            "comment-obfuscated image-set resource": (
                report(extra='<style>body { background-image:im/**/age-set("pixel.png" 1x); }</style>'),
                "url()/image-set()",
            ),
            "raw SVG cannot introduce image or animate resources": (
                report(extra_body='<svg><image width="10" height="10"><animate attributeName="href" values="https://example.test/beacon" dur="1s"></animate></image></svg>'),
                "active or embedded element <image>",
            ),
            "SVG external use href forbidden": (
                report(
                    tailwind=None,
                    mermaid=None,
                    diagram_contents=INLINE_SVG_FIGURE.replace("</svg>", '<use href="https://example.test/sprite.svg#a" /></svg>'),
                ),
                "unapproved URI: use href=",
            ),
            "empty inline SVG diagram rejected": (
                report(
                    tailwind=None,
                    mermaid=None,
                    diagram_contents='<figure class="diagram"><figcaption>Empty</figcaption><div class="diagram-container"><svg></svg></div><p class="diagram-text-equivalent">Empty.</p></figure>',
                ),
                "non-empty drawing content",
            ),
            "legacy HTML image alias is forbidden": (
                report(extra_body='<image alt="Unexpected">'),
                "active or embedded element <image>",
            ),
            "missing viewport": (
                report().replace('<meta name="viewport" content="width=device-width, initial-scale=1">', ""),
                "viewport meta",
            ),
            "wrong viewport": (
                report().replace("width=device-width, initial-scale=1", "width=1280"),
                "viewport meta",
            ),
            "viewport outside head": (
                report().replace('<meta name="viewport" content="width=device-width, initial-scale=1">', "").replace(
                    "<body>", '<body><meta name="viewport" content="width=device-width, initial-scale=1">'
                ),
                "viewport meta",
            ),
            "duplicate viewport": (
                report(extra='<meta name="viewport" content="width=device-width, initial-scale=1">'),
                "viewport meta",
            ),
            "hidden fallback ancestor": (
                report().replace('<figure class="diagram">', '<figure class="diagram" hidden>'),
                "fallback ancestor <figure>",
            ),
            "fallback ancestor hidden inline": (
                report().replace('<figure class="diagram">', '<figure class="diagram" style="display:none">'),
                "fallback ancestor <figure>",
            ),
            "fallback section hidden by CSS": (
                report(extra='<style>#diagrams { display:none; }</style>'),
                "must not be hidden by CSS",
            ),
            "fallback hidden by descendant CSS selector": (
                report(extra='<style>#diagrams .diagram-text-equivalent { display:none; }</style>'),
                "must not be hidden by CSS",
            ),
            "inert template hides fallback": (
                report().replace('<figure class="diagram">', '<template><figure class="diagram">').replace("</figure>", "</figure></template>"),
                "inert template content",
            ),
            "Mermaid declaration must start source": (
                report(diagram="not a diagram\nflowchart LR\n A --> B"),
                "supported Mermaid source",
            ),
            "missing required structure": (
                report().replace(' id="risks"', ' id="limitations"'),
                "missing required section #risks",
            ),
            "unpinned latest URL": (
                report(tailwind="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@latest"),
                "latest aliases are not allowed",
            ),
            "extra external resource": (
                report(extra='<script src="https://example.test/extra.js"></script>'),
                "unapproved URI: script src=",
            ),
            "unsafe raw repository HTML": (
                report(evidence="const html = <script>alert(1)</script>;"),
                "unescaped HTML",
            ),
            "missing diagram caption": (
                report().replace("<figcaption>Dependency direction</figcaption>", ""),
                "figcaption and .diagram-container",
            ),
            "fallbacks inside container after nested div": (
                report().replace('<div class="diagram-container">', '<div class="diagram-container"><div>').replace("</figure>", "</div></figure>"),
                "must be outside .diagram-container",
            ),
            "missing text fallback": (
                report().replace('<p class="diagram-text-equivalent">Client depends on Service; no reverse dependency exists.</p>', ""),
                "textual equivalent",
            ),
            "missing Mermaid-renderable element": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", include_renderable=False)),
                "Mermaid-renderable element",
            ),
            "Mermaid-renderable element outside container": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", renderable_in_container=False)),
                "inside .diagram-container",
            ),
            "empty Mermaid target inside and valid target outside": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", renderable_in_container=False, empty_renderable_inside=True)),
                "exactly one Mermaid-renderable element",
            ),
            "second invalid Mermaid target": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", extra_invalid_renderable=True)),
                "exactly one Mermaid-renderable element",
            ),
            "nested code in Mermaid render target": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", renderable_with_code=True)),
                "nested <code>",
            ),
            "Mermaid source inside container": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", source_outside_container=False)),
                "outside .diagram-container",
            ),
            "Mermaid source differs from render target": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", source_diagram="flowchart LR\n  A[Client] --> C[Other]")),
                "must match its render target",
            ),
            "second Mermaid source": (
                report(diagram_contents=diagram_figure("flowchart LR\n  A[Client] --> B[Service]", extra_source=True)),
                "exactly one Mermaid source",
            ),
            "required ID on wrong tag": (
                report().replace('<section id="risks">', '<div id="risks">').replace('</section>\n<section id="next-step">', '</div>\n<section id="next-step">'),
                "must be on a <section>",
            ),
            "comparison table outside comparison": (
                report(comparison="<p>No native table here.</p>", extra_body=COMPARISON_TABLE),
                "#comparison must contain a native table",
            ),
            "diagram outside diagrams": (
                report(diagram_contents="", extra_body=diagram_figure("flowchart LR\n  A[Client] --> B[Service]")),
                "each figure.diagram must be inside #diagrams",
            ),
            "protocol relative link": (
                report(extra_body='<a href="//example.test/evidence">Source</a>'),
                "unapproved URI: a href=//example.test/evidence",
            ),
            "http link": (
                report(extra_body='<a href="http://example.test/evidence">Source</a>'),
                "unapproved URI: a href=http://example.test/evidence",
            ),
            "ftp link": (
                report(extra_body='<a href="ftp://example.test/evidence">Source</a>'),
                "unapproved URI: a href=ftp://example.test/evidence",
            ),
            "javascript link": (
                report(extra_body='<a href="javascript:alert(1)">Source</a>'),
                "unsafe URL in href=",
            ),
            "anchor ping": (
                report(extra_body='<a href="https://example.test/evidence" ping="https://tracker.test/ping">Source</a>'),
                "unapproved URI: a ping=",
            ),
            "protocol relative script import": (
                report(mermaid=MERMAID_URL + '"; import x from "//example.test/extra.mjs'),
                "unapproved external URLs",
            ),
            "meta refresh": (
                report(extra='<meta http-equiv="refresh" content="0">'),
                "meta http-equiv=refresh",
            ),
            "active button": (
                report(extra_body="<button>Submit</button>"),
                "active or embedded element <button>",
            ),
            "image element": (
                report(extra_body='<img alt="Unexpected">'),
                "active or embedded element <img>",
            ),
            "whitespace in https link": (
                report(extra_body='<a href="https://example.test/evidence bad">Source</a>'),
                "unapproved URI: a href=",
            ),
            "relative CSS url": (
                report(extra='<style>.extra { background: url("diagram.svg"); }</style>'),
                "url()/image-set()",
            ),
            "escaped CSS url": (
                report(extra='<style>.extra { background: u\\72l("diagram.svg"); }</style>'),
                "backslash escapes",
            ),
            "Mermaid source hidden by CSS": (
                report(extra='<style>.mermaid-source { display: none; }</style>'),
                "must not be hidden by CSS",
            ),
            "hidden diagram text equivalent": (
                report(extra='<style>.diagram-text-equivalent { visibility: hidden; }</style>'),
                "must not be hidden by CSS",
            ),
            "inline resource remains forbidden": (
                report(extra_body='<p style="background: url(https://example.test/image)">Note</p>'),
                "url()/image-set()",
            ),
            "unclosed stylesheet block": (
                report(extra="<style>.other { color: red;</style>"),
                "stylesheet is not well-formed",
            ),
            "stylesheet only applies to print without Tailwind": (
                report(tailwind=None).replace("<style>", '<style media="print">'),
                "screen-applicable <style>",
            ),
            "stylesheet has a non-CSS type": (
                report().replace("<style>", '<style type="text/plain">'),
                "style blocks must use CSS",
            ),
            "duplicate source conceals unapproved script": (
                report().replace(f'<script src="{TAILWIND_URL}">', f'<script src="https://example.test/unapproved.js" SRC="{TAILWIND_URL}">'),
                "duplicate attributes",
            ),
            "Mermaid source hidden by class": (
                report().replace('class="mermaid-source"', 'class="mermaid-source hidden"'),
                "hidden class or attribute",
            ),
            "Mermaid source hidden by attribute": (
                report().replace('class="mermaid-source"', 'class="mermaid-source" hidden'),
                "hidden class or attribute",
            ),
            "missing responsive media without Tailwind": (
                report(tailwind=None, css=".diagram-container { overflow-x: auto; }"),
                "responsive @media width query",
            ),
            "zero-width media query rejected without Tailwind": (
                report(tailwind=None, css=".diagram-container { overflow-x: auto; }\n@media (max-width: 0px) { main { width: 100%; } }"),
                "responsive @media width query",
            ),
            "missing diagram overflow hook": (
                report(css="@media (max-width: 600px) { main { width: 100%; } }"),
                "missing rule: .diagram-container { overflow-x: auto }",
            ),
            "mismatched structure status FAIL": (
                report(structure_status="FAIL"),
                "structure status must not be FAIL",
            ),
            "conflicting structure statuses": (
                report().replace("<dt>Structure status</dt>", "<dt>Structure status</dt><dd>FAIL</dd><dt>Structure status</dt>"),
                "expected exactly one value for structure status",
            ),
            "repeated method status": (
                report().replace("<dl>", "<dl><dt>Method status</dt><dd>DEGRADED</dd>"),
                "expected exactly one value for method status",
            ),
            "multiple values for render status": (
                report().replace("</dl>", "<dd>PASS</dd></dl>"),
                "expected exactly one value for render status",
            ),
        }

        for index, (label, contents) in enumerate(passing_cases.items()):
            path = root / f"pass-{index}.html"
            path.write_text(contents, encoding="utf-8")
            expect_valid(label, path)

        for index, (label, (contents, expected_err)) in enumerate(failing_cases.items()):
            path = root / f"fail-{index}.html"
            path.write_text(contents, encoding="utf-8")
            expect_invalid(label, path, expected_err)

        # End-to-end CLI exit-code checks: assert exact 0 and exact 1 (not any non-zero crash).
        pass_path = root / "cli-pass.html"
        pass_path.write_text(report(), encoding="utf-8")
        pass_res = run_cli(pass_path)
        if pass_res.returncode != 0 or "PASS:" not in pass_res.stdout:
            raise AssertionError(f"CLI pass failed: rc={pass_res.returncode} out={pass_res.stdout!r} err={pass_res.stderr!r}")

        fail_path = root / "cli-fail.html"
        fail_path.write_text(report(structure_status="FAIL"), encoding="utf-8")
        fail_res = run_cli(fail_path)
        if fail_res.returncode != 1 or "FAIL" not in fail_res.stdout or "structure status must not be FAIL" not in fail_res.stdout:
            raise AssertionError(f"CLI fail did not exit 1 with expected message: rc={fail_res.returncode} out={fail_res.stdout!r} err={fail_res.stderr!r}")

    print("PASS: validator regression fixtures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
