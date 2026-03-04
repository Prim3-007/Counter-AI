"""
Step 3 — Multi-Method Scoring Engine (v2)
Uses sentence-transformers (HuggingFace) for semantic scoring.
Adds fuzzy keyword matching, experience scoring, education scoring.
100% free, runs locally.
"""

import re
from difflib import SequenceMatcher
from sentence_transformers import SentenceTransformer, util

# ── Load model once at import time (lazy singleton) ───────────────────────────
_model = None


def _get_model():
    global _model
    if _model is None:
        print("[scoring_engine] Loading sentence-transformers model (first run only)...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        print("[scoring_engine] Model loaded ✓")
    return _model


# ── Stemming helpers ──────────────────────────────────────────────────────────

def _simple_stem(word: str) -> str:
    """Lightweight suffix-stripping stemmer (no nltk dependency)."""
    word = word.lower().strip()
    for suffix in ["ation", "ment", "ness", "ing", "tion", "sion", "able", "ible",
                   "ous", "ive", "ful", "less", "ity", "ies", "ly", "ed", "er", "es", "s"]:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[:-len(suffix)]
    return word


def _fuzzy_match(keyword: str, text: str, threshold: float = 0.85) -> bool:
    """Check if keyword appears in text using fuzzy matching."""
    text_lower = text.lower()
    keyword_lower = keyword.lower()

    # 1. Exact match
    if keyword_lower in text_lower:
        return True

    # 2. Stemmed match — check if stemmed keyword root is in text
    kw_stem = _simple_stem(keyword_lower)
    if len(kw_stem) >= 3 and kw_stem in text_lower:
        return True

    # 3. Multi-word fuzzy: for longer keywords, check word-by-word overlap
    kw_words = keyword_lower.split()
    if len(kw_words) >= 2:
        matched_words = sum(1 for w in kw_words if w in text_lower or _simple_stem(w) in text_lower)
        if matched_words / len(kw_words) >= 0.7:
            return True

    # 4. Abbreviation check (e.g., "CI/CD" vs "ci cd" or "continuous integration")
    if "/" in keyword_lower:
        parts = keyword_lower.split("/")
        if all(p in text_lower for p in parts):
            return True

    # 5. Subsequence fuzzy for single-word technical terms
    if len(kw_words) == 1 and len(keyword_lower) >= 5:
        # Sliding window match
        words_in_text = text_lower.split()
        for word in words_in_text:
            if SequenceMatcher(None, keyword_lower, word).ratio() >= threshold:
                return True

    return False


# ── 1. Keyword Relevancy (ATS Score) — now with fuzzy matching ───────────────

def _keyword_score(resume_text: str, jd_requirements: dict) -> dict:
    """
    Count how many hard-skill keywords from the JD appear in the resume.
    Uses fuzzy matching with stemming for better recall.
    """
    hard_skills = jd_requirements.get("hard_skills", [])
    deal_breakers = jd_requirements.get("deal_breaker_requirements", [])

    all_keywords = list(set(
        [s.strip() for s in hard_skills] +
        [s.strip() for s in deal_breakers if len(s.split()) <= 4]
    ))

    if not all_keywords:
        return {"score": 50, "matched": [], "missing": [], "partial": [], "total": 0}

    matched = []
    partial = []
    missing = []

    for kw in all_keywords:
        if kw.lower() in resume_text.lower():
            matched.append(kw)
        elif _fuzzy_match(kw, resume_text):
            partial.append(kw)
        else:
            missing.append(kw)

    # Full matches count 100%, partial count 60%
    total = len(all_keywords)
    raw = (len(matched) * 1.0 + len(partial) * 0.6) / total * 100 if total else 0
    score = round(min(raw, 100))

    return {
        "score": score,
        "matched": sorted(matched),
        "partial": sorted(partial),
        "missing": sorted(missing),
        "total": total,
    }


# ── 2. Semantic Vector Score (Fit Score) ──────────────────────────────────────

def _semantic_score(resume_text: str, jd_requirements: dict) -> dict:
    """
    Use sentence-transformers to compute cosine similarity between
    resume sections and JD requirements. Completely free, runs locally.
    """
    model = _get_model()

    # Build JD summary from structured requirements
    jd_parts = []
    if jd_requirements.get("key_responsibilities"):
        jd_parts.extend(jd_requirements["key_responsibilities"])
    if jd_requirements.get("deal_breaker_requirements"):
        jd_parts.extend(jd_requirements["deal_breaker_requirements"])
    if jd_requirements.get("nice_to_have"):
        jd_parts.extend(jd_requirements["nice_to_have"])
    if jd_requirements.get("hard_skills"):
        jd_parts.append("Required skills: " + ", ".join(jd_requirements["hard_skills"]))

    if not jd_parts:
        return {
            "score": 50,
            "strong_alignments": [],
            "partial_alignments": [],
            "gaps": [],
            "reasoning": "Insufficient JD data for semantic analysis.",
        }

    # Split resume into meaningful chunks
    resume_chunks = _split_into_chunks(resume_text)
    if not resume_chunks:
        return {
            "score": 30,
            "strong_alignments": [],
            "partial_alignments": [],
            "gaps": jd_parts[:5],
            "reasoning": "Could not extract meaningful sections from resume.",
        }

    # Encode everything
    jd_embeddings = model.encode(jd_parts, convert_to_tensor=True)
    resume_embeddings = model.encode(resume_chunks, convert_to_tensor=True)

    # Compute cosine similarity matrix
    cos_scores = util.cos_sim(jd_embeddings, resume_embeddings)

    strong = []
    partial = []
    gaps = []

    for i, jd_part in enumerate(jd_parts):
        best_score = cos_scores[i].max().item()
        short_label = jd_part[:80] + ("…" if len(jd_part) > 80 else "")

        if best_score >= 0.55:
            strong.append(short_label)
        elif best_score >= 0.35:
            partial.append(short_label)
        else:
            gaps.append(short_label)

    total = len(jd_parts)
    if total == 0:
        semantic_pct = 50
    else:
        semantic_pct = round(
            (len(strong) * 1.0 + len(partial) * 0.5) / total * 100
        )
    semantic_pct = min(semantic_pct, 100)

    reasoning_parts = []
    if strong:
        reasoning_parts.append(f"{len(strong)}/{total} JD requirements have strong semantic matches.")
    if partial:
        reasoning_parts.append(f"{len(partial)} have partial alignment.")
    if gaps:
        reasoning_parts.append(f"{len(gaps)} requirements have no clear match.")

    return {
        "score": semantic_pct,
        "strong_alignments": strong[:6],
        "partial_alignments": partial[:5],
        "gaps": gaps[:5],
        "reasoning": " ".join(reasoning_parts) if reasoning_parts else "Analysis complete.",
    }


def _split_into_chunks(text: str) -> list:
    """Split resume/JD text into meaningful chunks for embedding."""
    chunks = []
    raw_chunks = re.split(r"\n{2,}", text)
    for chunk in raw_chunks:
        chunk = chunk.strip()
        if len(chunk) < 20:
            continue
        if len(chunk) > 500:
            sentences = re.split(r"[.!?]\s+", chunk)
            for sent in sentences:
                sent = sent.strip()
                if len(sent) > 20:
                    chunks.append(sent[:300])
        else:
            chunks.append(chunk[:300])
    return chunks[:50]


# ── 3. Trajectory Rank (Growth Score) ────────────────────────────────────────

def _trajectory_score(resume_text: str, jd_requirements: dict) -> dict:
    """Rule-based career trajectory analysis."""
    text_lower = resume_text.lower()
    score = 50
    highlights = []
    concerns = []

    # Progressive titles
    senior_titles = ["senior", "lead", "principal", "staff", "director", "manager", "head of", "vp"]
    title_matches = [t for t in senior_titles if t in text_lower]
    if title_matches:
        score += min(len(title_matches) * 5, 15)
        highlights.append(f"Progressive titles: {', '.join(title_matches)}")

    # Year mentions = career length
    year_matches = len(re.findall(r"\b(?:20[0-2]\d)\b", resume_text))
    if year_matches >= 4:
        score += 10
        highlights.append("Multiple roles spanning several years")
    elif year_matches >= 2:
        score += 5
        highlights.append("Steady career history")

    # Education
    if any(kw in text_lower for kw in ["master", "m.s.", "mba"]):
        score += 5
        highlights.append("Advanced degree (Master's/MBA)")
    if any(kw in text_lower for kw in ["ph.d", "phd", "doctorate"]):
        score += 8
        highlights.append("Doctoral degree")

    # Publications / patents / open source
    if any(kw in text_lower for kw in ["published", "publication", "patent", "conference"]):
        score += 5
        highlights.append("Research publications or patents")
    if any(kw in text_lower for kw in ["github", "open source", "contributor"]):
        score += 3
        highlights.append("Open source contributions")
    if any(kw in text_lower for kw in ["certified", "certification"]):
        score += 3
        highlights.append("Professional certifications")

    # Impact metrics (numbers in context)
    impact_patterns = re.findall(r"(?:increased|improved|reduced|grew|scaled|managed|led)\s+.*?\d+[%\+]", text_lower)
    if impact_patterns:
        score += min(len(impact_patterns) * 3, 10)
        highlights.append(f"Quantified impact statements ({len(impact_patterns)} found)")

    # Target seniority alignment
    target_seniority = jd_requirements.get("seniority_level", "Unknown")
    if target_seniority in ["Senior", "Staff", "Principal"]:
        if not any(t in text_lower for t in ["senior", "lead", "staff", "principal"]):
            score -= 5
            concerns.append(f"Target role is {target_seniority} but no equivalent seniority found")
    elif target_seniority in ["Entry", "Intern"]:
        if any(t in text_lower for t in ["senior", "lead", "director"]):
            score += 5
            highlights.append("Overqualified for entry-level — strong candidate")

    if len(resume_text) < 500:
        score -= 10
        concerns.append("Very brief resume — may indicate limited experience")

    # Velocity label
    if score >= 75:
        velocity = "Accelerating"
    elif score >= 60:
        velocity = "Steady"
    elif score >= 45:
        velocity = "Early Career"
    else:
        velocity = "Lateral"

    return {
        "score": max(min(score, 100), 0),
        "career_velocity": velocity,
        "progression_highlights": highlights[:6],
        "concerns": concerns[:3],
        "reasoning": f"Career velocity: {velocity}. "
                     f"{len(highlights)} positive and {len(concerns)} concerning signals.",
    }


# ── 4. Experience Years Score (NEW) ──────────────────────────────────────────

def _experience_score(resume_text: str, jd_requirements: dict) -> dict:
    """Compare resume years of experience against JD requirements."""
    min_years = jd_requirements.get("experience_min_years")
    pref_years = jd_requirements.get("experience_preferred_years")

    if not min_years:
        return {"score": None, "detail": "No experience requirement specified in JD."}

    # Estimate years from resume
    years_found = re.findall(r"\b(20[0-2]\d)\b", resume_text)
    if years_found:
        years_sorted = sorted(set(int(y) for y in years_found))
        estimated_years = 2026 - years_sorted[0]  # rough estimate
    else:
        # Look for "X years of experience" in resume
        exp_matches = re.findall(r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience)?", resume_text.lower())
        if exp_matches:
            estimated_years = max(int(m) for m in exp_matches)
        else:
            estimated_years = None

    if estimated_years is None:
        return {
            "score": 50,
            "detail": f"JD requires {min_years}+ years. Could not estimate experience from resume.",
            "estimated_years": None,
            "required_years": min_years,
        }

    # Score calculation
    if estimated_years >= (pref_years or min_years):
        score = 100
        detail = f"Exceeds requirement: ~{estimated_years} years (JD: {min_years}+ required)"
    elif estimated_years >= min_years:
        score = 80
        detail = f"Meets minimum: ~{estimated_years} years (JD: {min_years}+ required)"
    elif estimated_years >= min_years - 1:
        score = 60
        detail = f"Slightly under: ~{estimated_years} years (JD: {min_years}+ required)"
    else:
        gap = min_years - estimated_years
        score = max(20, 60 - gap * 10)
        detail = f"Under-experienced: ~{estimated_years} years (JD: {min_years}+ required, gap: {gap} years)"

    return {
        "score": score,
        "detail": detail,
        "estimated_years": estimated_years,
        "required_years": min_years,
    }


# ── 5. Education Score (NEW) ─────────────────────────────────────────────────

EDU_HIERARCHY = {
    "Ph.D.": 4,
    "Master's degree": 3,
    "Bachelor's degree": 2,
    "Associate's degree": 1,
}


def _education_score(resume_text: str, jd_requirements: dict) -> dict:
    """Check if resume education meets JD requirement."""
    edu_required = jd_requirements.get("education_required")

    if not edu_required:
        return {"score": None, "detail": "No specific education requirement in JD."}

    text_lower = resume_text.lower()

    # Detect resume education level
    resume_edu = None
    if any(kw in text_lower for kw in ["ph.d", "phd", "doctorate", "doctor of"]):
        resume_edu = "Ph.D."
    elif any(kw in text_lower for kw in ["master", "m.s.", "m.s ", "mba", "m.a."]):
        resume_edu = "Master's degree"
    elif any(kw in text_lower for kw in ["bachelor", "b.s.", "b.s ", "b.a.", "b.tech", "b.e."]):
        resume_edu = "Bachelor's degree"
    elif any(kw in text_lower for kw in ["associate"]):
        resume_edu = "Associate's degree"

    if not resume_edu:
        return {
            "score": 40,
            "detail": f"JD requires {edu_required}. Could not detect education level in resume.",
            "resume_education": None,
            "required_education": edu_required,
        }

    req_rank = EDU_HIERARCHY.get(edu_required, 2)
    res_rank = EDU_HIERARCHY.get(resume_edu, 2)

    if res_rank >= req_rank:
        score = 100
        detail = f"✅ {resume_edu} meets/exceeds {edu_required} requirement"
    elif res_rank == req_rank - 1:
        score = 60
        detail = f"⚠️ {resume_edu} is one level below {edu_required} requirement"
    else:
        score = 30
        detail = f"❌ {resume_edu} does not meet {edu_required} requirement"

    return {
        "score": score,
        "detail": detail,
        "resume_education": resume_edu,
        "required_education": edu_required,
    }


# ── Public API ────────────────────────────────────────────────────────────────

def compute_scores(resume_text: str, jd_requirements: dict, ats_name: str) -> dict:
    """Run all scoring methods and return combined results."""
    kw = _keyword_score(resume_text, jd_requirements)
    sem = _semantic_score(resume_text, jd_requirements)
    traj = _trajectory_score(resume_text, jd_requirements)
    exp = _experience_score(resume_text, jd_requirements)
    edu = _education_score(resume_text, jd_requirements)

    # Weight by ATS type
    ats_lower = ats_name.lower()
    keyword_heavy = ["workday", "taleo", "icims", "adp", "bamboohr", "jazzhr",
                     "paycom", "paylocity", "applicantpro", "clearcompany"]
    semantic_heavy = ["eightfold", "greenhouse", "linkedin", "workable"]

    if any(k in ats_lower for k in keyword_heavy):
        weights = {"keyword": 0.50, "semantic": 0.30, "trajectory": 0.20}
    elif any(k in ats_lower for k in semantic_heavy):
        weights = {"keyword": 0.25, "semantic": 0.50, "trajectory": 0.25}
    else:
        weights = {"keyword": 0.35, "semantic": 0.40, "trajectory": 0.25}

    weighted_score = round(
        kw["score"] * weights["keyword"]
        + sem["score"] * weights["semantic"]
        + traj["score"] * weights["trajectory"]
    )

    # Apply experience & education modifiers (bonus/penalty of up to ±10)
    modifiers = 0
    if exp["score"] is not None:
        if exp["score"] >= 80:
            modifiers += 5
        elif exp["score"] < 50:
            modifiers -= 5
    if edu["score"] is not None:
        if edu["score"] >= 80:
            modifiers += 5
        elif edu["score"] < 50:
            modifiers -= 5

    final_score = max(0, min(100, weighted_score + modifiers))

    return {
        "keyword": kw,
        "semantic": sem,
        "trajectory": traj,
        "experience": exp,
        "education": edu,
        "weights": weights,
        "overall_score": final_score,
    }
