# Sharda CSE Question Paper Scraper

A CSE-focused tool and paper catalog for Sharda University students. The repository includes a preview-first scraper, an organizer, a searchable HTML catalog, and downloadable papers.

## Find and download papers

1. [Download the latest paper archive (ZIP)](https://github.com/therealshammz/sharda-lib-scraper/releases/latest/download/sharda-question-papers.zip) and extract it.
2. Open `Computer Science Engineering/` and choose the year folder for CSE papers.
3. Download and open the [HTML catalog](catalog/index.html) locally to search by department, course code, or year, or browse the [CSV index](catalog/papers.csv) in GitHub. The CSE entries are listed as **Computer Science Engineering**.

**Scope note:** This project is intended for CSE students, but the current public archive is the full collection: 3,328 papers across 70 department/category folders. The `Computer Science Engineering/` folder contains 244 papers in the current catalog. The archive is public and downloadable worldwide.

The [release page](https://github.com/therealshammz/sharda-lib-scraper/releases) also provides the archive's SHA-256 checksum. The collection is kept out of Git history because of its size.

## Scraper and organizer

Run downloads only from a network that already provides authorized access to the library. This tool does not work around campus restrictions or automate sign-in.

## Requirements

- Python 3.10 or newer
- A network connection to the Sharda library when fetching live pages

Install dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

### Install

Start with a preview. The fetch command does not create its output directory or download files unless `--apply` is passed:

```bash
python sharda_papers.py fetch --url "https://LIBRARY-URL/item/123"
python sharda_papers.py fetch --url "https://LIBRARY-URL/item/123" --out ./pdfs --apply
```

You can also fetch links from a locally saved HTML page:

```bash
python sharda_papers.py fetch --file page.html --base-url "https://LIBRARY-URL/item/123" --out ./pdfs
```

Organizing files is also preview-only by default. Review the planned destinations before applying moves:

```bash
python sharda_papers.py organize --src ./pdfs --dst ./organized
python sharda_papers.py organize --src ./pdfs --dst ./organized --apply
```

Generate a searchable HTML catalog and a CSV index from an organized collection:

```bash
python sharda_papers.py catalog --src ./organized
```

Use `python sharda_papers.py --help` or append `--help` to `fetch`, `organize`, or `catalog` for command options. Downloads require access that the current machine already has. Only links on the page's same origin are followed; the tool does not collect credentials, use proxies, or bypass network controls.

## Collection and permissions

The PDF archive is separate from the source history because it is a large data collection. Public releases make every included file available to anyone on the internet. Only publish papers for which you have permission to redistribute publicly, and review the exact archive contents before each release. The MIT license below applies to the software only, not to the papers.

The catalog contains filenames, course codes, years, departments, and paths within the release archive. It does not extract or publish PDF text.

## Development

Run the unit tests with:

```bash
python -m unittest discover -v
```

The local `papers/` directory, virtual environments, downloaded files, and temporary archives are intentionally excluded from Git.
