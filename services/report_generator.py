"""
Step 4 — Interview Probability Report (v2)
Assembles the final analysis report with enhanced gap analysis.
"""


def _interview_probability(overall_score: int) -> str:
    """Convert score to probability tier."""
    if overall_score >= 85:
        return "Very High (85-100%)"
    elif overall_score >= 70:
        return "High (65-84%)"
    elif overall_score >= 55:
        return "Moderate (40-64%)"
    elif overall_score >= 40:
        return "Low (20-39%)"
    else:
        return "Very Low (<20%)"


def _probability_tier(overall_score: int) -> str:
    """Return a machine-readable tier for styling."""
    if overall_score >= 85:
        return "excellent"
    elif overall_score >= 70:
        return "good"
    elif overall_score >= 55:
        return "moderate"
    elif overall_score >= 40:
        return "low"
    else:
        return "critical"


def _opt_out_recommendation(scores: dict) -> dict:
    """Determine whether the user benefits from AI or keyword-only scoring."""
    kw_score = scores["keyword"]["score"]
    sem_score = scores["semantic"]["score"]

    if sem_score > kw_score + 15:
        return {
            "recommendation": "DO NOT Opt Out of AI",
            "reason": (
                "Your resume performs significantly better under semantic/AI analysis "
                f"(Semantic: {sem_score} vs Keyword: {kw_score}). "
                "AI-based scoring captures your transferable skills and project relevance "
                "that a keyword parser would miss."
            ),
        }
    elif kw_score > sem_score + 15:
        return {
            "recommendation": "Consider Opting Out of AI",
            "reason": (
                "Your resume performs better under direct keyword matching "
                f"(Keyword: {kw_score} vs Semantic: {sem_score}). "
                "If the company provides an AI opt-out option, it may improve your ranking."
            ),
        }
    else:
        return {
            "recommendation": "Neutral — No Strong Preference",
            "reason": (
                f"Your keyword score ({kw_score}) and semantic score ({sem_score}) are "
                "relatively close. Opting out of AI is unlikely to make a significant difference."
            ),
        }


def _gap_analysis(scores: dict, jd_requirements: dict) -> list[dict]:
    """Generate actionable improvement recommendations with specific fixes."""
    gaps = []

    # ── Missing keywords (exact) ──────────────────────────────────────────
    missing = scores["keyword"].get("missing", [])
    if missing:
        # Generate specific fix suggestions
        fix_examples = []
        for kw in missing[:3]:
            fix_examples.append(f'Add "{kw}" to your Skills section or a project bullet point')

        gaps.append({
            "category": "Missing Keywords",
            "severity": "High" if len(missing) > 3 else "Medium",
            "items": missing[:10],
            "action": " | ".join(fix_examples) if fix_examples else "Add these exact terms to your resume.",
            "fix_type": "keyword_add",
        })

    # ── Partial keyword matches ───────────────────────────────────────────
    partial = scores["keyword"].get("partial", [])
    if partial:
        gaps.append({
            "category": "Partial Keyword Matches",
            "severity": "Low",
            "items": partial[:8],
            "action": (
                "These keywords were detected via fuzzy matching — you have related terms "
                "but not the exact phrasing. Consider using the exact JD terminology for higher ATS scores."
            ),
            "fix_type": "keyword_refine",
        })

    # ── Experience gaps ───────────────────────────────────────────────────
    exp = scores.get("experience", {})
    if exp.get("score") is not None and exp["score"] < 60:
        gaps.append({
            "category": "Experience Gap",
            "severity": "High" if exp["score"] < 40 else "Medium",
            "items": [exp.get("detail", "Experience mismatch")],
            "action": (
                "Highlight total years at the top of your resume in a summary statement. "
                "Include freelance, academic, and open-source contributions to bolster experience."
            ),
            "fix_type": "experience",
        })

    # ── Education gaps ────────────────────────────────────────────────────
    edu = scores.get("education", {})
    if edu.get("score") is not None and edu["score"] < 80:
        gaps.append({
            "category": "Education Requirement",
            "severity": "Medium" if edu["score"] < 60 else "Info",
            "items": [edu.get("detail", "Education mismatch")],
            "action": (
                "If you have equivalent experience, mention it explicitly. "
                "Some companies accept 'equivalent experience in lieu of degree'."
            ),
            "fix_type": "education",
        })

    # ── Semantic gaps ─────────────────────────────────────────────────────
    sem_gaps = scores["semantic"].get("gaps", [])
    if sem_gaps:
        gaps.append({
            "category": "Experience Alignment Gaps",
            "severity": "Medium",
            "items": sem_gaps[:5],
            "action": (
                "These JD requirements have no strong match in your resume. "
                "Add project descriptions or bullet points that demonstrate these competencies."
            ),
            "fix_type": "semantic",
        })

    # ── Trajectory concerns ───────────────────────────────────────────────
    traj_concerns = scores["trajectory"].get("concerns", [])
    if traj_concerns:
        gaps.append({
            "category": "Career Trajectory Concerns",
            "severity": "Low",
            "items": traj_concerns[:3],
            "action": (
                "Address these in your cover letter or summary. "
                "Frame gaps or lateral moves as intentional growth decisions."
            ),
            "fix_type": "trajectory",
        })

    # ── Quantification suggestion ─────────────────────────────────────────
    traj_score = scores["trajectory"]["score"]
    if traj_score < 65:
        gaps.append({
            "category": "Add Impact Metrics",
            "severity": "Info",
            "items": [
                "Use numbers: 'Improved X by 25%'",
                "Quantify scope: 'Managed team of 8 engineers'",
                "Show scale: 'Processed 1M+ requests/day'",
            ],
            "action": "Recruiters scan for numbers. Add quantified impact to each bullet point.",
            "fix_type": "general",
        })

    return gaps


def generate_report(
    environment: dict,
    jd_requirements: dict,
    scores: dict,
    tips: dict = None,
    density: dict = None,
    skills: dict = None,
) -> dict:
    """Build the final Interview Probability Report."""
    overall = scores["overall_score"]
    tier = _probability_tier(overall)

    report = {
        "environment": {
            "ats_detected": environment["ats"],
            "ai_layer": environment["ai_layer"],
            "scoring_strategy": environment["strategy"],
        },
        "job_info": {
            "title": jd_requirements.get("job_title", "Unknown"),
            "company": jd_requirements.get("company", "Unknown"),
            "seniority": jd_requirements.get("seniority_level", "Unknown"),
            "role_context": jd_requirements.get("role_context", "General"),
            "experience_required": jd_requirements.get("experience_min_years"),
            "education_required": jd_requirements.get("education_required"),
        },
        "scores": {
            "overall": overall,
            "tier": tier,
            "keyword": {
                "score": scores["keyword"]["score"],
                "matched": scores["keyword"]["matched"],
                "partial": scores["keyword"].get("partial", []),
                "missing": scores["keyword"]["missing"],
                "weight": f"{int(scores['weights']['keyword'] * 100)}%",
            },
            "semantic": {
                "score": scores["semantic"]["score"],
                "strong_alignments": scores["semantic"].get("strong_alignments", []),
                "partial_alignments": scores["semantic"].get("partial_alignments", []),
                "gaps": scores["semantic"].get("gaps", []),
                "reasoning": scores["semantic"].get("reasoning", ""),
                "weight": f"{int(scores['weights']['semantic'] * 100)}%",
            },
            "trajectory": {
                "score": scores["trajectory"]["score"],
                "career_velocity": scores["trajectory"].get("career_velocity", "Unknown"),
                "highlights": scores["trajectory"].get("progression_highlights", []),
                "concerns": scores["trajectory"].get("concerns", []),
                "reasoning": scores["trajectory"].get("reasoning", ""),
                "weight": f"{int(scores['weights']['trajectory'] * 100)}%",
            },
            "experience": scores.get("experience", {}),
            "education": scores.get("education", {}),
        },
        "interview_probability": _interview_probability(overall),
        "gap_analysis": _gap_analysis(scores, jd_requirements),
        "opt_out": _opt_out_recommendation(scores),
    }

    # Add ATS-specific intelligence
    if tips:
        report["formatting_tips"] = tips
    if density:
        report["keyword_density"] = density
    if skills:
        report["skills_breakdown"] = skills

    return report
