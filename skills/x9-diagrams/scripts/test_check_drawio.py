#!/usr/bin/env python3
"""Regression tests for check_drawio.py."""

from __future__ import annotations

import base64
import contextlib
import io
import tempfile
import unittest
import urllib.parse
import zlib
from pathlib import Path
from unittest import mock

import check_drawio
from check_drawio import main, validate_drawio


VALID = """\
<mxfile>
  <diagram id="page-1" name="Overview">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <mxCell id="user" value="User" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="1">
          <mxGeometry x="40" y="120" width="120" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="api" value="API" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="1">
          <mxGeometry x="240" y="120" width="120" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="user-api" value="HTTPS" style="edgeStyle=orthogonalEdgeStyle;html=1;" edge="1" parent="1" source="user" target="api">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""


def compress_model(model: str) -> str:
    quoted = urllib.parse.quote(model, safe="").encode("utf-8")
    compressor = zlib.compressobj(wbits=-15)
    raw = compressor.compress(quoted) + compressor.flush()
    return base64.b64encode(raw).decode("ascii")


def run_cli(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class DrawioValidatorTests(unittest.TestCase):
    def test_valid_diagram_is_clean(self) -> None:
        errors, warnings = validate_drawio(VALID)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_rejects_self_parenting_default_layer(self) -> None:
        broken = VALID.replace('<mxCell id="1" parent="0"/>', '<mxCell id="1" parent="1"/>')
        errors, _ = validate_drawio(broken)
        self.assertTrue(any("parent='0'" in e for e in errors), errors)

    def test_rejects_self_closing_edge_without_geometry(self) -> None:
        broken = VALID.replace(
            '<mxCell id="user-api" value="HTTPS" style="edgeStyle=orthogonalEdgeStyle;html=1;" edge="1" parent="1" source="user" target="api">\n'
            '          <mxGeometry relative="1" as="geometry"/>\n'
            '        </mxCell>',
            '<mxCell id="user-api" value="HTTPS" style="edgeStyle=orthogonalEdgeStyle;html=1;" edge="1" parent="1" source="user" target="api"/>',
        )
        errors, _ = validate_drawio(broken)
        self.assertTrue(any("missing <mxGeometry" in e for e in errors), errors)

    def test_allows_floating_edge_with_source_and_target_points(self) -> None:
        floating = VALID.replace(
            '<mxCell id="user-api" value="HTTPS" style="edgeStyle=orthogonalEdgeStyle;html=1;" edge="1" parent="1" source="user" target="api">\n'
            '          <mxGeometry relative="1" as="geometry"/>\n'
            '        </mxCell>',
            '<mxCell id="lifeline-msg" value="POST /orders" style="endArrow=block;html=1;" edge="1" parent="1">\n'
            '          <mxGeometry relative="1" as="geometry">\n'
            '            <mxPoint x="100" y="200" as="sourcePoint"/>\n'
            '            <mxPoint x="300" y="200" as="targetPoint"/>\n'
            '          </mxGeometry>\n'
            '        </mxCell>',
        )
        errors, warnings = validate_drawio(floating)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_rejects_edge_without_endpoints_or_points(self) -> None:
        broken = VALID.replace(' source="user" target="api"', "")
        errors, _ = validate_drawio(broken)
        self.assertTrue(any("sourcePoint" in e for e in errors), errors)
        self.assertTrue(any("targetPoint" in e for e in errors), errors)

    def test_rejects_duplicate_ids_and_dangling_target(self) -> None:
        broken = VALID.replace('id="api"', 'id="user"', 1)
        errors, _ = validate_drawio(broken)
        self.assertTrue(any("duplicate cell id 'user'" in e for e in errors), errors)
        self.assertTrue(any("missing target 'api'" in e for e in errors), errors)

    def test_warns_when_container_edge_is_parented_to_layer(self) -> None:
        xml = """\
<mxfile>
  <diagram id="p1" name="Container">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <mxCell id="svc" value="Service" style="swimlane;html=1;" vertex="1" parent="1">
          <mxGeometry x="20" y="20" width="400" height="220" as="geometry"/>
        </mxCell>
        <mxCell id="a" value="A" style="rounded=1;html=1;" vertex="1" parent="svc">
          <mxGeometry x="20" y="60" width="100" height="50" as="geometry"/>
        </mxCell>
        <mxCell id="b" value="B" style="rounded=1;html=1;" vertex="1" parent="svc">
          <mxGeometry x="220" y="60" width="100" height="50" as="geometry"/>
        </mxCell>
        <mxCell id="e1" value="calls" style="html=1;" edge="1" parent="1" source="a" target="b">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""
        errors, warnings = validate_drawio(xml)
        self.assertEqual(errors, [])
        self.assertTrue(any("inside container 'svc'" in w for w in warnings), warnings)

        fixed = xml.replace('id="e1" value="calls" style="html=1;" edge="1" parent="1"', 'id="e1" value="calls" style="html=1;" edge="1" parent="svc"')
        errors2, warnings2 = validate_drawio(fixed)
        self.assertEqual(errors2, [])
        self.assertEqual(warnings2, [])

    def test_warns_on_html_tags_without_html_1_style(self) -> None:
        xml = VALID.replace(
            'value="API" style="rounded=1;whiteSpace=wrap;html=1;"',
            'value="API&lt;br&gt;v2" style="rounded=1;whiteSpace=wrap;"',
        )
        errors, warnings = validate_drawio(xml)
        self.assertEqual(errors, [])
        self.assertTrue(any("without html=1;" in w for w in warnings), warnings)

    def test_supports_object_wrapper_cells_with_outer_or_inner_id(self) -> None:
        xml = """\
<mxfile>
  <diagram id="p1" name="Wrapped">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <object id="node-1" label="Wrapped &lt;b&gt;Node&lt;/b&gt;" link="https://example.com">
          <mxCell style="rounded=1;html=1;" vertex="1" parent="1">
            <mxGeometry x="40" y="40" width="140" height="60" as="geometry"/>
          </mxCell>
        </object>
        <object label="Inner ID">
          <mxCell id="node-2" style="rounded=1;html=1;" vertex="1" parent="1">
            <mxGeometry x="220" y="40" width="140" height="60" as="geometry"/>
          </mxCell>
        </object>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""
        errors, warnings = validate_drawio(xml)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_validates_compressed_diagram_and_bare_mxgraphmodel_with_warnings(self) -> None:
        model = VALID[VALID.index("<mxGraphModel>") : VALID.index("</mxGraphModel>") + len("</mxGraphModel>")]
        compressed = f'<mxfile><diagram id="p1" name="C">{compress_model(model)}</diagram></mxfile>'
        errors, warnings = validate_drawio(compressed)
        self.assertEqual(errors, [])
        self.assertTrue(any("compressed or encoded" in w for w in warnings), warnings)

        # Errors inside compressed payloads are still caught.
        broken_model = model.replace('target="api"', 'target="missing"')
        broken_compressed = f'<mxfile><diagram id="p1" name="C">{compress_model(broken_model)}</diagram></mxfile>'
        errors_b, _ = validate_drawio(broken_compressed)
        self.assertTrue(any("missing target 'missing'" in e for e in errors_b), errors_b)

        # Bare <mxGraphModel> validates with an advisory warning.
        bare_errors, bare_warnings = validate_drawio(model)
        self.assertEqual(bare_errors, [])
        self.assertTrue(any("bare <mxGraphModel>" in w for w in bare_warnings), bare_warnings)

    def test_rejects_bad_compressed_payload_bomb_and_doctype(self) -> None:
        garbage = '<mxfile><diagram id="p1" name="C">eJxLTEpOSU0CAA==</diagram></mxfile>'
        errors, _ = validate_drawio(garbage)
        self.assertTrue(any("neither XML nor valid compressed" in e for e in errors), errors)

        compressor = zlib.compressobj(wbits=-15)
        raw = compressor.compress(b"a" * 5000) + compressor.flush()
        bomb = f'<mxfile><diagram id="p1" name="B">{base64.b64encode(raw).decode()}</diagram></mxfile>'
        with mock.patch.object(check_drawio, "MAX_INPUT_BYTES", 1000):
            bomb_errors, _ = validate_drawio(bomb)
        self.assertTrue(any("expands beyond" in e for e in bomb_errors), bomb_errors)

        dtd_inside = f'<mxfile><diagram id="p1" name="D">{compress_model("<!DOCTYPE x><mxGraphModel/>")}</diagram></mxfile>'
        dtd_inner_errors, _ = validate_drawio(dtd_inside)
        self.assertTrue(any("DOCTYPE" in e for e in dtd_inner_errors), dtd_inner_errors)

        dtd = '<!DOCTYPE mxfile [<!ENTITY x "y">]>\n' + VALID
        errors2, _ = validate_drawio(dtd)
        self.assertTrue(any("DOCTYPE" in e for e in errors2), errors2)

        malformed_dtd = '<!DOCTYPE mxfile [<!ENTITY x "y">]>\n<mxfile><unclosed>'
        errors3, _ = validate_drawio(malformed_dtd)
        self.assertTrue(any("DOCTYPE" in e for e in errors3), errors3)

    def test_rejects_parent_cycle_and_root_parented_vertex(self) -> None:
        cycle = """\
<mxfile>
  <diagram id="p1" name="Cycle">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <mxCell id="a" value="A" vertex="1" parent="b">
          <mxGeometry x="0" y="0" width="80" height="40" as="geometry"/>
        </mxCell>
        <mxCell id="b" value="B" vertex="1" parent="a">
          <mxGeometry x="0" y="0" width="80" height="40" as="geometry"/>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""
        errors, _ = validate_drawio(cycle)
        self.assertTrue(any("parent cycle" in e for e in errors), errors)

        on_root = VALID.replace('id="user" value="User" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="1"', 'id="user" value="User" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="0"')
        errors2, _ = validate_drawio(on_root)
        self.assertTrue(any("parent='0'" in e for e in errors2), errors2)

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ok.drawio"
            path.write_text(VALID, encoding="utf-8")
            code, out, err = run_cli(str(path))
            self.assertEqual(code, 0, err)
            self.assertIn("OK:", out)

            warn_path = Path(tmp) / "warn.drawio"
            warn_path.write_text(
                VALID.replace(
                    'value="API" style="rounded=1;whiteSpace=wrap;html=1;"',
                    'value="API&lt;br&gt;v2" style="rounded=1;"',
                ),
                encoding="utf-8",
            )
            code_w, out_w, _ = run_cli(str(warn_path))
            self.assertEqual(code_w, 0)
            self.assertIn("WARN:", out_w)
            code_s, _, _ = run_cli("--strict", str(warn_path))
            self.assertEqual(code_s, 1)


if __name__ == "__main__":
    unittest.main()
