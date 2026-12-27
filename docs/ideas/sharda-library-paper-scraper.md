# Sharda Library Paper Scraper

## Problem Statement

How might we help Sharda students who can access the library on campus collect, safely organize, and browse question papers?

## Recommended Direction

Build a local guided Python CLI that fetches papers only from pages reachable on the campus network, previews planned downloads and file moves, and requires confirmation before applying them. Generate a searchable HTML catalog and CSV metadata.

Publish MIT-licensed source and the catalog in `therealshammz/sharda-lib-scraper`. Publish the 3,328-PDF (~500 MB) collection as a separate versioned GitHub release archive rather than in source Git history. Public access to the release is intentional, based on the user's confirmation that redistribution permission covers the collection and public GitHub access. The code license does not license the papers.

## Key Assumptions to Validate

- Redistribution permission covers every PDF in the archive and unrestricted public GitHub access.
- Intended users can reach the source pages while connected to the campus network.
- DSpace pages and filenames provide enough stable metadata to build a useful catalog.

## MVP Scope

- Guided local CLI with preview-and-confirm before downloading or moving files.
- Safe file handling, an HTML catalog, and CSV metadata.
- Documentation and focused tests.
- Source repository separate from the PDF release archive.

## Not Doing (and Why)

- Web interface: adds deployment complexity beyond the first useful release.
- Login automation, proxies, or network workarounds: downloads must use the user's existing campus access.
- PDFs in normal Git history: the collection is large and should be versioned separately.

## Open Questions

- What exact DSpace collection URL(s) should the CLI support?
- Is the current `papers/` tree the exact release corpus, or should any folders or files be excluded?
