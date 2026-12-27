import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

from scraper import download_pdf, get_pdf_links, main


class FakeResponse:
    def __init__(self, chunks):
        self.chunks = chunks

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, chunk_size):
        yield from self.chunks


class FakeSession:
    def __init__(self, response):
        self.response = response

    def get(self, url, **kwargs):
        return self.response


class ScraperTests(unittest.TestCase):
    def test_extracts_pdf_links_with_query_and_safe_decoded_names(self):
        html = """
        <a href="/bitstream/papers/course.pdf?download=1">paper</a>
        <a href="/%2e%2e%2f%2e%2e%2fescape.pdf">unsafe name</a>
        <a href="javascript:alert(1)">not a PDF</a>
        """

        links = get_pdf_links(html, "https://library.example.edu/item/1")

        self.assertEqual(
            links,
            [
                ("https://library.example.edu/bitstream/papers/course.pdf?download=1", "course.pdf"),
                ("https://library.example.edu/%2e%2e%2f%2e%2e%2fescape.pdf", "escape.pdf"),
            ],
        )

    def test_failed_stream_does_not_leave_partial_destination(self):
        def chunks():
            yield b"%PDF-"
            raise requests.ConnectionError("interrupted")

        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "paper.pdf"
            succeeded = download_pdf(
                FakeSession(FakeResponse(chunks())),
                "https://library.example.edu/paper.pdf",
                destination,
                retries=1,
            )

            self.assertFalse(succeeded)
            self.assertFalse(destination.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_cli_previews_without_creating_output_or_downloading(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "page.html"
            page.write_text(
                '<a href="https://library.example.edu/paper.pdf">paper</a>',
                encoding="utf-8",
            )
            output = Path(directory) / "downloads"

            with patch(
                "sys.argv",
                ["scraper.py", "--file", str(page), "--out", str(output)],
            ), patch("scraper.download_pdf") as download, patch("builtins.print") as print_output:
                main()

            download.assert_not_called()
            self.assertFalse(output.exists())
            self.assertIn(
                "Preview only",
                " ".join(str(call) for call in print_output.call_args_list),
            )


if __name__ == "__main__":
    unittest.main()
