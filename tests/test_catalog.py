import csv
import tempfile
import unittest
from pathlib import Path

from catalog import build_catalog, write_catalog


class CatalogTests(unittest.TestCase):
    def test_builds_index_from_pdf_tree_and_includes_extensionless_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paper_dir = root / "Computer Science Engineering" / "2021"
            paper_dir.mkdir(parents=True)
            (paper_dir / "CSE 620 - 2021.pdf").write_bytes(b"%PDF-1.5")
            (paper_dir / "CSE 621 - 2021").write_bytes(b"%PDF-1.5")

            entries = build_catalog(root)

            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0]["department"], "Computer Science Engineering")
            self.assertEqual(entries[0]["year"], "2021")
            self.assertEqual(entries[0]["course_code"], "CSE 620")

    def test_catalog_escapes_html_and_neutralizes_spreadsheet_formulas(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            formula_dir = root / '=HYPERLINK("https://example.invalid")' / "2021"
            formula_dir.mkdir(parents=True)
            (formula_dir / "CSE 620 - 2021.pdf").write_bytes(b"%PDF-1.5")
            html_dir = root / "<script>alert(1)</script>" / "2022"
            html_dir.mkdir(parents=True)
            (html_dir / "CSE 620 - 2022.pdf").write_bytes(b"%PDF-1.5")
            html_path = root / "index.html"
            csv_path = root / "index.csv"

            write_catalog(build_catalog(root), html_path, csv_path)

            html = html_path.read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
            self.assertNotIn("<script>alert(1)</script>", html)
            self.assertNotIn(b"\r\n", csv_path.read_bytes())
            with csv_path.open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertTrue(any(row["department"].startswith("'=") for row in rows))


if __name__ == "__main__":
    unittest.main()
