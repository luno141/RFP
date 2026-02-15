import json
from typing import Any, Dict, List
from app.xai_client import get_client
from app.config import settings
from app.schemas import RFPMetadata, Requirement, MappingItem, PricingEstimate

def generate_proposal_markdown(
    metadata: RFPMetadata,
    requirements: List[Requirement],
    mapping: List[MappingItem],
    pricing: PricingEstimate,
    case_studies: List[Dict[str, Any]],
) -> str:
    client = get_client()

    payload = {
        "metadata": metadata.model_dump(),
        "requirements": [r.model_dump() for r in requirements],
        "mapping": [m.model_dump() for m in mapping],
        "pricing": pricing.model_dump(),
        "case_studies": case_studies,
    }

    instructions = """You are a proposal writer for a cloud vendor.
Write a professional proposal in Markdown with sections:
1. Executive Summary
2. Understanding of Requirements
3. Proposed Cloud Solution (architecture bullets)
4. Implementation Plan & Timeline
5. Security & Compliance
6. Pricing (with assumptions)
7. Risks & Mitigations
8. Relevant Case Studies
9. Next Steps

Also include a compliance matrix table: REQ ID | coverage | services.
Do not invent certifications or claims not present in input.
"""

    resp = client.responses.create(
        model=settings.XAI_MODEL,
        instructions=instructions,
        input=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        temperature=0.3,
    )
    md = getattr(resp, "output_text", "")
    return md.strip()

