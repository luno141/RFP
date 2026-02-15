import json
from typing import Any, Dict, List
from app.xai_client import call_grok_structured
from app.schemas import Requirement, MappingItem

MAPPING_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "mapping": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "requirement_id": {"type": "string"},
                    "recommended_services": {"type": "array", "items": {"type": "string"}},
                    "coverage": {"type": "string", "enum": ["covered", "partial", "not_covered"]},
                    "implementation_note": {"type": "string"},
                    "risks": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["requirement_id","recommended_services","coverage","implementation_note","risks"],
                "additionalProperties": False,
            }
        }
    },
    "required": ["mapping"],
    "additionalProperties": False,
}

INSTRUCTIONS = """You are a cloud solution architect.
Map each requirement to services from the provided catalog.

Rules:
- Use ONLY service names that appear in the catalog list.
- recommended_services: 1 to 4 items.
- coverage:
  - covered: services directly satisfy
  - partial: needs custom work + services
  - not_covered: no good match
- implementation_note: short practical plan
- risks: missing info, dependencies, assumptions

Return ONLY valid JSON matching the schema.
"""

def load_services(path: str) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def map_requirements_llm(requirements: List[Requirement], services_catalog: List[Dict[str, Any]]) -> List[MappingItem]:
    catalog_names = [s["name"] for s in services_catalog]
    user = json.dumps({
        "service_catalog_names": catalog_names,
        "requirements": [r.model_dump() for r in requirements],
    }, ensure_ascii=False)

    out = call_grok_structured(
        instructions=INSTRUCTIONS,
        user_content=user,
        schema_name="rfp_service_mapping",
        schema=MAPPING_SCHEMA,
        temperature=0.1,
    )
    return [MappingItem(**m) for m in out["mapping"]]
