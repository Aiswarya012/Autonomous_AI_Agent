from typing import Any, TypedDict


class AnalysisState(TypedDict, total=False):
    log: str
    category: str
    similar_incidents: list[dict[str, Any]]
    explanation: str
    possible_causes: list[str]
    severity: str
    root_cause: str
    suggested_fix: str
    action: str
