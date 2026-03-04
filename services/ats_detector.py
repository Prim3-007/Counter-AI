"""
Step 1 — Environmental Fingerprinting (The Detective)
Scrapes a job URL and identifies the ATS platform and AI layer.
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re


# ── ATS platform signatures ──────────────────────────────────────────────────

ATS_SIGNATURES = {
    "Workday": {
        "url_patterns": [r"myworkdayjobs\.com", r"workday\.com", r"wd\d+\.myworkdayjobs"],
        "html_markers": ["workday", "wday", "wd-icon", "workdayCustom"],
    },
    "Greenhouse": {
        "url_patterns": [r"boards\.greenhouse\.io", r"greenhouse\.io"],
        "html_markers": ["greenhouse", "grnhse", "gh_jid"],
    },
    "Lever": {
        "url_patterns": [r"jobs\.lever\.co", r"lever\.co"],
        "html_markers": ["lever-job", "lever.co", "lever-application"],
    },
    "iCIMS": {
        "url_patterns": [r"icims\.com", r"careers-.*\.icims\.com"],
        "html_markers": ["icims", "iCIMS"],
    },
    "Taleo": {
        "url_patterns": [r"taleo\.net", r"oracle\.com/taleo"],
        "html_markers": ["taleo", "taleoportal"],
    },
    "SmartRecruiters": {
        "url_patterns": [r"smartrecruiters\.com", r"jobs\.smartrecruiters"],
        "html_markers": ["smartrecruiters", "smrtr"],
    },
    "Ashby": {
        "url_patterns": [r"jobs\.ashbyhq\.com", r"ashbyhq\.com"],
        "html_markers": ["ashby", "ashbyhq"],
    },
    # ── Small / Mid-size company ATS platforms ────────────────────────────
    "ADP": {
        "url_patterns": [r"recruiting\.adp\.com", r"adp\.com/srccar", r"workforcenow\.adp\.com"],
        "html_markers": ["adp.com", "srccar", "nghome.guid", "adp recruiting", "ADP Workforce"],
    },
    "JazzHR": {
        "url_patterns": [r"app\.jazz\.co", r"jazzhr\.com", r"\.applytojob\.com"],
        "html_markers": ["jazzhr", "jazz.co", "applytojob"],
    },
    "BambooHR": {
        "url_patterns": [r".*\.bamboohr\.com"],
        "html_markers": ["bamboohr", "bamboo-hr"],
    },
    "Paycom": {
        "url_patterns": [r"paycom\.com", r"paycomonline\.net"],
        "html_markers": ["paycom"],
    },
    "Paylocity": {
        "url_patterns": [r"paylocity\.com", r"recruiting\.paylocity"],
        "html_markers": ["paylocity"],
    },
    "UKG (Kronos)": {
        "url_patterns": [r"ukg\.com", r"kronos\.com", r"ultipro\.com"],
        "html_markers": ["ultipro", "kronos", "ukg"],
    },
    "Jobvite": {
        "url_patterns": [r"jobs\.jobvite\.com", r"jobvite\.com"],
        "html_markers": ["jobvite", "jvi-"],
    },
    "BreezyHR": {
        "url_patterns": [r".*\.breezy\.hr"],
        "html_markers": ["breezy.hr", "breezyhr"],
    },
    "Workable": {
        "url_patterns": [r"apply\.workable\.com", r"jobs\.workable\.com"],
        "html_markers": ["workable", "wkbl"],
    },
    "Rippling": {
        "url_patterns": [r"ats\.rippling\.com", r"rippling\.com/careers"],
        "html_markers": ["rippling"],
    },
    "ClearCompany": {
        "url_patterns": [r".*\.clearcompany\.com"],
        "html_markers": ["clearcompany"],
    },
    "ApplicantPro": {
        "url_patterns": [r".*\.applicantpro\.com"],
        "html_markers": ["applicantpro"],
    },
    "SAP SuccessFactors": {
        "url_patterns": [r"successfactors\.com", r"sap\.com/careers", r"jobs\.sap\.com"],
        "html_markers": ["successfactors", "sap-careers"],
    },
    "LinkedIn Jobs": {
        "url_patterns": [r"linkedin\.com/jobs"],
        "html_markers": [],
    },
}

# Proprietary systems by major tech companies
PROPRIETARY_SIGNATURES = {
    "Google (Proprietary)": [r"careers\.google\.com", r"google\.com/about/careers"],
    "Apple (Proprietary)": [r"jobs\.apple\.com"],
    "Meta (Proprietary)": [r"metacareers\.com", r"facebook\.com/careers"],
    "Amazon (Proprietary)": [r"amazon\.jobs", r"hiring\.amazon"],
    "Microsoft (Proprietary)": [r"careers\.microsoft\.com"],
}

# ── AI layer vendor signatures ────────────────────────────────────────────────

AI_VENDORS = {
    "Eightfold.ai": ["eightfold", "eightfold.ai"],
    "HiredScore": ["hiredscore", "hired score"],
    "Findem": ["findem", "findem.ai"],
    "Paradox (Olivia)": ["paradox", "paradox.ai", "olivia"],
    "Pymetrics": ["pymetrics", "harver"],
    "Textio": ["textio"],
    "HireVue": ["hirevue", "hire vue"],
    "Phenom": ["phenom", "phenom.com", "phenompeople"],
    "Beamery": ["beamery"],
    "Fetcher": ["fetcher", "fetcher.ai"],
}


# ── Scoring persona by ATS ───────────────────────────────────────────────────

SCORING_PERSONAS = {
    "Workday": "Entity extraction heavy — exact keyword match is critical. Workday's naive parser strips formatting; use simple section headers and exact JD terms.",
    "Greenhouse": "Structured + Semantic — Greenhouse often pairs with Eightfold or custom ML; balanced keyword + experience matching.",
    "Lever": "Lightweight parse — Lever's native ranking is minimal, but companies often add HiredScore/Eightfold on top.",
    "iCIMS": "Keyword-heavy — iCIMS uses basic keyword matching by default. Mirror JD language precisely.",
    "Taleo": "Legacy keyword parser — Taleo is extremely literal. Copy-paste JD phrases where possible.",
    "SmartRecruiters": "Modern hybrid — SmartRecruiters supports AI add-ons; expect a mix of keyword and semantic scoring.",
    "Ashby": "Modern lightweight — Ashby focuses on clean data; scoring depends on recruiter-configured scorecards.",
    "ADP": "Basic keyword matching — ADP's native recruiting module uses simple field-based parsing. Exact JD terms and clean formatting are essential.",
    "JazzHR": "Lightweight keyword — JazzHR uses basic search matching. Ensure exact skill names are present.",
    "BambooHR": "Minimal parsing — BambooHR is primarily an HRIS; its ATS is basic keyword-based.",
    "Paycom": "Basic HR module — Paycom uses simple text search; match JD terminology exactly.",
    "Paylocity": "Basic keyword — Paylocity's recruiting module is simple; keyword alignment matters most.",
    "UKG": "Keyword + structured fields — UKG (formerly Kronos/UltiPro) uses field-based extraction.",
    "Jobvite": "Moderate hybrid — Jobvite supports some semantic matching alongside keyword search.",
    "BreezyHR": "Lightweight modern — BreezyHR uses basic keyword matching with visual pipeline focus.",
    "Workable": "Modern hybrid — Workable has built-in AI recommendations; balanced keyword + semantic.",
    "Rippling": "Modern lightweight — Rippling's ATS is newer; keyword-focused with clean parsing.",
    "ClearCompany": "Basic keyword — ClearCompany focuses on structured goal alignment and keyword matching.",
    "ApplicantPro": "Simple keyword — ApplicantPro is a budget-friendly ATS with basic text search.",
    "SAP": "Enterprise structured — SAP SuccessFactors uses structured field extraction; mirror exact JD terms.",
    "LinkedIn": "Semantic-heavy — LinkedIn uses ML-based matching with skills graphs and profile data.",
    "default": "Unknown ATS — assume a balanced keyword + semantic approach.",
}


def _fetch_page(url: str) -> tuple[str, str]:
    """Fetch the raw HTML and final (redirected) URL for a job posting."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    }
    try:
        resp = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
        resp.raise_for_status()
        return resp.text, resp.url
    except Exception as exc:
        return "", url


def _detect_ats(html: str, final_url: str) -> str:
    """Return identified ATS name or 'Unknown'."""
    lower_html = html.lower()
    url_lower = final_url.lower()

    # Check proprietary first
    for name, patterns in PROPRIETARY_SIGNATURES.items():
        for pat in patterns:
            if re.search(pat, url_lower):
                return name

    # Check known ATS
    for name, sigs in ATS_SIGNATURES.items():
        for pat in sigs["url_patterns"]:
            if re.search(pat, url_lower):
                return name
        for marker in sigs["html_markers"]:
            if marker.lower() in lower_html:
                return name

    return "Unknown"


def _detect_ai_layer(html: str) -> list[str]:
    """Scan HTML for AI vendor mentions."""
    lower_html = html.lower()
    detected = []
    for vendor, keywords in AI_VENDORS.items():
        for kw in keywords:
            if kw in lower_html:
                detected.append(vendor)
                break
    return detected


def _extract_jd_text(html: str) -> str:
    """Pull visible text from the job description page."""
    soup = BeautifulSoup(html, "html.parser")
    # Remove scripts and styles
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)
    # Collapse whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text[:12000]  # cap to avoid token blow-up


def fingerprint(job_url: str) -> dict:
    """
    Main entry point — returns a dict with:
      ats, ai_layer, strategy, jd_text
    """
    html, final_url = _fetch_page(job_url)
    ats = _detect_ats(html, final_url)
    ai_layer = _detect_ai_layer(html)
    strategy = SCORING_PERSONAS.get(
        ats.split(" ")[0], SCORING_PERSONAS["default"]
    )

    return {
        "ats": ats,
        "ai_layer": ai_layer if ai_layer else ["None detected"],
        "strategy": strategy,
        "jd_text": _extract_jd_text(html),
        "final_url": final_url,
    }
