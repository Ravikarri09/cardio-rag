SAFETY_NOTE = (
    "Clinical decision support only. Verify against the current patient record, local protocols, "
    "current cardiology guidelines, contraindications, allergies, and specialist judgement."
)


PHI_HINTS = [
    "patient name",
    "phone",
    "address",
    "email",
    "medical record number",
    "mrn",
    "aadhaar",
    "social security",
]


def contains_phi_hint(text: str) -> bool:
    normalized = text.lower()
    return any(hint in normalized for hint in PHI_HINTS)


def build_guarded_prompt(case_summary: str, context: str) -> str:
    return f"""You are assisting a licensed doctor with cardiology case comparison.

Rules:
- Do not diagnose the patient definitively.
- Do not invent facts that are not in the current case or retrieved historical cases.
- Cite similar cases by case_id.
- Mention uncertainty and missing information.
- Suggest checks a doctor may consider, not orders the patient must follow.

Current case:
{case_summary}

Retrieved historical cases:
{context}

Write a concise clinical decision-support note with:
1. Similar historical patterns.
2. Treatment approaches seen in those cases.
3. Key differences or missing data.
4. Safety reminders.
"""
