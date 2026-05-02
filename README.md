# CardioRAG Clinical Assistant

CardioRAG is a starter retrieval-augmented generation system for doctors who need to compare a current heart-disease case with similar previously treated cases.

This project is for clinical decision support research and education. It is not a diagnostic device, not a replacement for clinician judgement, and not ready for patient-facing use without validation, privacy review, security review, and local regulatory approval.

## What It Does

- Ingests de-identified cardiology cases from CSV.
- Builds a local vector index with ChromaDB.
- Retrieves similar historical cases for a new patient summary.
- Produces an evidence-grounded assistant response with citations to retrieved cases.
- Provides a web UI with optional browser voice input and text-to-speech.

## Project Structure

```text
cardio-rag/
  app/
    main.py
    rag.py
    schemas.py
    safety.py
  data/
    synthetic_cardiology_cases.csv
  scripts/
    ingest_cases.py
  web/
    index.html
    styles.css
    app.js
  requirements.txt
  .env.example
```

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/ingest_cases.py --csv data/synthetic_cardiology_cases.csv
uvicorn app.main:app --reload
```

Open `web/index.html` in a browser, or serve the folder locally:

```bash
python -m http.server 8080 --directory web
```

Then visit `http://localhost:8080`.

## Use Your Grok API Key

Create a `.env` file from `.env.example`:

```bash
copy .env.example .env
```

Edit `.env` and set:

```text
LLM_PROVIDER=grok
XAI_API_KEY=your_real_xai_key_here
GROK_MODEL=grok-4.20-reasoning
```

When `XAI_API_KEY` is present, the backend uses xAI's OpenAI-compatible Responses API endpoint at `https://api.x.ai/v1` to generate the clinical decision-support note from retrieved cases. Without a key, it falls back to a deterministic local template.

You can switch back to OpenAI later:

```text
LLM_PROVIDER=openai
OPENAI_API_KEY=your_real_openai_key_here
OPENAI_MODEL=gpt-5.2
```

Never put a real patient identifier or unapproved PHI into an external API request. For real clinical use, your institution must approve the privacy, security, data retention, and regulatory setup.

## Dataset Options

Included:

- `data/synthetic_cardiology_cases.csv` contains fictional, de-identified cases for development only.

Recommended real-world sources:

- MIMIC-IV-Note from PhysioNet: de-identified discharge summaries and radiology reports. It is restricted access and requires credentialing, training, and a data use agreement.
- UCI Heart Disease dataset: useful for structured ML experiments, but it is not enough by itself for case-note RAG because it does not include full treatment narratives.
- Your institution's historical cases: only after IRB/legal/privacy approval and de-identification.

## CSV Format

Required columns:

```text
case_id,age,sex,presentation,history,findings,diagnosis,treatment,outcome,follow_up,source
```

## Safety Design

The assistant is intentionally conservative:

- It cites retrieved cases.
- It avoids making unsupported definitive claims.
- It reminds the user to follow local protocols and guidelines.
- It refuses patient-identifying data in examples and logs.

For production, add:

- Authentication and role-based access.
- Audit logging.
- PHI detection/redaction.
- Dataset provenance controls.
- Clinical validation and bias evaluation.
- Human-in-the-loop sign-off.
