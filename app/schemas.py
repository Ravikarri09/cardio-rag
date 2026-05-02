from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    case_summary: str = Field(..., min_length=20, max_length=6000)
    top_k: int = Field(default=4, ge=1, le=8)


class RetrievedCase(BaseModel):
    case_id: str
    score: float
    age: str
    sex: str
    diagnosis: str
    treatment: str
    outcome: str
    source: str


class QueryResponse(BaseModel):
    answer: str
    retrieved_cases: list[RetrievedCase]
    safety_note: str
