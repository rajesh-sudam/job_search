# Backend — Job Search Automation API

FastAPI backend for the Job Search Automation application.  
**Milestone 1**: Resume parsing (PDF/DOCX) and ATS compatibility scoring.

## Requirements

- Python 3.11+
- pip

## Installation

```bash
cd backend
pip install -r requirements.txt
```

## Running the API

```bash
uvicorn app.main:app --reload
```

The API will be available at:
- **API base**: `http://localhost:8000`
- **Interactive docs (Swagger UI)**: `http://localhost:8000/docs`
- **ReDoc docs**: `http://localhost:8000/redoc`

## Running Tests

```bash
cd backend
pytest
```

All 72 tests should pass.

---

## Endpoints

### `GET /`
Health check.

**Response:**
```json
{
  "name": "Job Search Automation API",
  "version": "0.1.0",
  "status": "ok",
  "docs": "/docs"
}
```

---

### `POST /api/resume/parse`
Upload a PDF or DOCX resume. Returns structured JSON.

**Request:** `multipart/form-data`
- `file` — the resume file (`.pdf` or `.docx`)

**Example (curl):**
```bash
curl -X POST http://localhost:8000/api/resume/parse \
  -F "file=@/path/to/your/resume.pdf"
```

**Example Response:**
```json
{
  "raw_text": "Jane Doe\njane@example.com\n...",
  "contact": {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "phone": "+1 (555) 123-4567",
    "links": ["https://linkedin.com/in/janedoe", "https://github.com/janedoe"]
  },
  "skills": ["Python", "FastAPI", "Docker", "AWS", "PostgreSQL"],
  "experience": [
    {
      "company": "TechCorp Inc",
      "title": "Senior Software Engineer",
      "dates": "Jan 2021 - Present",
      "bullets": [
        "Designed and deployed microservices architecture on AWS",
        "Led a team of 4 engineers"
      ]
    }
  ],
  "education": [
    {
      "institution": "State University",
      "degree": "Bachelor of Science in Computer Science",
      "dates": "2014 - 2018"
    }
  ]
}
```

---

### `POST /api/resume/ats-score`
Compute an ATS compatibility score for a resume against a job description.

**Request body (JSON):**
```json
{
  "resume_text": "<plain text of resume>",
  "job_description": "<plain text of job description>"
}
```

**Example (curl):**
```bash
curl -X POST http://localhost:8000/api/resume/ats-score \
  -H "Content-Type: application/json" \
  -d '{
    "resume_text": "Python developer with FastAPI and Docker experience...",
    "job_description": "We are looking for a Python developer with FastAPI, Docker, and AWS expertise..."
  }'
```

**Example Response:**
```json
{
  "overall_score": 72.5,
  "matched_keywords": ["python", "fastapi", "docker", "aws"],
  "missing_keywords": ["kubernetes", "terraform", "agile"],
  "red_flags": [],
  "suggestions": [
    "Consider adding these keywords from the job description: kubernetes, terraform, agile.",
    "Your resume looks good! Keep it updated and tailored for each application."
  ]
}
```

---

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py          ← FastAPI route definitions
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py          ← Application settings
│   ├── models/
│   │   ├── __init__.py
│   │   └── resume.py          ← Pydantic request/response models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── resume_parser.py   ← PDF/DOCX parsing logic
│   │   └── ats_scorer.py      ← TF-IDF scoring + red flag detection
│   ├── __init__.py
│   └── main.py                ← FastAPI app entry point
├── tests/
│   ├── __init__.py
│   ├── test_api.py            ← Endpoint integration tests
│   ├── test_resume_parser.py  ← Unit tests for parser
│   └── test_ats_scorer.py     ← Unit tests for ATS scorer
├── pyproject.toml             ← pytest config
├── requirements.txt
└── README.md                  ← This file
```

## Key Dependencies

| Package | Purpose |
|---------|---------|
| `fastapi` | Web framework |
| `uvicorn` | ASGI server |
| `python-multipart` | File upload support |
| `pdfplumber` | PDF text extraction |
| `python-docx` | DOCX text extraction |
| `scikit-learn` | TF-IDF + cosine similarity |
| `pytest` + `httpx` | Testing |
