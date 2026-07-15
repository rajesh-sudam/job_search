"""Unit tests for the resume parser service."""
import io
import textwrap

import pytest
from docx import Document

from app.services.resume_parser import (
    _extract_contact,
    _extract_education,
    _extract_experience,
    _extract_skills,
    _split_into_sections,
    parse_resume,
)


# ---------------------------------------------------------------------------
# Sample resume text fixture
# ---------------------------------------------------------------------------

SAMPLE_RESUME_TEXT = textwrap.dedent("""\
    Jane Doe
    jane.doe@example.com | +1 (555) 123-4567 | https://linkedin.com/in/janedoe | https://github.com/janedoe

    Summary
    Experienced software engineer with 5 years of expertise in Python and cloud technologies.

    Skills
    Python, FastAPI, Django, Docker, Kubernetes, PostgreSQL, AWS, Git, CI/CD, REST APIs

    Experience
    Senior Software Engineer | TechCorp Inc | Jan 2021 - Present
    - Designed and deployed microservices architecture on AWS
    - Led a team of 4 engineers to deliver a new product feature on schedule
    - Improved API response time by 40% through query optimization

    Software Engineer | StartupXYZ | Jun 2018 - Dec 2020
    - Built a real-time data pipeline using Python and Kafka
    - Implemented CI/CD pipelines with GitHub Actions and Docker

    Education
    Bachelor of Science in Computer Science | State University | 2014 - 2018
""")


# ---------------------------------------------------------------------------
# Contact extraction tests
# ---------------------------------------------------------------------------

class TestExtractContact:
    def test_email_extracted(self):
        contact = _extract_contact(SAMPLE_RESUME_TEXT)
        assert contact.email == "jane.doe@example.com"

    def test_phone_extracted(self):
        contact = _extract_contact(SAMPLE_RESUME_TEXT)
        assert contact.phone is not None
        assert "555" in contact.phone

    def test_links_extracted(self):
        contact = _extract_contact(SAMPLE_RESUME_TEXT)
        assert any("linkedin" in link for link in contact.links)
        assert any("github" in link for link in contact.links)

    def test_name_extracted(self):
        contact = _extract_contact(SAMPLE_RESUME_TEXT)
        assert contact.name == "Jane Doe"

    def test_no_email(self):
        contact = _extract_contact("John Smith\n+1 555 000 1234")
        assert contact.email is None

    def test_no_phone(self):
        contact = _extract_contact("Alice\nalice@test.com")
        assert contact.phone is None


# ---------------------------------------------------------------------------
# Section splitting tests
# ---------------------------------------------------------------------------

class TestSplitIntoSections:
    def test_sections_detected(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        assert "skills" in sections
        assert "experience" in sections
        assert "education" in sections

    def test_skills_section_contains_python(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        assert "Python" in sections["skills"]

    def test_experience_section_contains_techcorp(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        assert "TechCorp" in sections["experience"]

    def test_education_section_present(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        assert "University" in sections["education"]


# ---------------------------------------------------------------------------
# Skills extraction tests
# ---------------------------------------------------------------------------

class TestExtractSkills:
    def test_skills_extracted(self):
        skills_section = "Python, FastAPI, Docker, AWS, PostgreSQL"
        skills = _extract_skills(skills_section)
        assert "Python" in skills
        assert "FastAPI" in skills
        assert "Docker" in skills

    def test_empty_section_returns_empty_list(self):
        assert _extract_skills("") == []

    def test_pipe_separated_skills(self):
        skills = _extract_skills("Java | Scala | Spark | Hadoop")
        assert "Java" in skills
        assert "Scala" in skills

    def test_newline_separated_skills(self):
        skills = _extract_skills("Python\nJavaScript\nReact")
        assert "Python" in skills
        assert "JavaScript" in skills


# ---------------------------------------------------------------------------
# Experience extraction tests
# ---------------------------------------------------------------------------

class TestExtractExperience:
    def test_experience_entries_parsed(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        exp = _extract_experience(sections["experience"])
        assert len(exp) >= 1

    def test_experience_has_bullets(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        exp = _extract_experience(sections["experience"])
        all_bullets = [b for e in exp for b in e.bullets]
        assert len(all_bullets) >= 1

    def test_empty_section(self):
        assert _extract_experience("") == []

    def test_dates_captured(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        exp = _extract_experience(sections["experience"])
        dates = [e.dates for e in exp if e.dates]
        assert len(dates) >= 1


# ---------------------------------------------------------------------------
# Education extraction tests
# ---------------------------------------------------------------------------

class TestExtractEducation:
    def test_education_entries_parsed(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        edu = _extract_education(sections["education"])
        assert len(edu) >= 1

    def test_empty_section(self):
        assert _extract_education("") == []


# ---------------------------------------------------------------------------
# Full parse_resume tests (DOCX and synthetic text)
# ---------------------------------------------------------------------------

def _make_docx_bytes(text: str) -> bytes:
    """Create a minimal DOCX file in memory with the given text."""
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


class TestParseResume:
    def test_parse_docx_returns_parsed_resume(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        result = parse_resume(docx_bytes, "resume.docx")
        assert result.raw_text.strip()
        assert result.contact.email == "jane.doe@example.com"
        assert len(result.skills) > 0

    def test_parse_unsupported_format_raises(self):
        with pytest.raises(ValueError, match="Unsupported file format"):
            parse_resume(b"some content", "resume.txt")

    def test_parse_empty_docx_raises(self):
        doc = Document()
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        with pytest.raises(ValueError, match="Could not extract any text"):
            parse_resume(buf.read(), "empty.docx")

    def test_parse_docx_skills_populated(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        result = parse_resume(docx_bytes, "resume.docx")
        assert "Python" in result.skills

    def test_parse_docx_experience_populated(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        result = parse_resume(docx_bytes, "resume.docx")
        assert len(result.experience) >= 1
