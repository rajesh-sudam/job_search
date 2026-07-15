"""Integration tests for the FastAPI endpoints."""
import io
import textwrap

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_docx_bytes(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


SAMPLE_RESUME_TEXT = textwrap.dedent("""\
    Jane Doe
    jane.doe@example.com | +1 (555) 123-4567 | https://linkedin.com/in/janedoe

    Skills
    Python, FastAPI, Docker, AWS, PostgreSQL

    Experience
    Senior Software Engineer | TechCorp | Jan 2021 - Present
    - Built scalable microservices
    - Managed cloud infrastructure

    Education
    Bachelor of Science in Computer Science | State University | 2014 - 2018
""")

SAMPLE_JD = (
    "We are looking for a Python developer with FastAPI experience, "
    "Docker, and PostgreSQL knowledge. AWS cloud experience preferred."
)


# ---------------------------------------------------------------------------
# Health endpoint tests
# ---------------------------------------------------------------------------

class TestHealthEndpoints:
    def test_root_returns_200(self):
        response = client.get("/")
        assert response.status_code == 200

    def test_root_response_has_status_ok(self):
        response = client.get("/")
        assert response.json()["status"] == "ok"

    def test_health_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# Parse endpoint tests
# ---------------------------------------------------------------------------

class TestParseEndpoint:
    def test_parse_docx_returns_200(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        response = client.post(
            "/api/resume/parse",
            files={"file": ("resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert response.status_code == 200

    def test_parse_docx_response_structure(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        response = client.post(
            "/api/resume/parse",
            files={"file": ("resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        data = response.json()
        assert "raw_text" in data
        assert "contact" in data
        assert "skills" in data
        assert "experience" in data
        assert "education" in data

    def test_parse_docx_contact_email(self):
        docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
        response = client.post(
            "/api/resume/parse",
            files={"file": ("resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        data = response.json()
        assert data["contact"]["email"] == "jane.doe@example.com"

    def test_parse_unsupported_format_returns_415(self):
        response = client.post(
            "/api/resume/parse",
            files={"file": ("resume.txt", b"plain text content", "text/plain")},
        )
        assert response.status_code == 415

    def test_parse_empty_file_returns_422(self):
        response = client.post(
            "/api/resume/parse",
            files={"file": ("empty.docx", b"", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert response.status_code in (400, 422)

    def test_parse_missing_file_returns_422(self):
        response = client.post("/api/resume/parse")
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# ATS Score endpoint tests
# ---------------------------------------------------------------------------

class TestATSScoreEndpoint:
    def test_ats_score_returns_200(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": SAMPLE_RESUME_TEXT, "job_description": SAMPLE_JD},
        )
        assert response.status_code == 200

    def test_ats_score_response_structure(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": SAMPLE_RESUME_TEXT, "job_description": SAMPLE_JD},
        )
        data = response.json()
        assert "overall_score" in data
        assert "matched_keywords" in data
        assert "missing_keywords" in data
        assert "red_flags" in data
        assert "suggestions" in data

    def test_ats_score_in_valid_range(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": SAMPLE_RESUME_TEXT, "job_description": SAMPLE_JD},
        )
        score = response.json()["overall_score"]
        assert 0 <= score <= 100

    def test_ats_score_empty_resume_returns_400(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": "", "job_description": SAMPLE_JD},
        )
        assert response.status_code == 400

    def test_ats_score_empty_jd_returns_400(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": SAMPLE_RESUME_TEXT, "job_description": ""},
        )
        assert response.status_code == 400

    def test_ats_score_missing_fields_returns_422(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": SAMPLE_RESUME_TEXT},
        )
        assert response.status_code == 422

    def test_ats_score_matched_keywords_are_list(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": SAMPLE_RESUME_TEXT, "job_description": SAMPLE_JD},
        )
        assert isinstance(response.json()["matched_keywords"], list)

    def test_ats_score_suggestions_non_empty(self):
        response = client.post(
            "/api/resume/ats-score",
            json={"resume_text": "minimal text", "job_description": SAMPLE_JD},
        )
        assert len(response.json()["suggestions"]) >= 1
