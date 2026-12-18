import json
import requests

from backend.config import settings


PREFERRED_MODELS = ("qwen2.5:3b", "llama3.2:3b", "llama3.2:latest")


class OllamaService:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")

    def health(self) -> dict:
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=3)
            response.raise_for_status()
        except requests.RequestException as exc:
            return {"available": False, "models": [], "active_model": None, "error": str(exc)}

        models = [item["name"] for item in response.json().get("models", [])]
        active = settings.chat_model or self.select_model(models)
        if active not in models:
            active = None
        return {"available": True, "models": models, "active_model": active, "error": None}

    def select_model(self, models: list[str]) -> str | None:
        for preferred in PREFERRED_MODELS:
            if preferred in models:
                return preferred
        return models[0] if models else None

    def generate(self, prompt: str, model: str | None = None) -> str:
        health = self.health()
        if not health["available"]:
            raise RuntimeError("Ollama is not running. Start Ollama and try again.")
        selected = model or health["active_model"]
        if not selected:
            raise RuntimeError("No Ollama model is available.")

        response = requests.post(
            f"{self.base_url}/api/generate",
            json={"model": selected, "prompt": prompt, "stream": False},
            timeout=90,
        )
        response.raise_for_status()
        return response.json().get("response", "").strip()

    def generate_json(self, prompt: str, model: str | None = None) -> dict:
        response = self.generate(prompt, model)
        try:
            start = response.find("{")
            end = response.rfind("}")
            if start >= 0 and end >= start:
                return json.loads(response[start : end + 1])
        except json.JSONDecodeError:
            pass
        raise ValueError("The AI response was not valid JSON.")


ollama = OllamaService()
