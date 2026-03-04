"""
Step 2 — Semantic Requirement Extraction (The Decoder)
Uses NLP heuristics + keyword extraction to parse a JD into structured requirements.
100% local — no paid API required.
"""

import re


# ── Common tech skills dictionary for extraction ──────────────────────────────

TECH_SKILLS = [
    # Programming languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "golang",
    "rust", "ruby", "swift", "kotlin", "scala", "r", "php", "perl", "matlab",
    "julia", "dart", "lua", "haskell", "elixir", "clojure", "objective-c",
    # Web frameworks
    "react", "angular", "vue", "vue.js", "next.js", "nextjs", "nuxt", "svelte",
    "django", "flask", "fastapi", "express", "spring", "spring boot",
    "rails", "ruby on rails", "node.js", "nodejs", "deno", "nest.js",
    # Data / ML
    "machine learning", "deep learning", "nlp", "natural language processing",
    "computer vision", "pytorch", "tensorflow", "keras", "scikit-learn",
    "pandas", "numpy", "scipy", "matplotlib", "seaborn", "hugging face",
    "transformers", "bert", "gpt", "llm", "large language model",
    "rag", "retrieval augmented generation", "langchain", "llamaindex",
    "openai", "generative ai", "gen ai", "stable diffusion", "diffusion models",
    "reinforcement learning", "neural network", "cnn", "rnn", "lstm", "gan",
    "xgboost", "random forest", "gradient boosting", "feature engineering",
    # Cloud / DevOps
    "aws", "amazon web services", "gcp", "google cloud", "azure",
    "docker", "kubernetes", "k8s", "terraform", "ansible", "jenkins",
    "ci/cd", "github actions", "gitlab ci", "circleci", "argocd",
    "helm", "istio", "prometheus", "grafana", "datadog", "new relic",
    # Databases
    "sql", "nosql", "postgresql", "postgres", "mysql", "mongodb", "redis",
    "elasticsearch", "cassandra", "dynamodb", "firebase", "supabase",
    "neo4j", "graphql", "rest", "restful", "grpc", "protobuf",
    # Data Engineering
    "spark", "apache spark", "hadoop", "hive", "presto", "trino",
    "airflow", "apache airflow", "dbt", "dagster", "prefect",
    "kafka", "apache kafka", "flink", "beam", "snowflake", "databricks",
    "bigquery", "redshift", "data warehouse", "etl", "data pipeline",
    # Tools / General
    "git", "github", "gitlab", "bitbucket", "jira", "confluence",
    "linux", "unix", "bash", "shell scripting", "powershell",
    "agile", "scrum", "kanban", "devops", "sre", "microservices",
    "api", "sdk", "oauth", "jwt", "saml", "sso",
    "figma", "sketch", "adobe xd", "tableau", "power bi", "looker",
    # Security
    "cybersecurity", "penetration testing", "soc", "siem", "encryption",
    "oauth", "zero trust", "identity management", "iam",
    # Mobile
    "ios", "android", "react native", "flutter", "xamarin", "swiftui",
]

# ── Soft skills dictionary ────────────────────────────────────────────────────

SOFT_SKILLS = [
    "leadership", "communication", "teamwork", "collaboration",
    "problem solving", "problem-solving", "critical thinking",
    "time management", "adaptability", "creativity", "mentoring",
    "cross-functional", "stakeholder management", "presentation",
    "strategic thinking", "decision making", "conflict resolution",
    "project management", "self-motivated", "detail-oriented",
    "analytical", "interpersonal", "negotiation",
]

# ── Role context patterns ─────────────────────────────────────────────────────

ROLE_CONTEXTS = {
    "Forward Deployed": [
        "forward deployed", "client-facing", "on-site", "customer success",
        "solutions engineer", "field engineer", "deployment",
    ],
    "Internal Research": [
        "research", "r&d", "publications", "papers", "phd",
        "research scientist", "research engineer", "lab",
    ],
    "Product-focused": [
        "product", "product engineer", "feature", "user experience",
        "product development", "roadmap", "product-minded",
    ],
    "Platform/Infrastructure": [
        "platform", "infrastructure", "devops", "sre", "reliability",
        "backend", "systems", "distributed systems", "scale",
    ],
    "Data/ML": [
        "data scientist", "machine learning", "ml engineer", "ai engineer",
        "data engineer", "analytics", "data platform",
    ],
    "Consulting": [
        "consulting", "consultant", "advisory", "professional services",
    ],
}

# ── Seniority patterns ────────────────────────────────────────────────────────

SENIORITY_PATTERNS = {
    "Intern": [r"\bintern\b", r"\binternship\b"],
    "Entry": [r"\bentry.?level\b", r"\bjunior\b", r"\bassociate\b", r"\bnew grad\b"],
    "Mid": [r"\bmid.?level\b", r"\b(?:2|3|4)\+?\s*years?\b"],
    "Senior": [r"\bsenior\b", r"\bsr\.?\b", r"\b(?:5|6|7)\+?\s*years?\b"],
    "Staff": [r"\bstaff\b", r"\b(?:8|9|10)\+?\s*years?\b"],
    "Principal": [r"\bprincipal\b", r"\bdistinguished\b", r"\bfellow\b"],
    "Director": [r"\bdirector\b"],
    "VP": [r"\bvice president\b", r"\bvp\b"],
}


def _extract_title(text: str) -> str:
    """Try to extract the job title from the first few lines."""
    lines = [l.strip() for l in text.split("\n") if l.strip()][:10]
    # Look for common title patterns
    for line in lines:
        # Skip very short or very long lines
        if 8 < len(line) < 80:
            # Skip lines that look like navigation
            if any(skip in line.lower() for skip in [
                "home", "search", "apply", "sign in", "log in", "menu",
                "cookie", "privacy", "http", "www.", "back to",
            ]):
                continue
            return line
    return "Unknown"


def _extract_company(text: str) -> str:
    """Try to guess the company name from the text."""
    patterns = [
        r"(?:at|@|join)\s+([A-Z][A-Za-z0-9\s&.]+?)(?:\s+as|\s+is|\s*[,\n])",
        r"([A-Z][A-Za-z0-9]+(?:\s+[A-Z][A-Za-z0-9]+){0,2})\s+is\s+(?:looking|hiring|seeking)",
        r"about\s+([A-Z][A-Za-z0-9\s&.]+?)(?:\n|\.)",
    ]
    for pat in patterns:
        match = re.search(pat, text[:2000])
        if match:
            name = match.group(1).strip()
            if 2 < len(name) < 40:
                return name
    return "Unknown"


def _extract_skills(text: str, skill_list: list) -> list:
    """Find skills mentioned in the text."""
    text_lower = text.lower()
    found = []
    for skill in skill_list:
        # Use word boundary matching for short skills to avoid false positives
        if len(skill) <= 3:
            if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
                found.append(skill)
        else:
            if skill in text_lower:
                found.append(skill)
    return sorted(set(found))


def _extract_years(text: str) -> tuple:
    """Extract min and preferred years of experience."""
    text_lower = text.lower()
    min_years = None
    pref_years = None

    # "X+ years" or "X years"
    matches = re.findall(r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)?", text_lower)
    if matches:
        years = sorted(set(int(m) for m in matches))
        min_years = years[0]
        if len(years) > 1:
            pref_years = years[-1]

    return min_years, pref_years


def _extract_education(text: str) -> tuple:
    """Extract required and preferred education."""
    text_lower = text.lower()
    required = None
    preferred = None

    edu_levels = [
        ("Ph.D.", [r"ph\.?d", r"doctorate"]),
        ("Master's degree", [r"master'?s?\s*(?:degree)?", r"m\.?s\.?\s", r"mba"]),
        ("Bachelor's degree", [r"bachelor'?s?\s*(?:degree)?", r"b\.?s\.?\s", r"b\.?a\.?\s"]),
    ]

    for level, patterns in edu_levels:
        for pat in patterns:
            if re.search(pat, text_lower):
                if required is None:
                    required = level
                elif preferred is None and level != required:
                    preferred = level
                break

    return required, preferred


def _extract_seniority(text: str) -> str:
    """Determine seniority level from the text."""
    text_lower = text.lower()
    for level, patterns in SENIORITY_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, text_lower):
                return level
    return "Unknown"


def _extract_role_context(text: str) -> str:
    """Determine role context from the text."""
    text_lower = text.lower()
    scores = {}
    for context, keywords in ROLE_CONTEXTS.items():
        score = sum(1 for kw in keywords if kw in text_lower)
        if score > 0:
            scores[context] = score
    if scores:
        return max(scores, key=scores.get)
    return "General"


def _extract_requirements(text: str) -> tuple:
    """Split requirements into deal-breakers vs nice-to-have."""
    lines = text.split("\n")
    deal_breakers = []
    nice_to_have = []

    required_section = False
    preferred_section = False

    for line in lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()

        # Detect section headers
        if any(kw in line_lower for kw in [
            "required", "must have", "minimum qualif", "basic qualif",
            "what you need", "requirements:", "qualifications:",
        ]):
            required_section = True
            preferred_section = False
            continue
        if any(kw in line_lower for kw in [
            "preferred", "nice to have", "bonus", "ideal",
            "what we'd love", "additional qualif", "desired",
        ]):
            preferred_section = True
            required_section = False
            continue
        if any(kw in line_lower for kw in [
            "responsibilit", "what you'll do", "about the role",
            "about us", "benefits", "perks", "compensation",
        ]):
            required_section = False
            preferred_section = False
            continue

        # Collect bullet points
        if line_stripped.startswith(("-", "•", "·", "*", "▪")) or re.match(r"^\d+[\.\)]\s", line_stripped):
            clean = re.sub(r"^[-•·*▪\d.)\s]+", "", line_stripped).strip()
            if len(clean) > 10:
                if required_section:
                    deal_breakers.append(clean)
                elif preferred_section:
                    nice_to_have.append(clean)

    return deal_breakers[:10], nice_to_have[:8]


def _extract_responsibilities(text: str) -> list:
    """Extract key responsibilities."""
    lines = text.split("\n")
    responsibilities = []
    in_section = False

    for line in lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()

        if any(kw in line_lower for kw in [
            "responsibilit", "what you'll do", "what you will do",
            "in this role", "day to day", "key duties",
        ]):
            in_section = True
            continue
        if in_section and any(kw in line_lower for kw in [
            "qualif", "require", "about", "benefit", "who you are",
        ]):
            in_section = False
            continue

        if in_section and (
            line_stripped.startswith(("-", "•", "·", "*", "▪"))
            or re.match(r"^\d+[\.\)]\s", line_stripped)
        ):
            clean = re.sub(r"^[-•·*▪\d.)\s]+", "", line_stripped).strip()
            if len(clean) > 10:
                responsibilities.append(clean)

    return responsibilities[:8]


def parse_jd(jd_text: str) -> dict:
    """
    Parse a job description into structured requirements using NLP heuristics.
    Completely free — no API calls.
    """
    min_years, pref_years = _extract_years(jd_text)
    edu_required, edu_preferred = _extract_education(jd_text)
    deal_breakers, nice_to_have = _extract_requirements(jd_text)
    responsibilities = _extract_responsibilities(jd_text)

    return {
        "job_title": _extract_title(jd_text),
        "company": _extract_company(jd_text),
        "hard_skills": _extract_skills(jd_text, TECH_SKILLS),
        "soft_skills": _extract_skills(jd_text, SOFT_SKILLS),
        "experience_min_years": min_years,
        "experience_preferred_years": pref_years,
        "education_required": edu_required,
        "education_preferred": edu_preferred,
        "certifications": [],
        "role_context": _extract_role_context(jd_text),
        "seniority_level": _extract_seniority(jd_text),
        "key_responsibilities": responsibilities,
        "deal_breaker_requirements": deal_breakers,
        "nice_to_have": nice_to_have,
    }
