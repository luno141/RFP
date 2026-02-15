from typing import Any, Dict, List
from app.xai_client import call_grok_structured
from app.schemas import Requirement

REQUIREMENTS_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "requirements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "category": {"type": "string"},
                    "priority": {"type": "string", "enum": ["Must", "Should", "Could"]},
                    "text": {"type": "string"},
                    "acceptance_criteria": {"type": "array", "items": {"type": "string"}},
                    "questions": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id","category","priority","text","acceptance_criteria","questions"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["requirements"],
    "additionalProperties": False,
}

INSTRUCTIONS = """You are an RFP analyst for a cloud vendor.
Extract the RFP requirements into a clean list.

Rules:
- Create 12 to 35 requirements depending on content.
- IDs must be REQ-001, REQ-002, ...
- category must be one of:
  Security, Infrastructure, Networking, Data, Containers, Observability, Compliance, SLA, Application, General
- priority: Must if implied mandatory/shall/required, else Should; Could only if explicitly optional.
- acceptance_criteria: measurable checks if possible; else [].
- questions: clarification questions if ambiguous.

Return ONLY valid JSON matching the schema.
"""

def extract_requirements_llm(rfp_text: str) -> List[Requirement]:
    user = f"RFP TEXT:\n{rfp_text[:120000]}"
    out = call_grok_structured(
        instructions=INSTRUCTIONS,
        user_content=user,
        schema_name="rfp_requirements",
        schema=REQUIREMENTS_SCHEMA,
        temperature=0.1,
    )
    return [Requirement(**r) for r in out["requirements"]]

