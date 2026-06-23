"""
AI Resume Analyzer — Flask backend
Run:
    pip install -r requirements.txt
    export OPENAI_API_KEY="sk-..."        # or set GEMINI_API_KEY
    python app.py
Then open http://localhost:5000
"""
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request

app = Flask(__name__)
DB_PATH = Path(__file__).parent / "resume_analyzer.db"


# ---------- DB ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_text TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_description TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            missing_skills TEXT NOT NULL,
            strengths TEXT NOT NULL,
            suggestions TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (resume_id) REFERENCES resumes(id),
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        );
        """
    )
    con.commit()
    con.close()


# ---------- AI ----------
SYSTEM_PROMPT = (
    "You are an expert ATS (Applicant Tracking System) and senior technical recruiter. "
    "Compare the resume and job description. Return STRICT JSON with this exact shape:\n"
    '{ "score": <int 0-100>, "missing_skills": [..], "strengths": [..], "suggestions": [..] }\n'
    "Return 4-8 items per list. Be specific. Output ONLY the JSON object, no markdown, no commentary."
)


def call_openai(resume_text: str, job_description: str) -> dict:
    """Use OpenAI Chat Completions with JSON mode."""
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    resp = client.chat.completions.create(
        model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"JOB DESCRIPTION:\n{job_description}\n\nRESUME:\n{resume_text}",
            },
        ],
    )
    return json.loads(resp.choices[0].message.content)


def call_gemini(resume_text: str, job_description: str) -> dict:
    """Fallback: Google Gemini."""
    import google.generativeai as genai

    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    model = genai.GenerativeModel(
        os.environ.get("GEMINI_MODEL", "gemini-1.5-flash"),
        system_instruction=SYSTEM_PROMPT,
    )
    resp = model.generate_content(
        f"JOB DESCRIPTION:\n{job_description}\n\nRESUME:\n{resume_text}",
        generation_config={"response_mime_type": "application/json"},
    )
    return json.loads(resp.text)


def analyze_with_ai(resume_text: str, job_description: str) -> dict:
    if os.environ.get("OPENAI_API_KEY"):
        return call_openai(resume_text, job_description)
    if os.environ.get("GEMINI_API_KEY"):
        return call_gemini(resume_text, job_description)
    # Demo fallback so the app still runs without keys
    return {
        "score": 62,
        "missing_skills": ["Docker", "Kubernetes", "AWS", "GraphQL"],
        "strengths": [
            "Strong Python & Flask experience",
            "Proven REST API design",
            "SQL database modeling",
        ],
        "suggestions": [
            "Add quantified achievements (e.g. 'reduced latency 40%').",
            "Include cloud deployment experience.",
            "Mention CI/CD pipelines and container workflows.",
        ],
    }


# ---------- Routes ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    resume_text = (data.get("resume_text") or "").strip()
    job_description = (data.get("job_description") or "").strip()

    if not resume_text or not job_description:
        return jsonify({"error": "resume_text and job_description are required"}), 400

    try:
        result = analyze_with_ai(resume_text, job_description)
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": f"AI error: {e}"}), 500

    # Normalize
    result = {
        "score": int(result.get("score", 0)),
        "missing_skills": list(result.get("missing_skills", [])),
        "strengths": list(result.get("strengths", [])),
        "suggestions": list(result.get("suggestions", [])),
    }

    # Persist
    now = datetime.utcnow().isoformat()
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO resumes (resume_text, created_at) VALUES (?, ?)",
        (resume_text, now),
    )
    resume_id = cur.lastrowid
    cur.execute(
        "INSERT INTO jobs (job_description, created_at) VALUES (?, ?)",
        (job_description, now),
    )
    job_id = cur.lastrowid
    cur.execute(
        """INSERT INTO analysis
           (resume_id, job_id, score, missing_skills, strengths, suggestions, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            resume_id,
            job_id,
            result["score"],
            json.dumps(result["missing_skills"]),
            json.dumps(result["strengths"]),
            json.dumps(result["suggestions"]),
            now,
        ),
    )
    db.commit()
    return jsonify(result)


@app.route("/api/history")
def history():
    db = get_db()
    rows = db.execute(
        "SELECT id, score, created_at FROM analysis ORDER BY id DESC LIMIT 20"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
