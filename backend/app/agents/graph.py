from typing import Literal
from langgraph.graph import StateGraph, END
from app.agents.state import InvestigationState
from app.agents.nodes import InvestigationNodes
from app.repositories.interfaces import IRepositoryContainer


def build_investigation_graph(repo: IRepositoryContainer):
    nodes = InvestigationNodes(repo)
    workflow = StateGraph(InvestigationState)

    # 1. Register explicit nodes
    workflow.add_node("load_incident", nodes.node_load_incident)
    workflow.add_node("collect_telemetry", nodes.node_collect_telemetry)
    workflow.add_node("correlate_alerts", nodes.node_correlate_alerts)
    workflow.add_node("retrieve_historical", nodes.node_retrieve_historical)
    workflow.add_node("skip_historical", nodes.node_skip_historical)
    workflow.add_node("execute_diagnostics", nodes.node_execute_diagnostics)
    workflow.add_node("skip_diagnostics", nodes.node_skip_diagnostics)
    workflow.add_node("generate_hypotheses", nodes.node_generate_hypotheses)
    workflow.add_node("validate_hypotheses", nodes.node_validate_hypotheses)
    workflow.add_node("calculate_risk", nodes.node_calculate_risk)
    workflow.add_node("validate_report", nodes.node_validate_report)
    workflow.add_node("persist_report", nodes.node_persist_report)
    workflow.add_node("mark_completed", nodes.node_mark_completed)

    # 2. Set entry point
    workflow.set_entry_point("load_incident")

    # Conditional check after loading
    def check_load_success(state: InvestigationState) -> Literal["collect_telemetry", "end"]:
        if state.get("status") == "failed" or not state.get("incident"):
            return "end"
        return "collect_telemetry"

    workflow.add_conditional_edges(
        "load_incident",
        check_load_success,
        {"collect_telemetry": "collect_telemetry", "end": END}
    )

    workflow.add_edge("collect_telemetry", "correlate_alerts")

    # Conditional edge: historical retrieval enabled?
    def route_historical(state: InvestigationState) -> Literal["retrieve_historical", "skip_historical"]:
        options = state.get("options", {})
        if options.get("include_historical", True):
            return "retrieve_historical"
        return "skip_historical"

    # Conditional edge: diagnostics enabled?
    def route_diagnostics(state: InvestigationState) -> Literal["execute_diagnostics", "skip_diagnostics"]:
        options = state.get("options", {})
        if options.get("include_diagnostics", True):
            return "execute_diagnostics"
        return "skip_diagnostics"

    workflow.add_conditional_edges(
        "correlate_alerts",
        route_historical,
        {
            "retrieve_historical": "retrieve_historical",
            "skip_historical": "skip_historical"
        }
    )

    workflow.add_conditional_edges(
        "retrieve_historical",
        route_diagnostics,
        {
            "execute_diagnostics": "execute_diagnostics",
            "skip_diagnostics": "skip_diagnostics"
        }
    )

    workflow.add_conditional_edges(
        "skip_historical",
        route_diagnostics,
        {
            "execute_diagnostics": "execute_diagnostics",
            "skip_diagnostics": "skip_diagnostics"
        }
    )

    workflow.add_edge("execute_diagnostics", "generate_hypotheses")
    workflow.add_edge("skip_diagnostics", "generate_hypotheses")
    workflow.add_edge("generate_hypotheses", "validate_hypotheses")
    workflow.add_edge("validate_hypotheses", "calculate_risk")
    workflow.add_edge("calculate_risk", "validate_report")
    workflow.add_edge("validate_report", "persist_report")

    # Conditional edge: Persistence succeeded?
    def check_persistence(state: InvestigationState) -> Literal["mark_completed", "end"]:
        if state.get("is_persisted", False):
            return "mark_completed"
        return "end"

    workflow.add_conditional_edges(
        "persist_report",
        check_persistence,
        {"mark_completed": "mark_completed", "end": END}
    )

    workflow.add_edge("mark_completed", END)

    return workflow.compile()
