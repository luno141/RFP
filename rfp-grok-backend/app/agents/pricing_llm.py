import json
from typing import Any, Dict, List
from app.xai_client import call_grok_structured
from app.schemas import Requirement, MappingItem, PricingEstimate

PRICING_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "timeline_weeks": {"type": "integer", "minimum": 1, "maximum": 52},
        "effort_hours": {"type": "object", "additionalProperties": {"type": "integer", "minimum": 0}},
        "total_cost": {"type": "integer", "minimum": 0},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "add_ons": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "cost": {"type": "integer", "minimum": 0}},
                "required": ["name","cost"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["timeline_weeks","effort_hours","total_cost","assumptions","add_ons"],
    "additionalProperties": False,
}

INSTRUCTIONS = """You are a presales pricing analyst for a cloud vendor.
Create a rough but defensible estimate based on requirements and mapping.

Rules:
- Use ONLY roles present in the provided rate_card.
- effort_hours per role: integers.
- total_cost MUST be computed as sum(hours * rate) using the provided rate_card.
- timeline_weeks should match total effort ballpark.
- assumptions: 5-10 concrete bullets.
- add_ons: 2-5 optional items.

Return ONLY valid JSON matching the schema.
"""

def load_rate_card(path: str) -> Dict[str, int]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def estimate_pricing_llm(requirements: List[Requirement], mapping: List[MappingItem], rate_card: Dict[str, int]) -> PricingEstimate:
    user = json.dumps({
        "rate_card": rate_card,
        "requirements": [r.model_dump() for r in requirements],
        "mapping": [m.model_dump() for m in mapping],
    }, ensure_ascii=False)

    out = call_grok_structured(
        instructions=INSTRUCTIONS,
        user_content=user,
        schema_name="rfp_pricing",
        schema=PRICING_SCHEMA,
        temperature=0.2,
    )

    # Defensive recompute (LLMs sometimes mis-add)
    total = 0
    for role, hours in out["effort_hours"].items():
        total += int(hours) * int(rate_card.get(role, 0))
    out["total_cost"] = total

    return PricingEstimate(**out)
