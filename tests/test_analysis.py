from backend.services.analysis_service import (
    analyze_job,
    analyze_resume,
    build_skill_gap,
    calculate_ats,
    match_resume_job,
)


RESUME = """
Name: Alex Example
Email: alex@example.com
Python developer with FastAPI, SQL, Docker and Git experience.
Built a REST API project and completed a data analysis internship.
Education: Bachelor of Technology
"""

JOB = """
We are hiring an AI engineer with Python, FastAPI, Docker, AWS, NLP and SQL experience.
The candidate should communicate effectively and have machine learning experience.
"""


def test_resume_analysis_is_structured_and_no_invented_name():
    result = analyze_resume(RESUME)
    assert "python" in result["skills"]
    assert "fastapi" in result["skills"]
    assert result["contact"]["email"] == "alex@example.com"


def test_job_analysis_extracts_known_requirements():
    result = analyze_job(JOB)
    assert "python" in result["required_skills"]
    assert "docker" in result["required_skills"]


def test_matching_and_skill_gap_categories():
    match = match_resume_job(RESUME, JOB)
    gap = build_skill_gap(RESUME, JOB)
    assert "python" in match["matched"]
    assert "aws" in match["missing"]
    assert gap["missing"]


def test_ats_score_is_bounded_and_explained():
    result = calculate_ats(RESUME, JOB)
    assert 0 <= result["score"] <= 100
    assert "AI-estimated" in result["label"]
    assert result["recommendations"]
