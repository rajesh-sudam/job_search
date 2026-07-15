"""ATS Compatibility Scorer service.

Computes a keyword-overlap score between a resume and a job description using
TF-IDF cosine similarity, identifies matched/missing keywords, and flags common
ATS red flags in the resume itself.
"""
import re
import string

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models.resume import ATSScoreResponse

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_STANDARD_SECTIONS = ["experience", "education", "skills"]

# Threshold constants for red flag detection
_NON_ASCII_RATIO_THRESHOLD = 0.05  # Flag if >5% of characters are non-ASCII
_TABLE_LAYOUT_PIPE_THRESHOLD = 10   # Flag if more than 10 pipe characters detected
_VERY_SHORT_RESUME_WORD_COUNT = 50  # Flag if resume has fewer than 50 words

_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "not", "no", "nor",
    "so", "yet", "both", "either", "neither", "each", "few", "more", "most",
    "other", "some", "such", "than", "too", "very", "just", "as", "if",
    "this", "that", "these", "those", "i", "you", "he", "she", "we", "they",
    "it", "its", "our", "your", "their", "my", "his", "her", "who", "which",
    "what", "when", "where", "how", "all", "any", "both", "each", "every",
    "also", "into", "through", "during", "before", "after", "above", "below",
    "between", "out", "off", "over", "under", "again", "then", "once",
    "here", "there", "while", "although", "because", "since", "until",
    "about", "against", "up", "down",
}

# Minimum word length to consider as a keyword
_MIN_KEYWORD_LEN = 3

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _normalize(text: str) -> str:
    """Lowercase and remove punctuation."""
    text = text.lower()
    text = text.translate(str.maketrans("", "", string.punctuation))
    return text


def _tokenize(text: str) -> set[str]:
    """Return meaningful tokens from text (no stopwords, min length)."""
    normalized = _normalize(text)
    tokens = normalized.split()
    return {
        t for t in tokens
        if t not in _STOPWORDS and len(t) >= _MIN_KEYWORD_LEN
    }


def _extract_top_keywords(text: str, top_n: int = 30) -> list[str]:
    """Extract the top N keywords from text by TF-IDF weight."""
    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=top_n,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#\.]{2,}\b",
        )
        vectorizer.fit([text])
        return list(vectorizer.get_feature_names_out())
    except ValueError:
        # Fallback if text is too short for TF-IDF
        return list(_tokenize(text))[:top_n]


def _cosine_score(resume_text: str, jd_text: str) -> float:
    """Compute cosine similarity between resume and job description."""
    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#\.]{2,}\b",
        )
        tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
        score = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(round(score * 100, 2))
    except ValueError:
        return 0.0


# ---------------------------------------------------------------------------
# Red flag detection
# ---------------------------------------------------------------------------


def _detect_red_flags(resume_text: str) -> list[str]:
    """Detect common ATS red flags in a resume's text content."""
    flags: list[str] = []
    lower = resume_text.lower()

    # 1. Missing standard section headers
    for section in _STANDARD_SECTIONS:
        if section not in lower:
            flags.append(
                f"Missing standard section header: '{section.capitalize()}'. "
                "ATS systems expect standard headings."
            )

    # 2. Overly short resume (likely parsing failure or very thin content)
    word_count = len(resume_text.split())
    if word_count < 50:
        flags.append(
            "Resume appears very short (fewer than 50 words). "
            "Content may not have been extracted properly, or the resume lacks detail."
        )

    # 3. Special / non-ASCII characters that could confuse parsers
    non_ascii_count = sum(1 for c in resume_text if ord(c) > 127)
    if non_ascii_count > len(resume_text) * 0.05:
        flags.append(
            "High proportion of non-ASCII characters detected. "
            "Fancy formatting, symbols, or special fonts may not parse correctly in ATS."
        )

    # 4. No email address found
    if not re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", resume_text):
        flags.append(
            "No email address detected. "
            "Contact information is critical for ATS and recruiter visibility."
        )

    # 5. Tables / columns heuristic: many pipe characters suggest a table layout
    pipe_count = resume_text.count("|")
    if pipe_count > 10:
        flags.append(
            "Detected possible table or column layout (many '|' characters). "
            "ATS systems often misread resumes with tables or multi-column layouts."
        )

    return flags


# ---------------------------------------------------------------------------
# Suggestions generator
# ---------------------------------------------------------------------------


def _generate_suggestions(
    missing_keywords: list[str],
    red_flags: list[str],
    score: float,
) -> list[str]:
    """Generate actionable suggestions based on score, missing keywords, and red flags."""
    suggestions: list[str] = []

    if score < 40:
        suggestions.append(
            "Your resume has a low keyword match score. "
            "Carefully read the job description and incorporate relevant terms naturally."
        )
    elif score < 60:
        suggestions.append(
            "Your keyword match is moderate. "
            "Adding a few more role-specific terms could meaningfully improve your ATS ranking."
        )

    if missing_keywords:
        top_missing = missing_keywords[:5]
        suggestions.append(
            f"Consider adding these keywords from the job description: "
            f"{', '.join(top_missing)}."
        )

    if any("experience" in f.lower() for f in red_flags):
        suggestions.append(
            "Add an 'Experience' section with clear job titles, companies, and dates."
        )
    if any("education" in f.lower() for f in red_flags):
        suggestions.append(
            "Add an 'Education' section listing your degrees and institutions."
        )
    if any("skills" in f.lower() for f in red_flags):
        suggestions.append(
            "Add a 'Skills' section listing your technical and soft skills."
        )
    if any("email" in f.lower() for f in red_flags):
        suggestions.append(
            "Include your email address prominently at the top of the resume."
        )
    if any("table" in f.lower() or "column" in f.lower() for f in red_flags):
        suggestions.append(
            "Use a single-column, plain layout. Avoid tables, text boxes, and columns."
        )
    if any("non-ascii" in f.lower() for f in red_flags):
        suggestions.append(
            "Use standard fonts and avoid special symbols, icons, or non-standard bullets."
        )

    if not suggestions:
        suggestions.append(
            "Your resume looks good! Keep it updated and tailored for each application."
        )

    return suggestions


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def compute_ats_score(resume_text: str, job_description: str) -> ATSScoreResponse:
    """Compute an ATS compatibility score for a resume against a job description.

    Args:
        resume_text: Plain text of the resume.
        job_description: Plain text of the job description.

    Returns:
        ATSScoreResponse with score, matched/missing keywords, red flags,
        and actionable suggestions.
    """
    # 1. Compute keyword overlap score
    overall_score = _cosine_score(resume_text, job_description)

    # 2. Extract keywords from both documents
    resume_tokens = _tokenize(resume_text)
    jd_keywords = _extract_top_keywords(job_description)

    matched = [kw for kw in jd_keywords if kw in _normalize(resume_text)]
    missing = [kw for kw in jd_keywords if kw not in _normalize(resume_text)]

    # 3. Detect ATS red flags
    red_flags = _detect_red_flags(resume_text)

    # 4. Generate suggestions
    suggestions = _generate_suggestions(missing, red_flags, overall_score)

    return ATSScoreResponse(
        overall_score=overall_score,
        matched_keywords=matched,
        missing_keywords=missing,
        red_flags=red_flags,
        suggestions=suggestions,
    )
