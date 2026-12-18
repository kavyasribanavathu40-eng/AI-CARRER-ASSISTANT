from pydantic import BaseModel, Field


class JobRequest(BaseModel):
    text: str = Field(min_length=10)
    title: str | None = None


class MatchRequest(BaseModel):
    resume_text: str = Field(min_length=20)
    job_text: str = Field(min_length=20)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    resume_text: str = ""
    job_text: str = ""
    context: str = ""
