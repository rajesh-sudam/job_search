"""API routes for resume parsing and ATS scoring."""
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.models.resume import ATSScoreRequest, ATSScoreResponse, ParsedResume
from app.services.ats_scorer import compute_ats_score
from app.services.resume_parser import parse_resume

router = APIRouter(prefix="/api/resume", tags=["resume"])

_ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
_MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post(
    "/parse",
    response_model=ParsedResume,
    summary="Parse a resume file",
    description=(
        "Upload a PDF or DOCX resume file. "
        "Returns structured JSON with contact info, skills, experience, and education."
    ),
)
async def parse_resume_endpoint(
    file: UploadFile = File(..., description="PDF or DOCX resume file"),
) -> ParsedResume:
    """Accept a resume file and return structured parsed data."""
    filename = file.filename or ""

    if not (filename.lower().endswith(".pdf") or filename.lower().endswith(".docx")):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and DOCX files are supported.",
        )

    content = await file.read()

    if len(content) > _MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum allowed size is {_MAX_FILE_SIZE // (1024 * 1024)} MB.",
        )

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    try:
        return parse_resume(content, filename)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to parse resume: {exc}",
        ) from exc


@router.post(
    "/ats-score",
    response_model=ATSScoreResponse,
    summary="Compute ATS compatibility score",
    description=(
        "Provide resume text and a job description. "
        "Returns an ATS match score (0–100), matched/missing keywords, "
        "red flags, and actionable suggestions."
    ),
)
async def ats_score_endpoint(request: ATSScoreRequest) -> ATSScoreResponse:
    """Compute ATS compatibility score for a resume against a job description."""
    if not request.resume_text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="resume_text must not be empty.",
        )
    if not request.job_description.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="job_description must not be empty.",
        )

    try:
        return compute_ats_score(request.resume_text, request.job_description)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compute ATS score: {exc}",
        ) from exc
