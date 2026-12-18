import re
from collections import Counter


SKILLS = [
    "python", "sql", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "fastapi", "django", "flask", "spring", "react", "angular", "vue", "node.js",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "nlp",
    "machine learning", "deep learning", "data analysis", "data science",
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "dynamodb",
    "docker", "kubernetes", "aws", "azure", "gcp", "git", "github", "linux",
    "tableau", "power bi", "spark", "hadoop", "airflow",
]


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower())


def extract_skills(text: str) -> list[str]:
    haystack = f" {normalize(text)} "
    found = []
    for skill in SKILLS:
        if f" {skill} " in haystack or f" {skill}," in haystack or f"{skill}." in haystack:
            found.append(skill)
    return found


def analyze_resume(text: str) -> dict:
    normalized = normalize(text)
    skills = extract_skills(text)
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(?:\+?\d[\d\s().-]{7,}\d)", text)

    experience_markers = sum(
        marker in normalized
        for marker in ("experience", "intern", "worked", "developed", "responsible")
    )
    return {
        "name": None,
        "contact": {
            "email": email_match.group(0) if email_match else None,
            "phone": phone_match.group(0).strip() if phone_match else None,
        },
        "skills": skills,
        "programming_languages": [s for s in skills if s in {"python", "java", "javascript", "typescript", "c++", "c#", "go", "rust"}],
        "frameworks": [s for s in skills if s in {"fastapi", "django", "flask", "spring", "react", "angular", "vue", "node.js"}],
        "databases": [s for s in skills if s in {"postgresql", "mysql", "mongodb", "redis", "sqlite", "dynamodb"}],
        "tools": [s for s in skills if s in {"docker", "kubernetes", "aws", "azure", "gcp", "git", "github", "linux"}],
        "projects": [],
        "experience": [],
        "education": [],
        "certifications": [],
        "achievements": [],
        "soft_skills": [s for s in ("communication", "leadership", "teamwork", "problem solving") if s in normalized],
        "has_experience_section": experience_markers > 0,
    }


def analyze_job(text: str) -> dict:
    skills = extract_skills(text)
    normalized = normalize(text)
    return {
        "required_skills": skills,
        "preferred_skills": [],
        "tools": [s for s in skills if s in {"docker", "kubernetes", "aws", "azure", "gcp", "git", "github", "linux"}],
        "frameworks": [s for s in skills if s in {"fastapi", "django", "flask", "spring", "react", "angular", "vue", "node.js"}],
        "programming_languages": [s for s in skills if s in {"python", "java", "javascript", "typescript", "c++", "c#", "go", "rust"}],
        "experience_requirements": re.findall(r"\b\d+\+?\s*(?:years?|yrs?)\b[^.\n]*", normalized),
        "education_requirements": [],
        "soft_skills": [s for s in ("communication", "leadership", "teamwork", "problem solving") if s in normalized],
        "responsibilities": [],
        "keywords": skills,
    }


def match_resume_job(resume_text: str, job_text: str) -> dict:
    resume_skills = set(extract_skills(resume_text))
    job_skills = set(extract_skills(job_text))
    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    partial = []

    match_count = len(matched)
    job_count = len(job_skills)
    match_percentage = round((match_count / job_count) * 100) if job_count else 0
    return {
        "matched": matched,
        "partial": partial,
        "missing": missing,
        "match_percentage": match_percentage,
        "resume_skill_count": len(resume_skills),
        "job_skill_count": job_count,
    }


def calculate_ats(resume_text: str, job_text: str) -> dict:
    resume = analyze_resume(resume_text)
    match = match_resume_job(resume_text, job_text)
    keyword_score = match["match_percentage"]
    technical_score = round((len(resume["skills"]) / max(len(match["matched"]) + len(match["missing"]), 1)) * 100)
    technical_score = min(technical_score, 100)
    experience_score = 100 if resume["has_experience_section"] else 35
    structure_score = 85 if "education" in normalize(resume_text) or "project" in normalize(resume_text) else 55
    education_score = 80 if "education" in normalize(resume_text) or "university" in normalize(resume_text) else 50
    projects_score = 85 if "project" in normalize(resume_text) else 45

    score = round(
        keyword_score * 0.35
        + technical_score * 0.25
        + experience_score * 0.15
        + education_score * 0.10
        + projects_score * 0.10
        + structure_score * 0.05
    )
    recommendations = []
    if match["missing"]:
        recommendations.append(f"Add relevant keywords such as {', '.join(match['missing'][:5])} when they are truthful.")
    if not resume["has_experience_section"]:
        recommendations.append("Create a clear experience or internship section.")
    if "project" not in normalize(resume_text):
        recommendations.append("Add a projects section with measurable outcomes.")
    if not recommendations:
        recommendations.append("Quantify achievements and tailor the summary to the target role.")

    return {
        "score": min(score, 100),
        "label": "AI-estimated ATS compatibility score",
        "breakdown": {
            "keyword_match": keyword_score,
            "technical_skills": technical_score,
            "experience_relevance": experience_score,
            "education": education_score,
            "projects": projects_score,
            "resume_structure": structure_score,
        },
        "recommendations": recommendations,
    }


def build_skill_gap(resume_text: str, job_text: str) -> dict:
    match = match_resume_job(resume_text, job_text)
    return {
        "strong": [{"skill": skill, "priority": "LOW", "reason": "Present in both the resume and job description."} for skill in match["matched"]],
        "needs_improvement": [{"skill": skill, "priority": "MEDIUM", "reason": "Related experience should be stronger and more measurable."} for skill in match["partial"]],
        "missing": [{"skill": skill, "priority": "HIGH", "reason": "Required or preferred by the target role but absent from the resume."} for skill in match["missing"]],
    }


def build_roadmap(resume_text: str, job_text: str, target_role: str = "Target Role") -> dict:
    gap = build_skill_gap(resume_text, job_text)
    missing = [item["skill"] for item in gap["missing"]]
    if not missing:
        missing = ["portfolio depth", "system design"]
    topics = missing[:6]
    roadmap = []
    for index, topic in enumerate(topics, start=1):
        roadmap.append({
            "week": index,
            "topic": topic,
            "what_to_learn": f"Core concepts and practical patterns for {topic}.",
            "why_it_matters": f"It is relevant to the {target_role} role.",
            "practice_task": f"Complete a small exercise demonstrating {topic}.",
            "mini_project": f"Build a portfolio feature that uses {topic}.",
            "expected_outcome": f"Explain and demonstrate {topic} confidently.",
        })
    return {"role": target_role, "roadmap": roadmap}
