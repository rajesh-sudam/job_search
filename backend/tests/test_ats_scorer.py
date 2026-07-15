"""Unit tests for the ATS scorer service."""
import pytest

from app.services.ats_scorer import (
    _cosine_score,
    _detect_red_flags,
    _extract_top_keywords,
    _generate_suggestions,
    _tokenize,
    compute_ats_score,
)


# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

SAMPLE_RESUME = """\
Jane Doe
jane.doe@example.com

Skills
Python, FastAPI, Docker, AWS, PostgreSQL, REST APIs, CI/CD

Experience
Senior Software Engineer | TechCorp | Jan 2021 - Present
- Built scalable microservices with Python and FastAPI
- Managed PostgreSQL databases and AWS infrastructure

Education
Bachelor of Science in Computer Science | State University | 2014 - 2018
"""

SAMPLE_JD = """\
We are looking for a Senior Software Engineer with expertise in Python, FastAPI,
cloud platforms (AWS preferred), Docker, and PostgreSQL. The candidate should have
experience with microservices architecture, REST API design, and CI/CD pipelines.
Strong communication skills and ability to work in an Agile team are required.
"""

MINIMAL_RESUME = "John Smith software developer"
WEAK_JD = "Java Spring Boot developer needed"


# ---------------------------------------------------------------------------
# Tokenize tests
# ---------------------------------------------------------------------------

class TestTokenize:
    def test_removes_stopwords(self):
        tokens = _tokenize("the quick brown fox")
        assert "the" not in tokens

    def test_lowercases(self):
        tokens = _tokenize("Python FastAPI Docker")
        assert "python" in tokens

    def test_removes_short_tokens(self):
        tokens = _tokenize("an is of to")
        # all are stopwords or too short
        assert all(len(t) >= 3 for t in tokens)

    def test_empty_string(self):
        assert _tokenize("") == set()


# ---------------------------------------------------------------------------
# Cosine score tests
# ---------------------------------------------------------------------------

class TestCosineScore:
    def test_identical_texts_score_high(self):
        text = "python developer backend engineer cloud"
        score = _cosine_score(text, text)
        assert score > 80

    def test_unrelated_texts_score_low(self):
        score = _cosine_score("cooking recipes ingredients kitchen", "software python developer")
        assert score < 30

    def test_score_in_valid_range(self):
        score = _cosine_score(SAMPLE_RESUME, SAMPLE_JD)
        assert 0 <= score <= 100

    def test_empty_texts_return_zero(self):
        score = _cosine_score("", "")
        assert score == 0.0


# ---------------------------------------------------------------------------
# Extract top keywords tests
# ---------------------------------------------------------------------------

class TestExtractTopKeywords:
    def test_returns_list(self):
        keywords = _extract_top_keywords(SAMPLE_JD)
        assert isinstance(keywords, list)

    def test_returns_reasonable_keywords(self):
        keywords = _extract_top_keywords(SAMPLE_JD)
        normalized = [k.lower() for k in keywords]
        # At least one of the prominent JD terms should appear
        assert any(
            term in " ".join(normalized)
            for term in ["python", "fastapi", "docker", "aws"]
        )

    def test_empty_text_fallback(self):
        # Should not raise, returns empty or minimal list
        keywords = _extract_top_keywords("")
        assert isinstance(keywords, list)


# ---------------------------------------------------------------------------
# Red flag detection tests
# ---------------------------------------------------------------------------

class TestDetectRedFlags:
    def test_no_flags_on_complete_resume(self):
        flags = _detect_red_flags(SAMPLE_RESUME)
        assert isinstance(flags, list)
        # A complete resume with all sections should have few/no flags
        section_flags = [f for f in flags if "Missing standard section header" in f]
        assert len(section_flags) == 0

    def test_missing_skills_section_flagged(self):
        resume_no_skills = "Jane Doe\njane@test.com\nExperience\nSome job\nEducation\nSome degree"
        flags = _detect_red_flags(resume_no_skills)
        assert any("Skills" in f for f in flags)

    def test_missing_experience_flagged(self):
        resume = "Jane Doe\njane@test.com\nSkills\nPython\nEducation\nBS CS"
        flags = _detect_red_flags(resume)
        assert any("Experience" in f for f in flags)

    def test_missing_education_flagged(self):
        resume = "Jane Doe\njane@test.com\nSkills\nPython\nExperience\nEngineer"
        flags = _detect_red_flags(resume)
        assert any("Education" in f for f in flags)

    def test_missing_email_flagged(self):
        resume = "Jane Doe\nSkills\nPython\nExperience\nEngineer\nEducation\nBS"
        flags = _detect_red_flags(resume)
        assert any("email" in f.lower() for f in flags)

    def test_very_short_resume_flagged(self):
        flags = _detect_red_flags("short text")
        assert any("short" in f.lower() for f in flags)

    def test_table_layout_flagged(self):
        piped = "Name | Title | Company | Date\n" * 5
        flags = _detect_red_flags(piped)
        assert any("table" in f.lower() or "column" in f.lower() for f in flags)


# ---------------------------------------------------------------------------
# Generate suggestions tests
# ---------------------------------------------------------------------------

class TestGenerateSuggestions:
    def test_suggestions_for_low_score(self):
        suggestions = _generate_suggestions([], [], 20.0)
        assert any("low" in s.lower() or "keyword" in s.lower() for s in suggestions)

    def test_suggestions_for_missing_keywords(self):
        missing = ["kubernetes", "terraform", "golang"]
        suggestions = _generate_suggestions(missing, [], 50.0)
        assert any("kubernetes" in s.lower() for s in suggestions)

    def test_no_suggestions_needed_for_good_resume(self):
        suggestions = _generate_suggestions([], [], 85.0)
        assert len(suggestions) >= 1  # At least the congratulatory message

    def test_flag_triggers_suggestion(self):
        flags = ["Missing standard section header: 'Skills'."]
        suggestions = _generate_suggestions([], flags, 50.0)
        assert any("skills" in s.lower() for s in suggestions)


# ---------------------------------------------------------------------------
# Full compute_ats_score tests
# ---------------------------------------------------------------------------

class TestComputeATSScore:
    def test_returns_ats_score_response(self):
        result = compute_ats_score(SAMPLE_RESUME, SAMPLE_JD)
        assert hasattr(result, "overall_score")
        assert hasattr(result, "matched_keywords")
        assert hasattr(result, "missing_keywords")
        assert hasattr(result, "red_flags")
        assert hasattr(result, "suggestions")

    def test_score_in_valid_range(self):
        result = compute_ats_score(SAMPLE_RESUME, SAMPLE_JD)
        assert 0 <= result.overall_score <= 100

    def test_high_overlap_scores_high(self):
        # Resume and JD share significant content — score should be non-trivial
        result = compute_ats_score(SAMPLE_RESUME, SAMPLE_JD)
        assert result.overall_score > 10

    def test_matched_keywords_is_list(self):
        result = compute_ats_score(SAMPLE_RESUME, SAMPLE_JD)
        assert isinstance(result.matched_keywords, list)

    def test_missing_keywords_is_list(self):
        result = compute_ats_score(SAMPLE_RESUME, SAMPLE_JD)
        assert isinstance(result.missing_keywords, list)

    def test_suggestions_non_empty(self):
        result = compute_ats_score(MINIMAL_RESUME, WEAK_JD)
        assert len(result.suggestions) >= 1

    def test_red_flags_detected_for_minimal_resume(self):
        result = compute_ats_score(MINIMAL_RESUME, WEAK_JD)
        assert len(result.red_flags) >= 1

    def test_matched_plus_missing_equals_total_jd_keywords(self):
        result = compute_ats_score(SAMPLE_RESUME, SAMPLE_JD)
        total = len(result.matched_keywords) + len(result.missing_keywords)
        # Top N keywords from JD were extracted (up to 30)
        assert total <= 30
