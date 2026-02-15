from pydantic import BaseModel, Field
from typing import List, Literal, Dict

Priority = Literal["Must", "Should", "Could"]
Coverage = Literal["covered", "partial", "not_covered"]

class RFPMetadata(BaseModel):
    title: str = "Unknown RFP"
    client: str = "Unknown"
    deadline: str = "Unknown"
    submission_format: str = "Unknown"
    summary_bullets: List[str] = Field(default_factory=list)

class Requirement(BaseModel):
    id: str
    category: str
    priority: Priority
    text: str
    acceptance_criteria: List[str] = Field(default_factory=list)
    questions: List[str] = Field(default_factory=list)

class MappingItem(BaseModel):
    requirement_id: str
    recommended_services: List[str]
    coverage: Coverage
    implementation_note: str = ""
    risks: List[str] = Field(default_factory=list)

class PricingEstimate(BaseModel):
    timeline_weeks: int
    effort_hours: Dict[str, int]
    total_cost: int
    assumptions: List[str]
    add_ons: List[Dict[str, int]] = Field(default_factory=list)

class PipelineResult(BaseModel):
    metadata: RFPMetadata
    requirements: List[Requirement]
    mapping: List[MappingItem]
    pricing: PricingEstimate
    proposal_markdown: str
