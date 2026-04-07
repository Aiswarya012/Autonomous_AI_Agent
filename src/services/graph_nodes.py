import json
import logging
import re
from typing import Any

from src.models.state import AnalysisState
from src.services.llm_service import llm_service
from src.services.rag_service import rag_service


logger = logging.getLogger(__name__)


def _extract_json(text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("LLM response did not contain valid JSON")
    return json.loads(match.group())


async def classify_log(state: AnalysisState) -> AnalysisState:
    prompt = (
        f"Classify this log into exactly one category.\n"
        f"Categories: network, database, security, system, application, "
        f"orchestration, container, hardware, ci_cd, monitoring, webserver, messaging\n\n"
        f"Log: {state['log']}\n\n"
        f'Respond ONLY with JSON: {{"category": "chosen_category"}}'
    )

    raw = await llm_service.generate(prompt=prompt)
    try:
        parsed = _extract_json(raw)
        category = parsed.get("category", "unknown")
    except (ValueError, json.JSONDecodeError):
        category = "unknown"

    logger.info("classify_log | category=%s", category)
    return {"category": category}


async def retrieve_context(state: AnalysisState) -> AnalysisState:
    incidents = rag_service.retrieve(state["log"], top_k=3)
    logger.info(
        "retrieve_context | matched=%d | top=%s",
        len(incidents),
        incidents[0]["id"] if incidents else "none",
    )
    return {"similar_incidents": incidents}


async def analyze_issue(state: AnalysisState) -> AnalysisState:
    incidents = state.get("similar_incidents", [])
    context_parts = []
    for inc in incidents:
        context_parts.append(
            f"- [{inc['id']}] {inc['log']}\n"
            f"  Root Cause: {inc['root_cause']}\n"
            f"  Fix: {inc['fix']}"
        )
    context_block = "\n".join(context_parts) if context_parts else "No similar incidents found."

    prompt = (
        f"SIMILAR PAST INCIDENTS:\n{context_block}\n\n"
        f"NEW LOG TO ANALYZE:\n{state['log']}\n\n"
        f"Provide a technical explanation and list possible causes.\n"
        f'Respond ONLY with JSON: {{"explanation": "...", "possible_causes": ["...", "..."]}}'
    )

    system = "You are a senior DevOps engineer. Be concise and technical."
    raw = await llm_service.generate(prompt=prompt, system_prompt=system)

    try:
        parsed = _extract_json(raw)
    except (ValueError, json.JSONDecodeError):
        parsed = {"explanation": raw.strip(), "possible_causes": []}

    logger.info("analyze_issue | explanation_len=%d", len(parsed.get("explanation", "")))
    return {
        "explanation": parsed.get("explanation", ""),
        "possible_causes": parsed.get("possible_causes", []),
    }


async def decide_severity(state: AnalysisState) -> AnalysisState:
    incidents = state.get("similar_incidents", [])
    incident_severities = [inc.get("severity", "unknown") for inc in incidents]

    prompt = (
        f"Log: {state['log']}\n"
        f"Category: {state.get('category', 'unknown')}\n"
        f"Analysis: {state.get('explanation', '')}\n"
        f"Similar incident severities: {incident_severities}\n\n"
        f"Determine the severity of this issue.\n"
        f'Respond ONLY with JSON: {{"severity": "low|medium|high", "root_cause": "one sentence root cause"}}'
    )

    raw = await llm_service.generate(prompt=prompt)

    try:
        parsed = _extract_json(raw)
    except (ValueError, json.JSONDecodeError):
        parsed = {"severity": "medium", "root_cause": "Unable to determine"}

    severity = parsed.get("severity", "medium")
    if severity not in ("low", "medium", "high"):
        severity = "medium"

    logger.info("decide_severity | severity=%s", severity)
    return {
        "severity": severity,
        "root_cause": parsed.get("root_cause", "Unable to determine"),
    }


async def suggest_action(state: AnalysisState) -> AnalysisState:
    incidents = state.get("similar_incidents", [])
    known_fixes = [inc.get("fix", "") for inc in incidents if inc.get("fix")]

    prompt = (
        f"Log: {state['log']}\n"
        f"Category: {state.get('category', 'unknown')}\n"
        f"Root Cause: {state.get('root_cause', 'unknown')}\n"
        f"Severity: {state.get('severity', 'unknown')}\n"
        f"Known fixes from similar incidents:\n"
        + "\n".join(f"- {fix}" for fix in known_fixes)
        + "\n\nProvide a specific fix and a recommended immediate action.\n"
        f'Respond ONLY with JSON: {{"suggested_fix": "...", "action": "..."}}'
    )

    raw = await llm_service.generate(prompt=prompt)

    try:
        parsed = _extract_json(raw)
    except (ValueError, json.JSONDecodeError):
        parsed = {"suggested_fix": raw.strip(), "action": "Investigate manually"}

    logger.info("suggest_action | fix_len=%d", len(parsed.get("suggested_fix", "")))
    return {
        "suggested_fix": parsed.get("suggested_fix", ""),
        "action": parsed.get("action", "Investigate manually"),
    }
