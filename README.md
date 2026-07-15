# Job Search Automation

A comprehensive, multi-milestone application designed to streamline the entire job search process — from resume parsing and ATS optimization to job aggregation, cover letter generation, and recruiter outreach.

## Vision

Finding a job is tedious. This application automates the most time-consuming parts:

- **Parse your resume** into structured data (skills, experience, education, contact info)
- **Score your resume** against any job description using ATS keyword matching
- **Tailor your resume** automatically for each role using LLM-based rewriting
- **Generate cover letters** personalized to each job and company
- **Aggregate jobs** from legit sources (Greenhouse, Lever, RemoteOK, Adzuna)
- **Find recruiters** at target companies and assist with outreach

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Frontend (React)                    │
│         Dashboard · Resume Editor · Job Board           │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTP / REST
┌───────────────────────▼─────────────────────────────────┐
│                  FastAPI Backend                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │Resume Parser│  │  ATS Scorer  │  │  Job Aggreg.  │  │
│  └─────────────┘  └──────────────┘  └───────────────┘  │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │Resume Tailor│  │Cover Letter  │  │  Recruiter    │  │
│  │   (LLM)     │  │  Gen (LLM)   │  │  Finder       │  │
│  └─────────────┘  └──────────────┘  └───────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Project Structure

```
/backend
  /app
    /api          ← FastAPI route handlers
    /core         ← Configuration and shared utilities
    /models       ← Pydantic request/response models
    /services
      resume_parser.py   ← PDF/DOCX parsing + structuring
      ats_scorer.py      ← Keyword matching + ATS red flag detection
    main.py        ← FastAPI application entry point
  /tests           ← pytest unit tests
  requirements.txt
  README.md
/frontend          ← React app (Milestone 5)
README.md          ← This file
.gitignore
```

## Milestones & Roadmap

| Milestone | Description | Status |
|-----------|-------------|--------|
| **1** | Resume parsing (PDF/DOCX) + ATS compatibility scorer | ✅ **Complete** |
| **2** | Job aggregation from Greenhouse, Lever, RemoteOK, Adzuna APIs | 🔜 Planned |
| **3** | LLM-based resume tailoring + cover letter generation | 🔜 Planned |
| **4** | Recruiter finder + outreach tracking | 🔜 Planned |
| **5** | Frontend dashboard UI (React) | 🔜 Planned |

### Milestone 2: Job Aggregation
Pull job listings from legitimate public APIs:
- [Greenhouse](https://developers.greenhouse.io/job-board.html) — many companies expose public job board APIs
- [Lever](https://hire.lever.co/developer/postings) — public postings API
- [RemoteOK](https://remoteok.com/api) — free API, no auth required
- [Adzuna](https://developer.adzuna.com/) — free tier available

### Milestone 3: LLM-Based Resume Tailoring + Cover Letters
- OpenAI / Claude API integration
- Rewrite bullet points to match job description keywords
- Generate ATS-optimized cover letters personalized per role

### Milestone 4: Recruiter Finder + Outreach
- Find recruiters at target companies (Hunter.io / Apollo.io APIs)
- Email outreach templates + tracking via SendGrid
- Rate-limited to comply with platform ToS

### Milestone 5: Frontend Dashboard
- React/Next.js UI
- Resume upload + live ATS score display
- Job board with saved/applied tracking
- Cover letter editor

## Quick Start (Milestone 1)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs available at `http://localhost:8000/docs`

See [backend/README.md](backend/README.md) for detailed setup and usage instructions.

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, Uvicorn
- **Resume Parsing**: pdfplumber (PDF), python-docx (DOCX)
- **ATS Scoring**: scikit-learn (TF-IDF + cosine similarity)
- **Testing**: pytest, httpx
- **Frontend** *(planned)*: React, Next.js
- **Database** *(planned)*: PostgreSQL
- **LLM** *(planned)*: OpenAI GPT-4 / Anthropic Claude
