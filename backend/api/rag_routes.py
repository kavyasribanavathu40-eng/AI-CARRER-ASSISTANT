from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.config import settings
from backend.services.document_service import extract_text, validate_upload
from backend.services.rag_service import rag


router = APIRouter(prefix="/api/rag", tags=["RAG"])


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)) -> dict:
    content = await file.read()
    try:
        validate_upload(file.filename or "", len(content), settings.max_upload_mb)
        text = extract_text(file.filename or "", content)
        chunk_count = rag.ingest(file.filename or "document", text)
        return {"filename": file.filename, "chunk_count": chunk_count}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
