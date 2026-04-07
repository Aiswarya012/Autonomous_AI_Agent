import logging

from langgraph.graph import StateGraph

from src.models.state import AnalysisState
from src.services.graph_nodes import (
    analyze_issue,
    classify_log,
    decide_severity,
    retrieve_context,
    suggest_action,
)


logger = logging.getLogger(__name__)


def build_analysis_graph() -> StateGraph:
    graph = StateGraph(AnalysisState)

    graph.add_node("classify_log", classify_log)
    graph.add_node("retrieve_context", retrieve_context)
    graph.add_node("analyze_issue", analyze_issue)
    graph.add_node("decide_severity", decide_severity)
    graph.add_node("suggest_action", suggest_action)

    graph.set_entry_point("classify_log")
    graph.add_edge("classify_log", "retrieve_context")
    graph.add_edge("retrieve_context", "analyze_issue")
    graph.add_edge("analyze_issue", "decide_severity")
    graph.add_edge("decide_severity", "suggest_action")
    graph.set_finish_point("suggest_action")

    return graph


analysis_workflow = build_analysis_graph().compile()
