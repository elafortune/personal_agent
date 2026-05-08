# graph/tool_executor.py
from langchain_core.messages import ToolMessage

from core.state import AgentState, ToolResult
from tools.registry import get_tool


def tool_executor_node(state: AgentState) -> dict:
    """
    Nœud LangGraph qui exécute tous les tool_calls en attente.

    Pour chaque ToolCall dans state["pending_tool_calls"] :
        1. Résoudre l'outil via get_tool(tool_name)
        2. Appeler tool.invoke(tool_input)
        3. Capturer le résultat ou l'exception dans un ToolResult
        4. Créer un ToolMessage LangChain pour que le LLM puisse
           lire le résultat lors de la prochaine itération

    Vide pending_tool_calls après exécution.

    Args:
        state: État courant (lu : pending_tool_calls).

    Returns:
        dict partiel : tool_results (accumulés), messages (ToolMessages),
        pending_tool_calls vidé.
    """
    results: list[ToolResult] = []
    tool_messages: list[ToolMessage] = []

    for tool_call in state["pending_tool_calls"]:
        try:
            tool = get_tool(tool_call["tool_name"])
            output = tool.invoke(tool_call["tool_input"])
            results.append(ToolResult(
                call_id=tool_call["call_id"],
                output=output,
                success=True,
                error=None,
            ))
            tool_messages.append(ToolMessage(
                content=str(output),
                tool_call_id=tool_call["call_id"],
            ))
        except Exception as e:
            error_msg = f"{type(e).__name__}: {e}"
            results.append(ToolResult(
                call_id=tool_call["call_id"],
                output="",
                success=False,
                error=error_msg,
            ))
            tool_messages.append(ToolMessage(
                content=f"Erreur : {error_msg}",
                tool_call_id=tool_call["call_id"],
            ))

    return {
        "tool_results": results,
        "messages": tool_messages,
        "pending_tool_calls": [],
    }


def route_after_tool_executor(state: AgentState) -> str:
    """
    Conditional edge après tool_executor_node.

    Retourne vers l'agent actif pour qu'il traite les résultats
    des outils lors de la prochaine itération ReAct.

    Args:
        state: État courant (lu : active_agent).

    Returns:
        Nom de l'agent actif : "flashcard_agent", "arxiv_agent"
        ou "calendar_agent".
    """
    return state["active_agent"]
