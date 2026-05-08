# graph/builder.py
from langgraph.graph import StateGraph, END

from core.state import AgentState
from graph.supervisor import supervisor_node, route_after_supervisor
from graph.tool_executor import tool_executor_node, route_after_tool_executor
from graph.synthesizer import synthesizer_node
from agents.flashcard_agent import flashcard_agent_node, should_continue_flashcard
from agents.arxiv_agent import arxiv_agent_node, should_continue_arxiv
from agents.calendar_agent import calendar_agent_node, should_continue_calendar


def build_graph():
    """
    Assemble et compile le graphe LangGraph complet.

    Topologie :
        supervisor
            ├─→ flashcard_agent ─→ tool_executor ─┐
            ├─→ arxiv_agent     ─→ tool_executor ─┼─→ (agent actif)
            ├─→ calendar_agent  ─→ tool_executor ─┘
            └─→ synthesizer (intent unknown / rag_only)
        chaque agent ─→ synthesizer (réponse directe ou circuit breaker)
        synthesizer ─→ END

    Returns:
        CompiledGraph prêt à être appelé avec .invoke() ou .ainvoke().
    """
    graph = StateGraph(AgentState)

    # ── Nœuds ────────────────────────────────────────────────────────────
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("flashcard_agent", flashcard_agent_node)
    graph.add_node("arxiv_agent", arxiv_agent_node)
    graph.add_node("calendar_agent", calendar_agent_node)
    graph.add_node("tool_executor", tool_executor_node)
    graph.add_node("synthesizer", synthesizer_node)

    # ── Point d'entrée ───────────────────────────────────────────────────
    graph.set_entry_point("supervisor")

    # ── Supervisor → agent ou synthesizer ────────────────────────────────
    graph.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "flashcard_agent": "flashcard_agent",
            "arxiv_agent":     "arxiv_agent",
            "calendar_agent":  "calendar_agent",
            "synthesizer":     "synthesizer",
        },
    )

    # ── Agents → tool_executor ou synthesizer ────────────────────────────
    graph.add_conditional_edges(
        "flashcard_agent",
        should_continue_flashcard,
        {"tool_executor": "tool_executor", "synthesizer": "synthesizer"},
    )
    graph.add_conditional_edges(
        "arxiv_agent",
        should_continue_arxiv,
        {"tool_executor": "tool_executor", "synthesizer": "synthesizer"},
    )
    graph.add_conditional_edges(
        "calendar_agent",
        should_continue_calendar,
        {"tool_executor": "tool_executor", "synthesizer": "synthesizer"},
    )

    # ── tool_executor → agent actif (retour de boucle ReAct) ─────────────
    graph.add_conditional_edges(
        "tool_executor",
        route_after_tool_executor,
        {
            "flashcard_agent": "flashcard_agent",
            "arxiv_agent":     "arxiv_agent",
            "calendar_agent":  "calendar_agent",
        },
    )

    # ── synthesizer → END ────────────────────────────────────────────────
    graph.add_edge("synthesizer", END)

    return graph.compile()
