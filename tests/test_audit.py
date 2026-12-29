"""Synthetic fixtures only. Does not require SOLIDWORKS."""

import unittest
import sys
from pathlib import Path
import tempfile
import subprocess
import json

import pymupdf
from scripts.audit_active import inspect, summary
from scripts.audit_pdf import audit


class TestDrawing(unittest.TestCase):
    def test_missing_active_drawing(self):
        with self.assertRaises(ValueError):
            inspect(None)

    def test_private_summary(self):
        view = dict(
            view="SENSITIVE",
            sheet_container=False,
            ref="SENSITIVE",
            resolved="",
            annotations=4,
            dimension_count=2,
            types={"5": 1},
            dangling=[["4", 1]],
            unknown=[["dimension", "SENSITIVE"]],
            dimensions=[{"name": "SENSITIVE", "system_value": 0.12345}],
        )
        r = summary(
            {"drawing": "SENSITIVE", "sheets": [{"name": "SENSITIVE", "views": [view]}]}
        )
        self.assertTrue(all(type(v) is int for v in r.values()))
        self.assertEqual(
            r,
            dict(
                sheets=1,
                views=1,
                empty_resolved_path=1,
                annotations=4,
                display_dimensions=2,
                dimensions_read=1,
                geometric_tolerances=1,
                dangling=1,
                unknown=1,
            ),
        )

    def test_sheet_container(self):
        r = summary(
            {
                "sheets": [
                    {
                        "views": [
                            dict(
                                sheet_container=True,
                                annotations=0,
                                dimension_count=0,
                                types={},
                                unknown=[],
                                dimensions=[],
                                dangling=[],
                            )
                        ]
                    }
                ]
            }
        )
        self.assertEqual(r["views"], 0)


class TestPDF(unittest.TestCase):
    def setUp(self):
        self.doc = pymupdf.open()
        self.addCleanup(self.doc.close)
        self.page = self.doc.new_page(width=420 * 72 / 25.4, height=297 * 72 / 25.4)

    def test_rotated_empty(self):
        self.page.set_rotation(90)
        r = audit(self.page)
        self.assertEqual(r["sheet"], "A3")
        self.assertTrue(r["manual_only"])
        self.assertEqual(r["rotation"], 90)

    def test_flags(self):
        self.page.insert_text((40, 50), "<DIM>", color=(1, 0, 0))
        self.page.insert_text((40, 90), "未注倒角", fontname="china-s")
        r = audit(self.page)
        self.assertEqual(
            {x[0] for x in r["check"]},
            {"占位或未解析属性", "彩色文本", "与已批准要求核对"},
        )

    def test_overlapping_text(self):
        self.page.insert_text((40, 50), "C-C")
        self.page.insert_text((41, 50), "1234")
        self.assertTrue(audit(self.page)["possible_overlap"])

    def test_preserve_prior_output(self):
        with tempfile.TemporaryDirectory() as td:
            doc = Path(td) / "sample.pdf"
            dst = Path(td) / "check"
            self.doc.save(doc)
            cmd = [
                sys.executable,
                "-X",
                "utf8",
                str(Path(__file__).resolve().parents[1] / "scripts/audit_pdf.py"),
                str(doc),
                "--out",
                str(dst),
                "--width",
                "0",
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            f = dst / "audit.json"
            self.assertEqual(
                json.loads(f.read_text(encoding="utf8"))["pages"][0]["sheet"], "A3"
            )
            self.assertFalse(list(dst.glob("*.png")))
            f.write_text("keep", encoding="utf-8")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(f.read_text(encoding="utf8"), "keep")


if __name__ == "__main__":
    unittest.main()
