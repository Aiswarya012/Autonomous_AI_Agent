import logging

from fastapi import APIRouter, HTTPException

from src.config.settings import settings
from src.models.schemas import LogAnalysisRequest, LogAnalysisResponse, RetrievedIncident
from src.services.analyzer_service import analyze_log
from src.services.audit_logger import audit_logger
from src.services.llm_service import llm_service


logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/analyze", response_model=LogAnalysisResponse)
async def analyze_endpoint(request: LogAnalysisRequest) -> LogAnalysisResponse:
    healthy = await llm_service.health_check()
    if not healthy:
        raise HTTPException(status_code=503, detail="LLM service is unavailable")

    result = await analyze_log(request.log)
    audit_logger.log_analysis(request.log, result)

    similar = [
        RetrievedIncident(
            id=inc["id"],
            log=inc["log"],
            root_cause=inc["root_cause"],
            severity=inc["severity"],
            fix=inc["fix"],
            similarity_score=inc["similarity_score"],
        )
        for inc in result.get("similar_incidents", [])
    ]

    return LogAnalysisResponse(
        log=request.log,
        model=settings.llm.model,
        category=result.get("category", "unknown"),
        explanation=result.get("explanation", ""),
        possible_causes=result.get("possible_causes", []),
        severity=result.get("severity", "unknown"),
        root_cause=result.get("root_cause", ""),
        suggested_fix=result.get("suggested_fix", ""),
        action=result.get("action", ""),
        similar_incidents=similar,
    )
