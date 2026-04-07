import logging
from typing import Any

from src.services.workflow import analysis_workflow


logger = logging.getLogger(__name__)


async def analyze_log(log_text: str) -> dict[str, Any]:
    initial_state = {"log": log_text}

    result = await analysis_workflow.ainvoke(initial_state)

    logger.info(
        "Workflow complete | category=%s | severity=%s | incidents=%d",
        result.get("category"),
        result.get("severity"),
        len(result.get("similar_incidents", [])),
    )

    return result
