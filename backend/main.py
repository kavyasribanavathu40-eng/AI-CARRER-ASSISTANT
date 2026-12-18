import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db
from backend.schemas import ChatRequest, JobRequest, MatchRequest
from backend.services.analysis_service import (
    analyze_job,
    analyze_resume,
    build_roadmap,
    build_skill_gap,
    calculate_ats,
    match_resume_job,
)
from backend.services.document_service import extract_text, validate_upload
from backend.services.ollama_service import ollama
from backend.services.rag_service import rag
from backend.config import settings
from backend.api.rag_routes import router as rag_router


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai-career-copilot")

app = FastAPI(
    title="AI Career Copilot",
    description="Local-first career analysis and interview assistance.",
    version="0.1.0",
)


@asynccontextmanager
async def lifespan(application: FastAPI):
    init_db()
    logger.info("Database initialized")
    health = ollama.health()
    logger.info("Ollama available=%s model=%s", health["available"], health["active_model"])
    yield


app.router.lifespan_context = lifespan
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(rag_router)


@app.get("/api/health")
def health() -> dict:
    ollama_status = ollama.health()
    return {
        "status": "ok",
        "database": "ready",
        "ollama": ollama_status,
    }


@app.get("/api/models")
def models() -> dict:
    return ollama.health()


@app.post("/api/resume/upload")
async def upload_resume(file: UploadFile = File(...)) -> dict:
    try:
        content = await file.read()
        validate_upload(file.filename or "", len(content), settings.max_upload_mb)
        text = extract_text(file.filename or "", content)
        return {
            "filename": file.filename,
            "text": text,
            "character_count": len(text),
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception:
        logger.exception("Resume document processing failed")
        raise HTTPException(status_code=422, detail="The resume could not be processed.")


@app.post("/api/resume/analyze")
def resume_analyze(payload: dict) -> dict:
    text = payload.get("text", "")
    if len(text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Resume text is empty or too short.")
    return analyze_resume(text)


@app.post("/api/job/analyze")
def job_analyze(payload: JobRequest) -> dict:
    return {"title": payload.title, **analyze_job(payload.text)}


@app.post("/api/match")
def match(payload: MatchRequest) -> dict:
    return match_resume_job(payload.resume_text, payload.job_text)


@app.post("/api/ats-score")
def ats(payload: MatchRequest) -> dict:
    return calculate_ats(payload.resume_text, payload.job_text)


@app.post("/api/skill-gap")
def skill_gap(payload: MatchRequest) -> dict:
    return build_skill_gap(payload.resume_text, payload.job_text)


@app.post("/api/roadmap")
def roadmap(payload: MatchRequest) -> dict:
    return build_roadmap(payload.resume_text, payload.job_text)


@app.post("/api/chat")
def chat(payload: ChatRequest) -> dict:
    prompt_path = Path(__file__).parent / "prompts" / "career_chat.txt"
    retrieved = rag.retrieve(payload.message) if rag.chunks else []
    rag_context = "\n\n".join(item["text"] for item in retrieved)
    combined_context = "\n\n".join(part for part in (payload.context, rag_context) if part)
    prompt_template = prompt_path.read_text(encoding="utf-8")
    prompt = prompt_template.format(
        resume_text=payload.resume_text[:6000],
        job_text=payload.job_text[:6000],
        context=combined_context[:4000],
        question=payload.message,
    )
    try:
        answer = ollama.generate(prompt)
        return {
            "answer": answer,
            "source": "uploaded_career_knowledge" if retrieved else "general_ai",
            "retrieved": retrieved,
        }
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception:
        logger.exception("Career chat generation failed")
        raise HTTPException(status_code=502, detail="The local AI could not answer the request.")


@app.post("/api/interview/start")
def interview_start(payload: dict) -> dict:
    role = payload.get("role", "Software Engineer")
    interview_type = payload.get("interview_type", "Technical")
    difficulty = payload.get("difficulty", "Medium")
    question_prompt = (
        f"Ask one realistic {difficulty.lower()}-difficulty {interview_type.lower()} interview "
        f"question for a {role} role. Return only the question."
    )
    try:
        question = ollama.generate(question_prompt)
    except RuntimeError:
        question = f"Tell me about a project that best demonstrates your readiness for a {role} role."
    return {
        "session_id": 1,
        "question": question,
        "role": role,
        "interview_type": interview_type,
        "difficulty": difficulty,
    }


@app.post("/api/interview/answer")
def interview_answer(payload: dict) -> dict:
    question = payload.get("question", "")
    answer = payload.get("answer", "")
    if len(answer.strip()) < 5:
        raise HTTPException(status_code=400, detail="Your interview answer is too short.")

    prompt = (
        "Evaluate this interview answer objectively. Return only JSON with keys "
        "score, strengths, weaknesses, improved_answer, follow_up_question. "
        f"Question: {question}\nAnswer: {answer}"
    )
    try:
        evaluation = ollama.generate_json(prompt)
        return evaluation
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/dashboard")
def dashboard() -> dict:
    return {
        "resume_status": "Ready for upload",
        "target_role": "Not selected",
        "ats_score": None,
        "skill_match_percentage": None,
        "top_skill_gaps": [],
        "interview_performance": None,
        "recent_analyses": [],
        "recommended_next_action": "Upload a resume to begin.",
    }
