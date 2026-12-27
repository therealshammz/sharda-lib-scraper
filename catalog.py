#!/usr/bin/env python3
"""Build a searchable HTML and CSV index of an organized PDF collection."""

import argparse
import csv
from html import escape
from pathlib import Path

from organizer import UNKNOWN_DEPT, parse_filename

FIELDS = ("department", "year", "course_code", "title", "filename", "archive_path")


def _is_pdf(path: Path) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as file:
        return b"%PDF-" in file.read(1024)


def build_catalog(src: Path) -> list[dict[str, str]]:
    source_root = src.resolve()
    if not source_root.is_dir():
        raise FileNotFoundError(f"Collection directory not found: {src}")

    entries = []
    for path in source_root.rglob("*"):
        if not _is_pdf(path):
            continue

        relative = path.relative_to(source_root)
        info = parse_filename(path.name) or {}
        department = relative.parts[0] if len(relative.parts) > 2 else UNKNOWN_DEPT
        folder_year = relative.parts[-2] if len(relative.parts) > 1 else ""
        year = folder_year if folder_year.isdigit() else info.get("year") or ""

        entries.append(
            {
                "department": department,
                "year": year,
                "course_code": info.get("code") or "",
                "title": info.get("title") or "",
                "filename": path.name,
                "archive_path": relative.as_posix(),
            }
        )

    return sorted(
        entries,
        key=lambda entry: (
            entry["department"].casefold(),
            entry["year"],
            entry["course_code"].casefold(),
            entry["filename"].casefold(),
        ),
    )


def _safe_csv_value(value: str) -> str:
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def write_catalog(entries: list[dict[str, str]], html_path: Path, csv_path: Path) -> None:
    html_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(
            {
                field: _safe_csv_value(entry[field])
                for field in FIELDS
            }
            for entry in entries
        )

    rows = "\n".join(
        "      <tr>" + "".join(f"<td>{escape(entry[field])}</td>" for field in FIELDS) + "</tr>"
        for entry in entries
    )
    headers = "".join(
        f'<th scope="col">{escape(field.replace("_", " ").title())}</th>'
        for field in FIELDS
    )
    document = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Sharda Question Papers</title>
  </head>
  <body>
    <main>
      <h1>Sharda Question Papers</h1>
      <p>{len(entries)} papers in the collection.</p>
      <label for="search">Search the catalog</label>
      <input id="search" type="search" autocomplete="off">
      <table>
        <thead><tr>{headers}</tr></thead>
        <tbody>
{rows}
        </tbody>
      </table>
    </main>
    <script>
      const search = document.querySelector("#search");
      search.addEventListener("input", () => {{
        const query = search.value.toLowerCase();
        document.querySelectorAll("tbody tr").forEach((row) => {{
          row.hidden = !row.textContent.toLowerCase().includes(query);
        }});
      }});
    </script>
  </body>
</html>
"""
    html_path.write_text(document, encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate an HTML and CSV PDF catalog.")
    parser.add_argument("--src", default="./papers", help="Organized PDF collection")
    parser.add_argument("--html", default="./catalog/index.html", help="HTML catalog output")
    parser.add_argument("--csv", default="./catalog/papers.csv", help="CSV catalog output")
    args = parser.parse_args(argv)

    entries = build_catalog(Path(args.src).expanduser())
    write_catalog(entries, Path(args.html).expanduser(), Path(args.csv).expanduser())
    print(f"Indexed {len(entries)} PDFs.")
    print(f"HTML: {Path(args.html).expanduser().resolve()}")
    print(f"CSV : {Path(args.csv).expanduser().resolve()}")


if __name__ == "__main__":
    main()
