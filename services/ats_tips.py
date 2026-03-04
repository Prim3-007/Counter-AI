"""
ATS-Specific Resume Formatting Tips
Provides tailored advice based on the detected ATS platform.
"""

# ── ATS-specific formatting tips ──────────────────────────────────────────────

ATS_TIPS = {
    "Workday": {
        "format_do": [
            "Use simple section headers: EXPERIENCE, EDUCATION, SKILLS",
            "Stick to reverse-chronological format",
            "Use standard fonts (Arial, Calibri, Times New Roman)",
            "Include exact job title and company name on separate lines",
        ],
        "format_dont": [
            "Avoid tables, columns, or text boxes — Workday's parser strips them",
            "Don't use headers/footers for contact info — they're ignored",
            "Avoid special characters in section headers (★, ●, ■)",
            "Skip infographics and skill bar charts",
        ],
        "keyword_strategy": "Workday uses entity extraction — exact keyword matching is critical. Mirror JD phrases verbatim.",
        "file_format": "PDF or DOCX (both parse well in Workday)",
    },
    "Greenhouse": {
        "format_do": [
            "Include a clear skills section with comma-separated keywords",
            "Use standard section headers",
            "Quantify achievements with numbers and percentages",
            "Keep resume to 1-2 pages",
        ],
        "format_dont": [
            "Avoid non-standard file formats",
            "Don't rely solely on keywords — Greenhouse often uses AI scoring",
            "Avoid excessive formatting or decorative elements",
        ],
        "keyword_strategy": "Greenhouse pairs well with AI add-ons. Balance keyword optimization with demonstrating conceptual depth.",
        "file_format": "PDF recommended",
    },
    "Lever": {
        "format_do": [
            "Write concise bullet points (1-2 lines each)",
            "Lead with action verbs and quantified results",
            "Use a clean, simple format",
            "Include a brief professional summary",
        ],
        "format_dont": [
            "Avoid overly long resumes (1 page preferred for < 10 years exp)",
            "Don't use multi-column layouts",
            "Skip decorative borders or backgrounds",
        ],
        "keyword_strategy": "Lever's native ranking is minimal. Focus on readability for human reviewers + include JD keywords naturally.",
        "file_format": "PDF recommended",
    },
    "iCIMS": {
        "format_do": [
            "Use a straightforward chronological layout",
            "Include clear section headers in ALL CAPS or bold",
            "List technical skills explicitly",
            "Include full company names (not just abbreviations)",
        ],
        "format_dont": [
            "Avoid two-column formats — iCIMS may not parse them correctly",
            "Don't embed contact info in headers",
            "Avoid skill rating systems (e.g., ★★★★☆)",
        ],
        "keyword_strategy": "iCIMS uses basic keyword matching. Include exact JD phrases — the more matches, the higher the rank.",
        "file_format": "DOCX preferred (better parsing than PDF in iCIMS)",
    },
    "Taleo": {
        "format_do": [
            "Use ultra-simple formatting — plain text works best",
            "Write dates in MM/YYYY format consistently",
            "Spell out acronyms at least once: 'Amazon Web Services (AWS)'",
            "Place key skills near the top of the resume",
        ],
        "format_dont": [
            "Absolutely no tables, columns, or graphics — Taleo will scramble them",
            "Don't use indentation with tabs (use spaces)",
            "Avoid using logo images or photo",
            "Skip creative/non-traditional formats entirely",
        ],
        "keyword_strategy": "Taleo is extremely literal. Copy-paste exact JD phrases. Spell out every acronym alongside the abbreviation.",
        "file_format": "Plain text (.txt) or simple DOCX",
    },
    "ADP": {
        "format_do": [
            "Use standard chronological format",
            "Include clear skills and qualifications sections",
            "Use simple bulleted lists for experience",
            "Spell out degree names fully",
        ],
        "format_dont": [
            "Avoid complex formatting or graphics",
            "Don't use headers/footers",
            "Skip multi-column layouts",
        ],
        "keyword_strategy": "ADP uses basic field-based parsing. Match exact skill names and job titles from the posting.",
        "file_format": "PDF or DOCX",
    },
    "SmartRecruiters": {
        "format_do": [
            "Include a skills section with specific technologies",
            "Use standard formatting with clear headers",
            "Quantify your impact in each role",
        ],
        "format_dont": [
            "Don't rely on creative layouts",
            "Avoid excessive length (2 pages max)",
        ],
        "keyword_strategy": "SmartRecruiters supports AI add-ons. Use a mix of keyword optimization and conceptual depth.",
        "file_format": "PDF recommended",
    },
    "default": {
        "format_do": [
            "Use clean, simple formatting — no tables or multi-column layouts",
            "Include clear section headers: EXPERIENCE, SKILLS, EDUCATION",
            "Use standard fonts and consistent formatting",
            "Quantify achievements with specific numbers",
        ],
        "format_dont": [
            "Avoid images, graphics, or embedded charts",
            "Don't use headers/footers for important information",
            "Skip creative or non-standard resume formats",
            "Don't use text boxes or floating elements",
        ],
        "keyword_strategy": "Mirror the job description's exact language. Include both spelled-out terms and abbreviations.",
        "file_format": "PDF is generally safest",
    },
}


def get_ats_tips(ats_name: str) -> dict:
    """Return formatting tips for the detected ATS."""
    # Try exact match first, then first-word match
    tips = ATS_TIPS.get(ats_name)
    if not tips:
        first_word = ats_name.split(" ")[0].split("(")[0].strip()
        tips = ATS_TIPS.get(first_word, ATS_TIPS["default"])
    return tips


def analyze_keyword_density(resume_text: str, matched_keywords: list) -> dict:
    """
    Check for keyword stuffing or under-optimization.
    Returns density analysis and recommendations.
    """
    word_count = len(resume_text.split())
    if word_count == 0:
        return {"status": "unknown", "message": "Empty resume text."}

    total_keyword_mentions = 0
    keyword_counts = {}
    text_lower = resume_text.lower()

    for kw in matched_keywords:
        count = text_lower.count(kw.lower())
        total_keyword_mentions += count
        if count > 0:
            keyword_counts[kw] = count

    density = (total_keyword_mentions / word_count) * 100

    # Find over-repeated keywords
    over_stuffed = [f"{kw} (×{count})" for kw, count in keyword_counts.items() if count > 5]

    if density > 8:
        return {
            "status": "over-optimized",
            "density_percent": round(density, 1),
            "message": "⚠️ Keyword density is high — your resume may trigger spam filters.",
            "over_stuffed": over_stuffed,
            "suggestion": "Reduce repetition. Use each keyword 2-3 times max across your resume.",
        }
    elif density > 4:
        return {
            "status": "well-optimized",
            "density_percent": round(density, 1),
            "message": "✅ Keyword density is in the optimal range.",
            "over_stuffed": over_stuffed,
            "suggestion": "Good balance of keywords throughout the resume.",
        }
    elif density > 1:
        return {
            "status": "under-optimized",
            "density_percent": round(density, 1),
            "message": "💡 Keyword density is on the low side.",
            "over_stuffed": [],
            "suggestion": "Add more instances of matched keywords in project descriptions and bullet points.",
        }
    else:
        return {
            "status": "minimal",
            "density_percent": round(density, 1),
            "message": "⚠️ Very few keyword matches found.",
            "over_stuffed": [],
            "suggestion": "Significantly increase keyword usage. Mirror the exact language from the job description.",
        }


def categorize_skills(hard_skills: list, soft_skills: list) -> dict:
    """Categorize skills into Technical, Soft, and Domain-specific."""
    domain_keywords = {
        "finance": ["trading", "risk", "portfolio", "securities", "compliance", "audit"],
        "healthcare": ["hipaa", "clinical", "patient", "ehr", "fhir", "medical"],
        "e-commerce": ["shopify", "stripe", "payment", "cart", "marketplace"],
        "gaming": ["unity", "unreal", "game design", "3d", "opengl"],
        "security": ["soc", "siem", "penetration", "encryption", "vulnerability"],
    }

    domain_skills = []
    tech_skills = []

    for skill in hard_skills:
        is_domain = False
        for domain, keywords in domain_keywords.items():
            if skill.lower() in keywords:
                domain_skills.append({"skill": skill, "domain": domain})
                is_domain = True
                break
        if not is_domain:
            tech_skills.append(skill)

    return {
        "technical": tech_skills,
        "soft": soft_skills,
        "domain_specific": domain_skills,
        "total": len(hard_skills) + len(soft_skills),
    }
