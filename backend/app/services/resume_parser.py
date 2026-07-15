"""Resume parsing service.

Supports PDF (via pdfplumber) and DOCX (via python-docx).
Uses regex/heuristics to extract structured fields from raw text.
"""
import io
import re
from typing import Optional

import pdfplumber
from docx import Document

from app.models.resume import ContactInfo, Education, ParsedResume, WorkExperience

# ---------------------------------------------------------------------------
# Section-header detection
# ---------------------------------------------------------------------------

_SECTION_PATTERNS = {
    "experience": re.compile(
        r"^(work\s+)?experience|employment\s+history|professional\s+experience",
        re.IGNORECASE | re.MULTILINE,
    ),
    "education": re.compile(
        r"^education|academic\s+background|qualifications",
        re.IGNORECASE | re.MULTILINE,
    ),
    "skills": re.compile(
        r"^(technical\s+)?skills|core\s+competencies|technologies",
        re.IGNORECASE | re.MULTILINE,
    ),
    "summary": re.compile(
        r"^(professional\s+)?summary|objective|profile",
        re.IGNORECASE | re.MULTILINE,
    ),
}

_DATE_RANGE_RE = re.compile(
    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    r"[\s,]*\d{4}\s*[-–—]\s*"
    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    r"[\s,]*\d{4}|"
    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    r"[\s,]*\d{4}\s*[-–—]\s*[Pp]resent|"
    r"\d{4}\s*[-–—]\s*(\d{4}|[Pp]resent)",
    re.IGNORECASE,
)

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(
    r"(\+?\d{1,3}[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}"
)
_URL_RE = re.compile(
    r"(https?://[^\s]+|linkedin\.com/in/[^\s]+|github\.com/[^\s]+)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Text extraction helpers
# ---------------------------------------------------------------------------


def _extract_text_from_pdf(content: bytes) -> tuple[str, bool]:
    """Return (text, has_multi_column_hint) from PDF bytes."""
    text_parts: list[str] = []
    multi_column_hint = False

    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)

            # Heuristic for multi-column: if bounding boxes of words span
            # two distinct horizontal clusters we flag it.
            words = page.extract_words()
            if words:
                x_positions = [w["x0"] for w in words]
                if x_positions:
                    mid = (max(x_positions) + min(x_positions)) / 2
                    left = sum(1 for x in x_positions if x < mid)
                    right = sum(1 for x in x_positions if x >= mid)
                    # If both halves have substantial content, likely multi-column
                    if left > 10 and right > 10 and abs(left - right) < left * 0.6:
                        multi_column_hint = True

    return "\n".join(text_parts), multi_column_hint


def _extract_text_from_docx(content: bytes) -> str:
    """Return plain text from DOCX bytes."""
    doc = Document(io.BytesIO(content))
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    # Also extract text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    paragraphs.append(cell_text)
    return "\n".join(paragraphs)


# ---------------------------------------------------------------------------
# Structured field extraction helpers
# ---------------------------------------------------------------------------


def _extract_contact(text: str) -> ContactInfo:
    """Extract contact info from raw resume text."""
    lines = text.splitlines()

    # Name heuristic: first non-empty line that has no special chars and ≥2 words
    name: Optional[str] = None
    for line in lines[:6]:
        stripped = line.strip()
        if stripped and len(stripped.split()) >= 2 and not _EMAIL_RE.search(stripped):
            # Avoid lines that are clearly headers or URLs
            if not re.search(r"http|@|resume|cv", stripped, re.IGNORECASE):
                name = stripped
                break

    email_match = _EMAIL_RE.search(text)
    phone_match = _PHONE_RE.search(text)
    links = _URL_RE.findall(text)

    return ContactInfo(
        name=name,
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0) if phone_match else None,
        links=list(dict.fromkeys(links)),  # deduplicate, preserve order
    )


def _split_into_sections(text: str) -> dict[str, str]:
    """Split resume text into named sections using header detection."""
    lines = text.splitlines()
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"

    for line in lines:
        stripped = line.strip()
        matched_section: Optional[str] = None
        for section_name, pattern in _SECTION_PATTERNS.items():
            # Only treat as a header if the line is short and matches
            if pattern.match(stripped) and len(stripped) < 60:
                matched_section = section_name
                break
        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)

    return {k: "\n".join(v) for k, v in sections.items()}


def _extract_skills(skills_section: str) -> list[str]:
    """Extract individual skills from the skills section text."""
    # Split on common delimiters: commas, pipes, bullets, newlines
    raw = re.split(r"[,|•·\n]+", skills_section)
    skills: list[str] = []
    for item in raw:
        item = item.strip().strip("-").strip()
        # Keep items that look like skills (not too long, not empty)
        if item and len(item) < 60 and not item.lower().startswith("skill"):
            skills.append(item)
    return skills


def _extract_experience(experience_section: str) -> list[WorkExperience]:
    """Parse work experience entries from the experience section text."""
    entries: list[WorkExperience] = []
    if not experience_section.strip():
        return entries

    lines = [l for l in experience_section.splitlines() if l.strip()]
    current: Optional[dict] = None

    for line in lines:
        stripped = line.strip()
        date_match = _DATE_RANGE_RE.search(stripped)

        if date_match:
            # Line likely describes a role with dates
            if current:
                entries.append(WorkExperience(**current))
            current = {
                "company": None,
                "title": None,
                "dates": date_match.group(0),
                "bullets": [],
            }
            # Try to extract title/company from same line (before date)
            pre_date = stripped[: date_match.start()].strip().strip("|–-—").strip()
            if pre_date:
                parts = re.split(r"\s*[|,@at]\s*", pre_date, maxsplit=1)
                if len(parts) == 2:
                    current["title"] = parts[0].strip()
                    current["company"] = parts[1].strip()
                else:
                    current["title"] = parts[0].strip()
        elif current is not None:
            if stripped.startswith(("-", "•", "·", "▪", "*")):
                current["bullets"].append(stripped.lstrip("-•·▪* ").strip())
            elif current["company"] is None and stripped:
                current["company"] = stripped
        else:
            # First entry without an explicit date line yet
            current = {
                "company": stripped,
                "title": None,
                "dates": None,
                "bullets": [],
            }

    if current:
        entries.append(WorkExperience(**current))

    return entries


def _extract_education(education_section: str) -> list[Education]:
    """Parse education entries from the education section text."""
    entries: list[Education] = []
    if not education_section.strip():
        return entries

    lines = [l for l in education_section.splitlines() if l.strip()]
    current: Optional[dict] = None

    degree_re = re.compile(
        r"(B\.?S\.?|B\.?A\.?|M\.?S\.?|M\.?A\.?|Ph\.?D\.?|Bachelor|Master|Doctor|"
        r"Associate|B\.?Tech|M\.?Tech|MBA|BE|ME|BEng|MEng)",
        re.IGNORECASE,
    )

    for line in lines:
        stripped = line.strip()
        date_match = _DATE_RANGE_RE.search(stripped)
        degree_match = degree_re.search(stripped)

        if degree_match or date_match:
            if current:
                entries.append(Education(**current))
            current = {
                "institution": None,
                "degree": stripped if not date_match else stripped[: date_match.start()].strip(),
                "dates": date_match.group(0) if date_match else None,
            }
        elif current is not None and current["institution"] is None and stripped:
            current["institution"] = stripped
        elif stripped:
            if current is None:
                current = {"institution": stripped, "degree": None, "dates": None}

    if current:
        entries.append(Education(**current))

    return entries


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def parse_resume(content: bytes, filename: str) -> ParsedResume:
    """Parse a resume from raw file bytes.

    Args:
        content: Raw file bytes (PDF or DOCX).
        filename: Original filename, used to detect format.

    Returns:
        ParsedResume with structured fields.

    Raises:
        ValueError: If the file format is unsupported or parsing fails.
    """
    lower_name = filename.lower()
    multi_column = False

    if lower_name.endswith(".pdf"):
        raw_text, multi_column = _extract_text_from_pdf(content)
    elif lower_name.endswith(".docx"):
        raw_text = _extract_text_from_docx(content)
    else:
        raise ValueError(
            f"Unsupported file format '{filename}'. Only PDF and DOCX are supported."
        )

    if not raw_text.strip():
        raise ValueError("Could not extract any text from the uploaded file.")

    sections = _split_into_sections(raw_text)
    contact = _extract_contact(raw_text)
    skills = _extract_skills(sections.get("skills", ""))
    experience = _extract_experience(sections.get("experience", ""))
    education = _extract_education(sections.get("education", ""))

    return ParsedResume(
        raw_text=raw_text,
        contact=contact,
        skills=skills,
        experience=experience,
        education=education,
    )
