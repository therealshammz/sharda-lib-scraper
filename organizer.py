#!/usr/bin/env python3
"""
Classify and rename Sharda University question papers.

This script parses flat directories of PDFs using a dual-method approach:
  1. Filename Parsing: Extracts Course Code, Course Title, Year, and Duplicate indicators.
  2. PDF Content Extraction (Optional): Attempts to read the first page of the PDF
     using `pypdf` to dynamically discover the School and Department names.
     Falls back to a static prefix map if the PDF text is unreadable or non-OCR.

Usage  : python sharda_papers.py organize --src ./pdfs --dst ./organized [--apply]
"""

import re
import logging
import shutil
import argparse
from pathlib import Path

# Suppress noisy pypdf warnings (e.g., "Advanced encoding /SymbolSetEncoding not implemented yet")
logging.getLogger("pypdf").setLevel(logging.ERROR)

# Fallback department mapping if PDF text mining fails or pypdf is not installed
DEPT_FALLBACK = {
    "AGL": "Agriculture",
    "AIS": "Artificial Intelligence",
    "AUT": "Automobile Engineering",
    "BAG": "Agriculture (IGNOU)",
    "BAN": "Agriculture Economics (IGNOU)",
    "BAX": "Agribusiness",
    "BBI": "Bioinformatics",
    "BBT": "Biotechnology",
    "BBY": "Biochemistry",
    "BCA": "Computer Applications",
    "BCO": "Computer Science (BCA/BCO)",
    "BCY": "Chemistry (Honours)",
    "BDA": "Data Analytics",
    "BDT": "Dialysis Technology",
    "BEN": "Environmental Science",
    "BHM": "Mathematics (Honours)",
    "BIC": "Biochemistry (Honours)",
    "BIH": "Radiology & Imaging",
    "BMB": "Microbiology",
    "BMH": "Medical Lab Technology (BMH)",
    "BMT": "Medical Lab Technology (BMT)",
    "BND": "Nutrition & Dietetics",
    "BPH": "Physics (Honours)",
    "BSB": "Biotechnology (BSB)",
    "BSI": "Basic Sciences (Integrated)",
    "BSM": "Microbiology (Honours)",
    "BSZ": "Zoology (Honours)",
    "BTY": "Biotechnology (BTech)",
    "BZO": "Zoology",
    "CBT": "Blockchain Technology",
    "CHE": "Chemistry",
    "CHY": "Chemistry (Engineering)",
    "CMS": "Mathematics & Statistics",
    "CSA": "AI & Machine Learning",
    "CSC": "Cybersecurity",
    "CSD": "Data Science",
    "CSE": "Computer Science Engineering",
    "CSI": "Internet of Things",
    "CSM": "Computer Science (Minor)",
    "CSP": "Computer Science (Foundation)",
    "CSR": "AR/VR & Immersive Tech",
    "CSX": "Full-Stack Development",
    "CTV": "Cloud Technology",
    "CVL": "Civil Engineering",
    "CVP": "Civil Engineering (Foundation)",
    "ECE": "Electronics & Communication Engineering",
    "EEE": "Electrical & Electronics Engineering",
    "EVS": "Environmental Studies",
    "FPE": "Food Process Engineering",
    "FSC": "Forensic Science Chemistry",
    "FST": "Food Science & Technology",
    "HAN": "Human Anatomy",
    "HMM": "Humanities & Management",
    "HPY": "Human Physiology",
    "INT": "Information Technology",
    "KVE": "Values & Professional Ethics",
    "MCB": "Microbiology (Clinical)",
    "MEC": "Mechanical Engineering",
    "MEP": "Mechanical Engineering (Foundation)",
    "MSM": "Mathematics (Foundation)",
    "MTH": "Mathematics",
    "OEC": "Open Elective",
    "OPE": "Open Elective",
    "PHR": "Renewable Energy",
    "PHS": "Physics (Honours/Science)",
    "PHY": "Physics (Engineering)",
    "RMS": "Research Methodology",
    "SEB": "Education (B.Ed)",
    "SHS": "Sports & NCC",
    "VAC": "Value Added Course",
}

UNKNOWN_DEPT = "Miscellaneous"

# Try to import pypdf for reading PDF contents directly
try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False


# ── Filename Parser ───────────────────────────────────────────────────────────

def parse_filename(name: str) -> dict | None:
    stem = Path(name).stem.strip("'\"").strip()

    # Extract Year: "2024-25" or "2021-22" -> 2024 or 2021
    year = None
    year_match = re.search(r"\b(19\d{2}|20\d{2})(?:-\d{2,4})?\b", stem)
    if year_match:
        year = year_match.group(1)

    # Extract Duplicate pattern: "(2)" or "(3)" at the tail end of the name
    duplicate = None
    dup_match = re.search(r"\((\d+)\)\s*$", stem)
    if dup_match:
        duplicate = dup_match.group(1)

    # Clean the string for core parsing (strip out year patterns and trailing duplicate flags)
    clean_stem = re.sub(r"\b(?:19|20)\d{2}(?:-\d{2,4})?.*$", "", stem).strip()
    clean_stem = re.sub(r"\(\d+\)\s*$", "", clean_stem).strip()

    # Special Case: CSI_061_16908 (or with underscores, e.g. COC_101_31109 SET-B)
    underscore_match = re.match(r"^([A-Z]{2,4})_(\d{3})(?:_\d+)?.*$", clean_stem, re.IGNORECASE)
    if underscore_match:
        prefix = underscore_match.group(1).upper()
        number = underscore_match.group(2)
        return {
            "prefix": prefix,
            "code": f"{prefix} {number}",
            "title": None,
            "year": year,
            "duplicate": duplicate,
        }

    # Special Case: "DEEP LEARNING AND WEB (620)" where title comes first, and code is missing prefix
    # We find the first uppercase word of 2-4 letters inside the filename to use as our fallback prefix.
    implicit_prefix_match = re.match(r"^([A-Z]{2,4})\b", clean_stem)
    prefix_fallback = implicit_prefix_match.group(1).upper() if implicit_prefix_match else None

    # Extraction patterns
    code = None
    title = None

    # Pattern A: Standard Course Code first, then Course Title (e.g., "MTH 142 CALCULUS AND...")
    pattern_a = re.match(r"^([A-Z]{2,4})\s*[-_]?\s*(\d{3})\s+(.+)$", clean_stem, re.IGNORECASE)

    # Pattern B: Course Title first, then Course Code in parentheses (e.g., "AD HOC WIRELESS NETWORKS (CSE628)")
    pattern_b = re.match(r"^(.+?)\s*\(([A-Z]{2,4})\s*[-_]?\s*(\d{3})\)$", clean_stem, re.IGNORECASE)

    # Pattern C: Title first, then course number inside parentheses with NO prefix (e.g., "DEEP LEARNING AND WEB (620)")
    pattern_c = re.match(r"^(.+?)\s*\((\d{3})\)$", clean_stem, re.IGNORECASE)

    if pattern_a:
        prefix = pattern_a.group(1).upper()
        number = pattern_a.group(2)
        code = f"{prefix} {number}"
        title = pattern_a.group(3).strip()
    elif pattern_b:
        prefix = pattern_b.group(2).upper()
        number = pattern_b.group(3)
        code = f"{prefix} {number}"
        title = pattern_b.group(1).strip()
    elif pattern_c and prefix_fallback:
        prefix = prefix_fallback
        number = pattern_c.group(2)
        code = f"{prefix} {number}"
        title = pattern_c.group(1).strip()
    else:
        # Fallback: Just look for a Course Code anywhere in the clean string
        code_match = re.search(r"\b([A-Z]{2,4})\s*[-_]?\s*(\d{3})\b", clean_stem, re.IGNORECASE)
        if code_match:
            prefix = code_match.group(1).upper()
            number = code_match.group(2)
            code = f"{prefix} {number}"
            title_part = clean_stem.replace(code_match.group(0), "").strip()
            title = re.sub(r"\s+", " ", title_part) if title_part else None
        else:
            return None

    # Clean up excess annotations in title (like Term/B.Sc. info)
    if title:
        title = re.sub(r"\bB\.?Sc\.?\b.*$", "", title, flags=re.IGNORECASE).strip()
        title = re.sub(r"\bTERM-\d+\b.*$", "", title, flags=re.IGNORECASE).strip()
        title = title.strip("-_() ")
        title = title or None

    return {
        "prefix": prefix,
        "code": code,
        "title": title,
        "year": year,
        "duplicate": duplicate,
    }


# ── PDF Content Inspector ─────────────────────────────────────────────────────

def extract_metadata_from_pdf(pdf_path: Path) -> dict:
    """
    Reads the first page of the PDF to extract organizational headers.
    Looks specifically for School name and Department name.
    """
    metadata = {"school": None, "department": None}

    if not PYPDF_AVAILABLE:
        return metadata

    try:
        with open(pdf_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            if len(reader.pages) > 0:
                first_page_text = reader.pages[0].extract_text()
                if first_page_text:
                    # Look for School info (e.g. "School of Engineering and Technology" or "School of Basic Sciences and Research")
                    school_match = re.search(
                        r"(?:School\s+of\s+)([\w\s&,]+?)(?=\n|\r|Department|Dept|Branch|\d|$)",
                        first_page_text,
                        re.IGNORECASE
                    )
                    # Look for Department info (e.g. "Department of Computer Science and Engineering")
                    dept_match = re.search(
                        r"(?:Department\s+of\s+|Dept\.\s+of\s+)([\w\s&,]+?)(?=\n|\r|School|Course|\d|$)",
                        first_page_text,
                        re.IGNORECASE
                    )

                    if school_match:
                        metadata["school"] = school_match.group(1).strip()
                    if dept_match:
                        metadata["department"] = dept_match.group(1).strip()
    except (OSError, ValueError, pypdf.errors.PdfReadError) as exc:
        logging.warning("Could not inspect PDF %s: %s", pdf_path.name, exc)

    return metadata


def determine_destination_folder(info: dict, pdf_path: Path) -> str:
    """
    Determines the department/school hierarchy folder dynamically using
    mined PDF text, falling back gracefully to static prefix-mapping.
    """
    pdf_meta = extract_metadata_from_pdf(pdf_path)

    # 1. If we got department name directly from PDF content, use it!
    if pdf_meta["department"]:
        return safe_folder_name(pdf_meta["department"])

    # 2. Fall back to School name if department is missing but school is found
    if pdf_meta["school"]:
        return safe_folder_name(pdf_meta["school"])

    # 3. Fall back to static prefix mapping
    prefix = info.get("prefix")
    return DEPT_FALLBACK.get(prefix, UNKNOWN_DEPT)


def safe_folder_name(value: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value).strip(" .")
    if name in {"", ".", ".."}:
        return UNKNOWN_DEPT
    return name[:120]


def build_new_name(info: dict) -> str:
    year_str = info["year"] if info["year"] else "UNKNOWN_YEAR"
    name = f"{info['code']} - {year_str}"
    if info["duplicate"]:
        name += f" ({info['duplicate']})"
    return name + ".pdf"


# ── Main Logic ────────────────────────────────────────────────────────────────

def build_plan(src: Path, dst: Path) -> list[tuple[Path, Path]]:
    source_root = src.resolve()
    destination_root = dst.resolve()
    if (
        source_root == destination_root
        or source_root in destination_root.parents
        or destination_root in source_root.parents
    ):
        raise ValueError("Source and destination directories must not overlap")

    if not src.is_dir():
        raise FileNotFoundError(f"Source directory not found: {src}")

    pdf_files = sorted(
        path for path in src.iterdir()
        if not path.is_symlink() and path.is_file() and path.suffix.lower() == ".pdf"
    )
    plan = []
    planned_destinations = set()

    for pdf in pdf_files:
        info = parse_filename(pdf.name)
        if not info:
            continue

        folder_name = safe_folder_name(determine_destination_folder(info, pdf))
        year_str = info["year"] or "UNKNOWN_YEAR"
        destination_dir = destination_root / folder_name / year_str
        candidate = destination_dir / build_new_name(info)
        counter = 1
        while candidate.exists() or candidate in planned_destinations:
            candidate = destination_dir / f"{candidate.stem} _dup{counter}{candidate.suffix}"
            counter += 1

        if not candidate.resolve().is_relative_to(destination_root):
            raise ValueError(f"Destination escapes output directory: {candidate}")

        planned_destinations.add(candidate)
        plan.append((pdf, candidate))

    return plan


def organize(src: Path, dst: Path, dry_run: bool = True):
    pdf_files = sorted(
        path for path in src.iterdir()
        if src.is_dir() and not path.is_symlink() and path.is_file() and path.suffix.lower() == ".pdf"
    )
    plan = build_plan(src, dst)
    planned_sources = {source for source, _ in plan}

    if not pdf_files:
        print(f"No PDF files found in source directory: {src}")
        return

    if not PYPDF_AVAILABLE:
        print("  [INFO] 'pypdf' package not installed. Dynamic PDF content extraction disabled.")
        print("         To enable PDF content extraction, install project dependencies.\n")

    for pdf in pdf_files:
        if pdf not in planned_sources:
            print(f"  [SKIP] Unparseable filename structure: {pdf.name}")

    action = "DRY" if dry_run else "MOVE"
    for source, destination in plan:
        print(f"  [{action}] {source.name}\n        -> {destination}")
        if not dry_run:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                raise FileExistsError(f"Destination appeared during processing: {destination}")
            shutil.move(str(source), destination)

    print("\n" + "-" * 60)
    print(f"  {'[DRY RUN] ' if dry_run else ''}Processing complete.")
    print(f"  Organized successfully : {len(plan)}")
    print(f"  Skipped (unparsed)     : {len(pdf_files) - len(plan)}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Organize Sharda University question papers.")
    parser.add_argument("--src", default="./pdfs", help="Source directory of flat PDFs")
    parser.add_argument("--dst", default="./organized", help="Destination root directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Move files shown in the preview")
    mode.add_argument("--dry-run", action="store_true", help="Preview only (the default)")
    args = parser.parse_args(argv)

    src = Path(args.src).expanduser().resolve()
    dst = Path(args.dst).expanduser().resolve()

    if not src.is_dir():
        parser.error(f"Source directory not found: {src}")

    print(f"Source : {src}")
    print(f"Dest   : {dst}")
    dry_run = not args.apply
    print(f"Mode   : {'PREVIEW' if dry_run else 'APPLY'}\n")

    organize(src, dst, dry_run=dry_run)


if __name__ == "__main__":
    main()