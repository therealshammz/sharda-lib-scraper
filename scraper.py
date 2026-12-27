#!/usr/bin/env python3
"""
Scrape and download all PDFs from a Sharda University DSpace page.
Usage: python scrape_pdfs.py --url "http://YOUR_SERVER/jspui/handle/123456789/1062"
       python scrape_pdfs.py --file page.html   # if you saved the HTML locally
"""

import os
import re
import time
import tempfile
import argparse
import requests
from urllib.parse import urljoin, unquote, urlsplit
from pathlib import Path, PurePosixPath

try:
    from bs4 import BeautifulSoup
except ImportError as exc:
    raise RuntimeError("Install project dependencies with: pip install -r requirements.txt") from exc


def get_pdf_links(html: str, base_url: str) -> list[tuple[str, str]]:
    """Return list of (full_url, filename) tuples for all PDF links."""
    soup = BeautifulSoup(html, "html.parser")
    results = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_url, href)
        parsed_url = urlsplit(full_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.path.lower().endswith(".pdf"):
            continue

        decoded_path = unquote(parsed_url.path).replace("\\", "/")
        filename = PurePosixPath(decoded_path).name
        if filename and filename not in {".", ".."}:
            results.append((full_url, filename))

    # Deduplicate while preserving order
    seen = set()
    unique = []
    for url, name in results:
        if url not in seen:
            seen.add(url)
            unique.append((url, name))

    return unique


def download_pdf(session: requests.Session, url: str, dest: Path, retries: int = 3) -> bool:
    for attempt in range(1, retries + 1):
        temp_path = None
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=f".{dest.name}.",
                suffix=".part",
                dir=dest.parent,
                delete=False,
            ) as output:
                temp_path = Path(output.name)
                header = bytearray()
                with session.get(url, stream=True, timeout=30) as response:
                    response.raise_for_status()
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            if len(header) < 1024:
                                header.extend(chunk[: 1024 - len(header)])
                            output.write(chunk)

                if b"%PDF-" not in header:
                    raise ValueError(f"Response from {url} does not look like a PDF")

            os.replace(temp_path, dest)
            return True
        except requests.RequestException as e:
            print(f"  Attempt {attempt}/{retries} failed: {e}")
            if attempt < retries:
                time.sleep(2 * attempt)
        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()
    return False


def main():
    parser = argparse.ArgumentParser(description="Download all PDFs from a DSpace page.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Full URL of the DSpace item page")
    group.add_argument("--file", help="Path to locally saved HTML file")
    parser.add_argument("--out", default="pdfs", help="Output directory (default: ./pdfs)")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between downloads in seconds")
    parser.add_argument("--apply", action="store_true", help="Download the previewed PDF files")
    args = parser.parse_args()

    if args.delay < 0:
        parser.error("--delay must be zero or greater")

    out_dir = Path(args.out)

    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; PDF-scraper)"})

    # --- Get HTML ---
    if args.url:
        base_url = args.url
        print(f"Fetching page: {base_url}")
        resp = session.get(base_url, timeout=30)
        resp.raise_for_status()
        html = resp.text
    else:
        base_url = "http://localhost"  # relative links only; adjust if needed
        with open(args.file, encoding="utf-8") as f:
            html = f.read()
        # Try to detect base URL from HTML
        match = re.search(r'href="(https?://[^/]+)', html)
        if match:
            base_url = match.group(1)
        print(f"Using base URL: {base_url}")

    # --- Extract links ---
    links = get_pdf_links(html, base_url)
    print(f"\nFound {len(links)} PDF links.\n")

    if not links:
        print("No PDFs found. Check the URL or HTML file.")
        return

    for i, (url, filename) in enumerate(links, 1):
        print(f"[{i}/{len(links)}] {filename} <- {url}")

    if not args.apply:
        print("\nPreview only. Pass --apply to download these files.")
        return

    # --- Download ---
    out_dir.mkdir(parents=True, exist_ok=True)
    ok, fail = 0, 0
    for i, (url, filename) in enumerate(links, 1):
        dest = out_dir / filename
        if dest.exists():
            print(f"[{i}/{len(links)}] SKIP (exists): {filename}")
            ok += 1
            continue

        print(f"[{i}/{len(links)}] Downloading: {filename}")
        if download_pdf(session, url, dest):
            ok += 1
        else:
            print(f"  FAILED: {url}")
            fail += 1

        time.sleep(args.delay)

    print(f"\nDone. Downloaded: {ok}  Failed: {fail}")
    print(f"Files saved to: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
