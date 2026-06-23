# AI Resume Analyzer — Flask + HTML/CSS/JS

A self-contained Flask app that compares a resume against a job description and returns:

- **ATS match score (0–100)**
- **Missing skills**
- **Strengths**
- **Improvement suggestions**

## Project structure

```
resume-analyzer/
├── app.py                  # Flask backend + SQLite storage + AI call
├── requirements.txt
├── templates/
│   └── index.html          # Home + Analyze pages (single-page swap)
└── static/
    ├── style.css           # Modern SaaS dashboard styling
    └── app.js              # Score ring animation + fetch logic
```

## Setup

```bash
cd resume-analyzer
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run with an AI provider

**Option A — OpenAI**
```bash
export OPENAI_API_KEY="sk-..."
# optional: export OPENAI_MODEL="gpt-4o-mini"
python app.py
```

**Option B — Google Gemini**
```bash
export GEMINI_API_KEY="..."
python app.py
```

**No key?** The app still runs with a demo response so you can preview the UI.

Open **http://localhost:5000**.

## API

`POST /api/analyze`
```json
{ "resume_text": "...", "job_description": "..." }
```
Response:
```json
{
  "score": 78,
  "missing_skills": ["Docker", "AWS"],
  "strengths": ["Strong Python experience"],
  "suggestions": ["Add quantified achievements"]
}
```

`GET /api/history` → last 20 analyses (SQLite, auto-created as `resume_analyzer.db`).

## Database

Three tables are created automatically on first run:

- `resumes (id, resume_text, created_at)`
- `jobs (id, job_description, created_at)`
- `analysis (id, resume_id, job_id, score, missing_skills, strengths, suggestions, created_at)`

Arrays are stored as JSON strings.
