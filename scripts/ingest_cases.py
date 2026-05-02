import argparse
import os
import sys
from pathlib import Path

import chromadb
import pandas as pd
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")


REQUIRED_COLUMNS = {
    "case_id",
    "age",
    "sex",
    "presentation",
    "history",
    "findings",
    "diagnosis",
    "treatment",
    "outcome",
    "follow_up",
    "source",
}


def case_to_document(row: pd.Series) -> str:
    return "\n".join(
        [
            f"Age/Sex: {row.age}/{row.sex}",
            f"Presentation: {row.presentation}",
            f"History: {row.history}",
            f"Findings: {row.findings}",
            f"Diagnosis: {row.diagnosis}",
            f"Treatment: {row.treatment}",
            f"Outcome: {row.outcome}",
            f"Follow-up: {row.follow_up}",
            f"Source: {row.source}",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to de-identified cases CSV")
    parser.add_argument("--reset", action="store_true", help="Delete existing collection first")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    df = pd.read_csv(csv_path).fillna("")
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    chroma_dir = os.getenv("CHROMA_DIR", ".chroma")
    collection_name = os.getenv("COLLECTION_NAME", "cardiology_cases")
    embedding_model = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )

    client = chromadb.PersistentClient(path=chroma_dir)
    if args.reset:
        try:
            client.delete_collection(collection_name)
        except ValueError:
            pass

    embedding_fn = SentenceTransformerEmbeddingFunction(model_name=embedding_model)
    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=embedding_fn,
        metadata={"description": "De-identified cardiology treatment cases"},
    )

    ids = df["case_id"].astype(str).tolist()
    documents = [case_to_document(row) for row in df.itertuples(index=False)]
    metadatas = [
        {
            "case_id": str(row.case_id),
            "age": str(row.age),
            "sex": str(row.sex),
            "diagnosis": str(row.diagnosis),
            "treatment": str(row.treatment),
            "outcome": str(row.outcome),
            "source": str(row.source),
        }
        for row in df.itertuples(index=False)
    ]

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    print(f"Ingested {len(ids)} cases into collection '{collection_name}' at {chroma_dir}")


if __name__ == "__main__":
    main()
