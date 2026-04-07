from pydantic import BaseModel, Field


class LogAnalysisRequest(BaseModel):
    log: str = Field(..., min_length=1, description="Raw log text to analyze")


class RetrievedIncident(BaseModel):
    id: str
    log: str
    root_cause: str
    severity: str
    fix: str
    similarity_score: float


class LogAnalysisResponse(BaseModel):
    log: str
    model: str
    category: str
    explanation: str
    possible_causes: list[str]
    severity: str
    root_cause: str
    suggested_fix: str
    action: str
    similar_incidents: list[RetrievedIncident]
