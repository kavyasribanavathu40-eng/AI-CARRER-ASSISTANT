import re
from dataclasses import dataclass

import numpy as np
import requests

from backend.config import settings


@dataclass
class RagChunk:
    document_name: str
    chunk_id: int
    text: str
    embedding: np.ndarray | None = None
    page_number: int | None = None


class RagService:
    def __init__(self) -> None:
        self.chunks: list[RagChunk] = []

    def ingest(self, document_name: str, text: str) -> int:
        words = re.findall(r"\S+", text)
        chunk_size = 350
        chunks = [
            " ".join(words[index : index + chunk_size])
            for index in range(0, len(words), chunk_size)
        ]
        for chunk_id, chunk in enumerate(chunks, start=1):
            embedding = self.embed(chunk)
            self.chunks.append(
                RagChunk(
                    document_name=document_name,
                    chunk_id=chunk_id,
                    text=chunk,
                    embedding=embedding,
                )
            )
        return len(chunks)

    def embed(self, text: str) -> np.ndarray | None:
        try:
            response = requests.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/embeddings",
                json={"model": settings.embedding_model, "prompt": text},
                timeout=20,
            )
            response.raise_for_status()
            return np.asarray(response.json()["embedding"], dtype=np.float32)
        except (requests.RequestException, KeyError, ValueError):
            return None

    def retrieve(self, query: str, top_k: int = 4) -> list[dict]:
        query_embedding = self.embed(query)
        scored = []
        query_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
        for chunk in self.chunks:
            score = 0.0
            if query_embedding is not None and chunk.embedding is not None:
                denominator = float(np.linalg.norm(query_embedding) * np.linalg.norm(chunk.embedding))
                if denominator:
                    score = float(np.dot(query_embedding, chunk.embedding) / denominator)
            else:
                chunk_tokens = set(re.findall(r"[a-z0-9]+", chunk.text.lower()))
                union = query_tokens | chunk_tokens
                score = len(query_tokens & chunk_tokens) / len(union) if union else 0.0
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "document_name": chunk.document_name,
                "chunk_id": chunk.chunk_id,
                "page_number": chunk.page_number,
                "similarity_score": round(score, 4),
                "text": chunk.text,
            }
            for score, chunk in scored[:top_k]
        ]


rag = RagService()
