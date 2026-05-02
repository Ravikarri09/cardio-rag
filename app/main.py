from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.rag import CardioRAG
from app.safety import SAFETY_NOTE, contains_phi_hint
from app.schemas import QueryRequest, QueryResponse, RetrievedCase

app = FastAPI(title="CardioRAG Clinical Assistant", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

rag = CardioRAG()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    if contains_phi_hint(request.case_summary):
        raise HTTPException(
            status_code=400,
            detail="Remove patient-identifying information before querying the assistant.",
        )

    answer, cases = rag.answer(request.case_summary, top_k=request.top_k)
    retrieved = [
        RetrievedCase(
            case_id=case["case_id"],
            score=case["score"],
            age=str(case.get("age", "")),
            sex=str(case.get("sex", "")),
            diagnosis=str(case.get("diagnosis", "")),
            treatment=str(case.get("treatment", "")),
            outcome=str(case.get("outcome", "")),
            source=str(case.get("source", "")),
        )
        for case in cases
    ]
    return QueryResponse(answer=answer, retrieved_cases=retrieved, safety_note=SAFETY_NOTE)
