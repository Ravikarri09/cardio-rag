import os
from dataclasses import dataclass

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from app.safety import SAFETY_NOTE, build_guarded_prompt

load_dotenv()


@dataclass
class RAGConfig:
    chroma_dir: str = os.getenv("CHROMA_DIR", ".chroma")
    collection_name: str = os.getenv("COLLECTION_NAME", "cardiology_cases")
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    llm_provider: str = os.getenv("LLM_PROVIDER", "grok").lower()
    xai_api_key: str | None = os.getenv("XAI_API_KEY")
    grok_model: str = os.getenv("GROK_MODEL", "grok-4.20-reasoning")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5.2")


class CardioRAG:
    def __init__(self, config: RAGConfig | None = None):
        self.config = config or RAGConfig()
        self.client = chromadb.PersistentClient(path=self.config.chroma_dir)
        self.embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=self.config.embedding_model
        )
        self.collection = self.client.get_or_create_collection(
            name=self.config.collection_name,
            embedding_function=self.embedding_fn,
            metadata={"description": "De-identified cardiology treatment cases"},
        )
        self.llm_client = self._make_llm_client()
        self.llm_model = self._selected_model()

    def _make_llm_client(self) -> OpenAI | None:
        if self.config.llm_provider == "grok" and self.config.xai_api_key:
            return OpenAI(
                api_key=self.config.xai_api_key,
                base_url="https://api.x.ai/v1",
                timeout=120.0,
            )
        if self.config.llm_provider == "openai" and os.getenv("OPENAI_API_KEY"):
            return OpenAI(timeout=120.0)
        return None

    def _selected_model(self) -> str:
        if self.config.llm_provider == "grok":
            return self.config.grok_model
        return self.config.openai_model

    def retrieve(self, case_summary: str, top_k: int = 4) -> list[dict]:
        results = self.collection.query(
            query_texts=[case_summary],
            n_results=top_k,
            include=["metadatas", "documents", "distances"],
        )
        cases = []
        for metadata, document, distance in zip(
            results["metadatas"][0],
            results["documents"][0],
            results["distances"][0],
            strict=False,
        ):
            item = dict(metadata)
            item["document"] = document
            item["score"] = round(1 / (1 + float(distance)), 4)
            cases.append(item)
        return cases

    def answer(self, case_summary: str, top_k: int = 4) -> tuple[str, list[dict]]:
        cases = self.retrieve(case_summary, top_k=top_k)
        context = "\n\n".join(
            f"case_id: {case['case_id']}\n{case['document']}" for case in cases
        )
        prompt = build_guarded_prompt(case_summary, context)

        if self.llm_client:
            try:
                answer = self._llm_answer(prompt)
            except OpenAIError as exc:
                answer = (
                    "LLM generation failed, so this response used the local retrieval "
                    f"fallback instead. API error: {exc.__class__.__name__}.\n\n"
                    f"{self._template_answer(cases)}"
                )
        else:
            answer = self._template_answer(cases)
        return answer, cases

    def _llm_answer(self, prompt: str) -> str:
        response = self.llm_client.responses.create(
            model=self.llm_model,
            reasoning={"effort": "low"},
            instructions=(
                "You are a careful clinical decision-support assistant for licensed doctors. "
                "Use only the supplied current-case summary and retrieved historical cases. "
                "Do not provide patient-facing instructions. Do not claim certainty. "
                "Always cite retrieved case IDs when discussing historical examples."
            ),
            input=prompt,
        )
        return response.output_text.strip()

    def _template_answer(self, cases: list[dict]) -> str:
        if not cases:
            return (
                "No similar indexed cases were found. Review the patient directly and "
                "consider indexing more de-identified historical cases before relying on retrieval."
            )

        case_lines = []
        treatment_lines = []
        difference_lines = []
        for case in cases:
            case_lines.append(
                f"- {case['case_id']}: {case.get('diagnosis', 'Unknown diagnosis')} "
                f"with outcome: {case.get('outcome', 'not recorded')}."
            )
            treatment_lines.append(
                f"- {case['case_id']}: {case.get('treatment', 'Treatment not recorded')}."
            )

        difference_lines.append(
            "- Confirm ECG findings, serial troponins, hemodynamics, renal function, bleeding risk, "
            "allergies, contraindications, current medicines, and time from symptom onset."
        )
        difference_lines.append(
            "- The retrieved cases are analogies, not rules; compare age, comorbidities, severity, "
            "and local resource availability before applying lessons."
        )

        return "\n".join(
            [
                "Similar historical patterns:",
                *case_lines,
                "",
                "Treatment approaches seen in retrieved cases:",
                *treatment_lines,
                "",
                "Key differences or missing data to check:",
                *difference_lines,
                "",
                f"Safety reminder: {SAFETY_NOTE}",
            ]
        )
