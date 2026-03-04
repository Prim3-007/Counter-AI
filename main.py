"""
ATS Intelligence & Scoring Agent — FastAPI Application
100% free — no paid APIs. Uses HuggingFace sentence-transformers locally.
"""

import os
from dotenv import load_dotenv

# Load .env before anything else reads env vars
load_dotenv()

import tempfile
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import fitz  # PyMuPDF

from services.ats_detector import fingerprint
from services.jd_parser import parse_jd
from services.scoring_engine import compute_scores
from services.report_generator import generate_report
from services.ats_tips import get_ats_tips, analyze_keyword_density, categorize_skills

app = FastAPI(
    title="ATS Intelligence & Scoring Agent",
    description="Reverse-engineer ATS hiring stacks and score resumes against job postings. 100% free, powered by HuggingFace.",
    version="2.0.0",
)

# ── Serve static frontend ────────────────────────────────────────────────────

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    return FileResponse("static/index.html")


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "engine": "HuggingFace sentence-transformers (free)"}


# ── Core analysis endpoint ───────────────────────────────────────────────────

@app.post("/api/analyze")
async def analyze(
    resume: UploadFile = File(...),
    job_url: str = Form(...),
    jd_text: str = Form(""),
):
    # Validate inputs
    if not job_url.strip():
        raise HTTPException(status_code=400, detail="Job URL is required.")

    if not resume.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Resume must be a PDF file.")

    # ── Extract text from resume PDF ──────────────────────────────────────
    try:
        pdf_bytes = await resume.read()
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name

        doc = fitz.open(tmp_path)
        resume_text = ""
        for page in doc:
            resume_text += page.get_text()
        doc.close()
        os.unlink(tmp_path)

        if not resume_text.strip():
            raise HTTPException(
                status_code=422,
                detail="Could not extract text from the PDF. It may be a scanned image.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read PDF: {exc}")

    # ── Step 1: Environmental Fingerprinting ──────────────────────────────
    environment = fingerprint(job_url.strip())

    # Use scraped JD text, or fall back to user-pasted text
    effective_jd = environment["jd_text"].strip()
    if not effective_jd and jd_text.strip():
        effective_jd = jd_text.strip()
        environment["jd_text"] = effective_jd

    if not effective_jd:
        raise HTTPException(
            status_code=422,
            detail="Could not extract job description text from the URL. Please paste the job description manually.",
        )

    # ── Step 2: Semantic Requirement Extraction ───────────────────────────
    jd_requirements = parse_jd(effective_jd)

    # ── Step 3: Multi-Method Scoring ──────────────────────────────────
    scores = compute_scores(resume_text, jd_requirements, environment["ats"])

    # ── Step 3.5: ATS-Specific Intelligence ─────────────────────────────
    ats_formatting_tips = get_ats_tips(environment["ats"])
    keyword_density = analyze_keyword_density(
        resume_text, scores["keyword"].get("matched", [])
    )
    skills_breakdown = categorize_skills(
        jd_requirements.get("hard_skills", []),
        jd_requirements.get("soft_skills", []),
    )

    # ── Step 4: Generate Report ───────────────────────────────────────
    report = generate_report(
        environment, jd_requirements, scores,
        tips=ats_formatting_tips,
        density=keyword_density,
        skills=skills_breakdown,
    )

    return JSONResponse(content=report)
