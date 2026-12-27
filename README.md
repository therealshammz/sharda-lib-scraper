# Sharda Library Paper Scraper

A local command-line tool for collecting, organizing, and indexing Sharda University question papers. Run downloads only from a network that already provides authorized access to the library; this tool does not work around campus restrictions or automate sign-in.

The public [catalog](catalog/index.html) lists metadata and archive paths. The PDF collection is distributed separately from the source repository through [GitHub Releases](https://github.com/therealshammz/sharda-lib-scraper/releases).

## Requirements

- Python 3.10 or newer
- A network connection to the Sharda library when fetching live pages

Install dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Use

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
