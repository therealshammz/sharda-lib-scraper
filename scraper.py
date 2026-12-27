#!/usr/bin/env python3
"""
Scrape and download all PDFs from a Sharda University DSpace page.
Usage: python sharda_papers.py fetch --url "https://LIBRARY-URL/item/123"
       python sharda_papers.py fetch --file page.html --base-url "https://LIBRARY-URL/"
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


def _origin(url: str) -> tuple[str, str, int] | None:
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        if parsed.scheme not in {"http", "https"} or not hostname:
            return None
        port = parsed.port
        if port is None:
            port = 443 if parsed.scheme == "https" else 80
    except ValueError:
        return None
    return parsed.scheme.casefold(), hostname.casefold(), port


def get_pdf_links(html: str, base_url: str) -> list[tuple[str, str]]:
    """Return list of (full_url, filename) tuples for all PDF links."""
    soup = BeautifulSoup(html, "html.parser")
    try:
        base = urlsplit(base_url)
    except ValueError:
        return []
    base_origin = _origin(base_url)
    if base_origin is None or base.username is not None or base.password is not None:
        return []
    results = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_url, href)
        try:
            parsed_url = urlsplit(full_url)
        except ValueError:
            continue
        if (
            _origin(full_url) != base_origin
            or parsed_url.username is not None
            or parsed_url.password is not None
            or not parsed_url.path.lower().endswith(".pdf")
        ):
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
    try:
        parsed_url = urlsplit(url)
    except ValueError:
        raise ValueError("Download URL must be an HTTP(S) URL without embedded credentials") from None
    if (
        _origin(url) is None
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        raise ValueError("Download URL must be an HTTP(S) URL without embedded credentials")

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
                    if _origin(getattr(response, "url", url)) != _origin(url):
                        print("  Download rejected (redirected to a different origin)")
                        return False
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            if len(header) < 1024:
                                header.extend(chunk[: 1024 - len(header)])
                            output.write(chunk)

                if b"%PDF-" not in header:
                    raise ValueError("Downloaded response does not look like a PDF")

            os.replace(temp_path, dest)
            return True
        except requests.RequestException as e:
            print(f"  Attempt {attempt}/{retries} failed ({type(e).__name__})")
            if attempt < retries:
                time.sleep(2 * attempt)
        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()
    return False


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Download all PDFs from a DSpace page.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Full URL of the DSpace item page")
    group.add_argument("--file", help="Path to locally saved HTML file")
    parser.add_argument("--base-url", help="Base URL for relative links in a saved HTML file")
    parser.add_argument("--out", default="pdfs", help="Output directory (default: ./pdfs)")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between downloads in seconds")
    parser.add_argument("--apply", action="store_true", help="Download the previewed PDF files")
    args = parser.parse_args(argv)

    if args.delay < 0:
        parser.error("--delay must be zero or greater")
    if args.url and args.base_url:
        parser.error("--base-url can only be used with --file")

    out_dir = Path(args.out)

    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; PDF-scraper)"})

    # --- Get HTML ---
    if args.url:
        try:
            parsed_url = urlsplit(args.url)
        except ValueError:
            parser.error("--url must be a valid HTTP(S) URL")
        if (
            _origin(args.url) is None
            or parsed_url.username is not None
            or parsed_url.password is not None
        ):
            parser.error("--url must be an HTTP(S) URL without embedded credentials")
        try:
            response = session.get(args.url, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:
            parser.error(f"Could not fetch page ({type(exc).__name__})")
        if _origin(response.url) != _origin(args.url):
            parser.error("Page redirected to a different origin")
        base_url = response.url
        print(f"Fetched page from {parsed_url.hostname}")
        html = response.text
    else:
        base_url = args.base_url or "http://localhost"
        if args.base_url and (
            _origin(args.base_url) is None
            or urlsplit(args.base_url).username is not None
            or urlsplit(args.base_url).password is not None
        ):
            parser.error("--base-url must be an HTTP(S) URL without embedded credentials")
        with open(args.file, encoding="utf-8") as f:
            html = f.read()
        if not args.base_url:
            match = re.search(r'href="(https?://[^/]+)', html)
            if match:
                base_url = match.group(1)
        print(f"Using base host: {urlsplit(base_url).hostname or 'local file'}")

    # --- Extract links ---
    links = get_pdf_links(html, base_url)
    print(f"\nFound {len(links)} PDF links.\n")

    if not links:
        print("No PDFs found. Check the URL or HTML file.")
        return

    for i, (url, filename) in enumerate(links, 1):
        print(f"[{i}/{len(links)}] {filename}")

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
            print("  FAILED: download did not complete")
            fail += 1

        time.sleep(args.delay)

    print(f"\nDone. Downloaded: {ok}  Failed: {fail}")
    print(f"Files saved to: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
