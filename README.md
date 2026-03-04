# 🛡️ Shield & Score — ATS Intelligence Agent

**Reverse-engineer any company's ATS hiring stack and score your resume against job postings.**

100% free — no paid APIs. Powered by HuggingFace `sentence-transformers`.

![Shield & Score](https://img.shields.io/badge/Cost-100%25%20Free-brightgreen) ![Python](https://img.shields.io/badge/Python-3.10+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-teal) ![HuggingFace](https://img.shields.io/badge/HuggingFace-sentence--transformers-yellow)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🏢 **ATS Fingerprinting** | Detects Workday, Greenhouse, Lever, iCIMS, Taleo, ADP, and 10+ more ATS platforms |
| 🔑 **Keyword Scoring** | Fuzzy keyword matching with stemming — catches partial matches too |
| 🧠 **Semantic Scoring** | Cosine similarity via `all-MiniLM-L6-v2` — understands meaning, not just words |
| 🚀 **Trajectory Analysis** | Career velocity scoring — detects progression, impact metrics, certifications |
| 📊 **Keyword Density** | Detects over-stuffing vs under-optimization |
| 📝 **ATS Formatting Tips** | Platform-specific do's and don'ts for resume formatting |
| ⚡ **Quick Fix Suggestions** | Prioritized, actionable fixes with copy-paste-ready snippets |
| 💾 **Export & History** | Download JSON reports, browse past analyses |

## 🚀 Quick Start

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/Counter-AI.git
cd Counter-AI

# Install dependencies
pip install -r requirements.txt

# Run the app
python -m uvicorn main:app --host 0.0.0.0 --port 8000

# Open in browser
open http://localhost:8000
```

> The first analysis will download the `all-MiniLM-L6-v2` model (~80MB, one-time only).

## 📁 Project Structure

```
Counter-AI/
├── main.py                      # FastAPI application
├── requirements.txt             # Python dependencies
├── services/
│   ├── ats_detector.py          # Step 1: ATS fingerprinting
│   ├── jd_parser.py             # Step 2: JD requirement extraction
│   ├── scoring_engine.py        # Step 3: Multi-method scoring
│   ├── ats_tips.py              # ATS-specific formatting tips
│   └── report_generator.py      # Step 4: Report assembly
├── static/
│   ├── index.html               # Frontend UI
│   ├── styles.css               # Dark glassmorphism theme
│   └── app.js                   # Frontend logic
├── .env.example                 # Environment variable template
└── .gitignore
```

## 🏗️ Architecture

```
Resume PDF + Job URL
         ↓
┌─────────────────────────┐
│  Step 1: ATS Fingerprint │  ← Detects platform (Workday, Greenhouse, etc.)
├─────────────────────────┤
│  Step 2: JD Parser       │  ← Extracts skills, requirements, seniority
├─────────────────────────┤
│  Step 3: Scoring Engine  │  ← Keyword + Semantic + Trajectory
│  • Fuzzy keyword match   │
│  • sentence-transformers │
│  • Rule-based trajectory │
├─────────────────────────┤
│  Step 4: Report          │  ← Interview probability + gap analysis
└─────────────────────────┘
```

## 🤖 How It Works

1. **Environmental Fingerprinting** — Scrapes the job URL and detects the ATS platform (Workday, Greenhouse, Lever, etc.) and AI scoring layers (Eightfold, HiredScore, etc.)

2. **Semantic Requirement Extraction** — Parses the job description using NLP heuristics to extract hard skills, soft skills, experience requirements, education requirements, and seniority level

3. **Multi-Method Scoring** — Scores your resume using three methods:
   - **Keyword Score** — Fuzzy matching with stemming against JD keywords
   - **Semantic Score** — Cosine similarity via `sentence-transformers`
   - **Trajectory Score** — Career progression pattern matching

4. **Interview Probability Report** — Weighted score based on ATS type, with gap analysis, Quick Fix suggestions, and ATS-specific formatting tips

## 📄 License

MIT

---

Built with ❤️ using FastAPI + HuggingFace sentence-transformers
