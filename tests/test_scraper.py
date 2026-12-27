import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from scraper import download_pdf, get_pdf_links, main


class FakeResponse:
    def __init__(self, chunks, url=None):
        self.chunks = chunks
        if url is not None:
            self.url = url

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
        <a href="/bitstream/papers/course.pdf?token=do-not-log">paper</a>
        <a href="/%2e%2e%2f%2e%2e%2fescape.pdf">unsafe name</a>
        <a href="https://other.example.edu/foreign.pdf">foreign host</a>
        <a href="http://library.example.edu:443/downgrade.pdf">downgrade</a>
        <a href="javascript:alert(1)">not a PDF</a>
        """

        links = get_pdf_links(html, "https://library.example.edu/item/1")

        self.assertEqual(
            links,
            [
                ("https://library.example.edu/bitstream/papers/course.pdf?token=do-not-log", "course.pdf"),
                ("https://library.example.edu/%2e%2e%2f%2e%2e%2fescape.pdf", "escape.pdf"),
            ],
        )

    def test_explicit_port_zero_is_not_treated_as_the_default_port(self):
        links = get_pdf_links(
            '<a href="https://library.example.edu:443/paper.pdf">paper</a>',
            "https://library.example.edu:0/item/1",
        )

        self.assertEqual(links, [])

    def test_download_rejects_urls_with_embedded_credentials_before_io(self):
        session = Mock()

        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "without embedded credentials"):
                download_pdf(
                    session,
                    "https://user:password@library.example.edu/paper.pdf",
                    Path(directory) / "paper.pdf",
                )

        session.get.assert_not_called()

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

    def test_non_pdf_response_is_rejected_without_leaving_a_file(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "paper.pdf"
            with self.assertRaisesRegex(ValueError, "does not look like a PDF"):
                download_pdf(
                    FakeSession(FakeResponse([b"<html>not a PDF</html>"])),
                    "https://library.example.edu/paper.pdf",
                    destination,
                    retries=1,
                )

            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_cross_host_redirect_is_rejected(self):
        response = FakeResponse(
            [b"%PDF-1.5"],
            url="https://other.example.edu/paper.pdf",
        )
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "paper.pdf"
            succeeded = download_pdf(
                FakeSession(response),
                "https://library.example.edu/paper.pdf",
                destination,
                retries=1,
            )

            self.assertFalse(succeeded)
            self.assertFalse(destination.exists())

    def test_cli_previews_without_creating_output_or_downloading(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "page.html"
            page.write_text(
                '<a href="https://library.example.edu/paper.pdf?token=do-not-log">paper</a>',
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
            preview = " ".join(str(call) for call in print_output.call_args_list)
            self.assertIn("Preview only", preview)
            self.assertNotIn("do-not-log", preview)

    def test_local_html_can_use_an_explicit_base_url_for_relative_links(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "page.html"
            page.write_text(
                '<a href="/bitstream/papers/course.pdf">paper</a>',
                encoding="utf-8",
            )
            output = Path(directory) / "downloads"

            with patch(
                "sys.argv",
                [
                    "scraper.py",
                    "--file",
                    str(page),
                    "--base-url",
                    "https://library.example.edu/item/1",
                    "--out",
                    str(output),
                ],
            ), patch("scraper.download_pdf") as download, patch("builtins.print") as print_output:
                main()

            download.assert_not_called()
            self.assertFalse(output.exists())
            preview = " ".join(str(call) for call in print_output.call_args_list)
            self.assertIn("course.pdf", preview)


if __name__ == "__main__":
    unittest.main()
