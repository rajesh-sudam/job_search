"""Pydantic models for resume parsing and ATS scoring."""
from typing import Optional
from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Resume Parser models
# ---------------------------------------------------------------------------

class ContactInfo(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    links: list[str] = []


class WorkExperience(BaseModel):
    company: Optional[str] = None
    title: Optional[str] = None
    dates: Optional[str] = None
    bullets: list[str] = []


class Education(BaseModel):
    institution: Optional[str] = None
    degree: Optional[str] = None
    dates: Optional[str] = None


class ParsedResume(BaseModel):
    raw_text: str
    contact: ContactInfo
    skills: list[str]
    experience: list[WorkExperience]
    education: list[Education]


# ---------------------------------------------------------------------------
# ATS Scorer models
# ---------------------------------------------------------------------------

class ATSScoreRequest(BaseModel):
    resume_text: str
    job_description: str


class ATSScoreResponse(BaseModel):
    overall_score: float
    matched_keywords: list[str]
    missing_keywords: list[str]
    red_flags: list[str]
    suggestions: list[str]
