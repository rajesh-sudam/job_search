# Frontend — Job Search Automation

> **Status**: Planned — Milestone 5

The React/Next.js frontend dashboard is planned for **Milestone 5** of the Job Search Automation application.

## Planned Features

- **Resume Upload** — drag-and-drop resume upload with live ATS score display
- **ATS Score Dashboard** — visual breakdown of keyword matches, red flags, and improvement suggestions
- **Job Board** — browse aggregated jobs from Greenhouse, Lever, RemoteOK, and Adzuna
- **Application Tracker** — track job applications with status (applied, interview, offer, rejected)
- **Resume Editor** — in-browser resume editing with instant ATS re-scoring
- **Cover Letter Generator** — LLM-powered cover letter generation per job listing

## Planned Tech Stack

- **Framework**: React 18 / Next.js 14
- **Styling**: Tailwind CSS
- **State management**: Zustand or React Query
- **HTTP client**: Axios

## Getting Started (Once Implemented)

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:3000`.

---

For now, use the FastAPI backend directly via `http://localhost:8000/docs`.
See [../backend/README.md](../backend/README.md) for setup instructions.
