import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from organizer import build_plan, organize


class OrganizerTests(unittest.TestCase):
    def test_preview_includes_lowercase_pdfs_without_moving_them(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "incoming"
            destination = root / "organized"
            source.mkdir()
            paper = source / "CSE 620 - 2021.pdf"
            paper.write_bytes(b"%PDF-1.5")

            with patch(
                "organizer.extract_metadata_from_pdf",
                return_value={"school": None, "department": None},
            ):
                organize(source, destination)

            self.assertTrue(paper.exists())
            self.assertFalse(destination.exists())

    def test_plan_keeps_pdf_metadata_inside_destination_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "incoming"
            destination = root / "organized"
            source.mkdir()
            paper = source / "CSE 620 - 2021.pdf"
            paper.write_bytes(b"%PDF-1.5")

            with patch(
                "organizer.extract_metadata_from_pdf",
                return_value={"school": None, "department": "../../outside"},
            ):
                plan = build_plan(source, destination)

            self.assertEqual(len(plan), 1)
            self.assertTrue(plan[0][1].resolve().is_relative_to(destination.resolve()))
            self.assertEqual(plan[0][1].name, "CSE 620 - 2021.pdf")


if __name__ == "__main__":
    unittest.main()
