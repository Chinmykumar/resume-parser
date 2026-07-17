# ResumeAI – Applicant Tracking System

A professional ATS (Applicant Tracking System) for recruiters. Parse resumes, rank candidates, compare profiles, generate interview questions, and analyze skill gaps — all running locally.

> **No OpenAI API, no paid services, no external AI.** Everything runs locally with Python, Flask, pdfplumber, spaCy, SQLite, HTML, CSS, and vanilla JavaScript.

## Overview

ResumeAI is built like real ATS software (Greenhouse, Lever, Ashby, Workday) — not an AI dashboard. It focuses on:

- **Usability over visual effects** – Clean Linear/Notion-inspired UI
- **Actionable information** – Lists and tables, not charts and graphs
- **Real recruiting workflows** – Upload → Parse → Review → Score → Compare → Interview

## Features

### Resume Parsing
- Drag-and-drop PDF upload with live progress log
- Extracts: name, email, phone, LinkedIn, GitHub, portfolio, summary, skills, experience, education, projects, certifications
- Parsing confidence scores per section
- Duplicate resume detection
- Version history tracking

### Candidate Profile
- Comprehensive profile page with all parsed data
- AI-generated candidate summary
- ATS compatibility score
- Strengths & weaknesses analysis
- Skill gap analysis against job descriptions
- Improvement suggestions
- Parsing confidence breakdown

### Dashboard
- Candidates table with sortable columns (name, skills, experience, ATS score, match score, rating)
- Search by name, email, or skill
- Filter by skill tags
- Star ratings based on match score

### Match Scoring & Ranking
- Score candidates against any job description
- Required vs preferred skills breakdown
- Missing skills identification
- Rank candidates by match percentage
- Batch scoring for all candidates

### Comparison
- Side-by-side candidate comparison
- Score, skills, experience at a glance
- Overall match analysis with reasoning
- Compare any number of candidates

### Interview Tools
- AI-generated interview questions based on candidate skills
- Questions categorized by topic and difficulty
- Tailored to experience level (junior/mid/senior)

### Export
- One-click CSV export of all candidates
- Full profile data included

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python, Flask |
| PDF Parsing | pdfplumber |
| NLP | spaCy en_core_web_sm |
| Database | SQLite |
| Frontend | Vanilla HTML, CSS, JavaScript |
| Design | Custom (Linear/Notion-inspired) |
| Icons | Heroicons (inline SVG) |

## Project Structure

```
resume-parser/
├── app.py                    # Flask routes & API
├── requirements.txt          # Python dependencies
├── database.db               # SQLite database (auto-created)
├── README.md
├── static/
│   ├── css/style.css         # Clean ATS design system
│   └── uploads/              # Uploaded PDFs
├── templates/
│   ├── base.html             # Layout with sidebar
│   ├── index.html            # Upload page + recent uploads
│   ├── dashboard.html        # Candidates table
│   ├── profile.html          # Full candidate profile
│   └── comparison.html       # Side-by-side compare
├── utils/
│   ├── parser.py             # PDF text extraction & entity parsing
│   ├── skill_extractor.py    # 8-category skill database
│   ├── scorer.py             # Match & ATS scoring
│   └── analysis.py           # AI analysis, strengths, questions
└── models/
    └── database.py           # SQLite schema & queries
```

## Quick Start

```bash
cd resume-parser
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python app.py
```

Open **http://127.0.0.1:5000**

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload & parse a PDF resume |
| GET | `/api/candidates` | List all candidates |
| GET | `/api/candidates/<id>` | Get candidate details |
| DELETE | `/api/candidates/<id>` | Delete candidate |
| PATCH | `/api/candidates/<id>` | Update candidate fields |
| GET | `/api/search` | Search candidates |
| POST | `/api/score` | Rank all candidates by JD |
| POST | `/api/score/<id>` | Score single candidate |
| GET | `/api/analyze/<id>` | Full AI analysis + questions |
| POST | `/api/compare` | Compare selected candidates |
| GET | `/api/export/csv` | Export candidates CSV |
| GET | `/api/skills` | List all detectable skills |

## License

MIT — Free for educational and internship use.
