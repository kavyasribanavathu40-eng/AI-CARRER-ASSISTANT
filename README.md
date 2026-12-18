# AI Career Copilot

AI Career Copilot is a local-first career preparation application for resume analysis, job matching, skill-gap reporting, career roadmaps, AI chat, RAG over career documents, and interview practice.

## Problem
Job seekers often need to repeat resume tailoring and interview preparation without a structured, private workflow. This project combines document analysis and optional local Ollama models into one portfolio-focused application.

## Features
- PDF, DOCX, and TXT resume upload and extraction
- Structured resume and job-description analysis
- Resume-to-job skill matching
- Clearly labeled AI-estimated ATS compatibility
- Skill-gap and prioritized learning-roadmap reporting
- Career chat grounded by resume, job, and retrieved context when available
- Local Ollama model detection
- Interview question and answer evaluation
- Career dashboard

## Architecture
- FastAPI REST backend
- Streamlit dashboard
- SQLAlchemy and SQLite
- Local Ollama generation and embeddings
- In-memory RAG chunks with Ollama embeddings and keyword fallback
- Modular analysis, document, Ollama, RAG, and API services

## Tech Stack
Python 3.14, FastAPI, Pydantic, SQLAlchemy, SQLite, Streamlit, PyMuPDF, python-docx, Requests, and Ollama.

## Requirements
- Python 3.14
- Optional: Ollama on `http://localhost:11434`
- Optional models: `qwen2.5:3b`, `llama3.2:3b`, or another locally installed compatible model
- Optional embeddings: `nomic-embed-text`

## Installation
```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Ollama Setup
Install Ollama separately, start it, and pull only the models you choose:

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

The app automatically detects installed models and does not silently download them. Ollama-dependent features show clear unavailable errors.

## Run
Terminal 1:
```powershell
.\\.venv\\Scripts\\python.exe -m uvicorn backend.main:app --reload
```

Terminal 2:
```powershell
.\\.venv\\Scripts\\python.exe -m streamlit run frontend/app.py
```

Open Streamlit at `http://localhost:8501` and API documentation at `http://localhost:8000/docs`.

## API Overview
- `POST /api/resume/upload`
- `POST /api/resume/analyze`
- `POST /api/job/analyze`
- `POST /api/match`
- `POST /api/ats-score`
- `POST /api/skill-gap`
- `POST /api/roadmap`
- `POST /api/chat`
- `POST /api/interview/start`
- `POST /api/interview/answer`
- `POST /api/rag/upload`
- `GET /api/dashboard`
- `GET /api/models`
- `GET /api/health`

## Project Structure
```text
backend/
  api/
  prompts/
  services/
  config.py
  database.py
  main.py
  models.py
  schemas.py
frontend/
tests/
data/
uploads/
```

## ATS Disclaimer
The ATS score is an explicitly labeled estimate based on deterministic keyword and resume-structure signals. It does not claim to reproduce a real employer ATS.

## Testing
```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
```

## Future Improvements
- Persistent RAG document and chunk storage
- Authentication and per-user profiles
- PDF export for reports
- More advanced resume section parsing
- Persistent dashboard history

## Author
AI Career Copilot
