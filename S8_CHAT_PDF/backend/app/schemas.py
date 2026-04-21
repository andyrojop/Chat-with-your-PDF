from pydantic import BaseModel, Field
from typing import List


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: int = Field(default=4, ge=1, le=8)


class RetrievedChunk(BaseModel):
    content: str
    score: float


class AskResponse(BaseModel):
    answer: str
    retrieved_chunks: List[RetrievedChunk]
