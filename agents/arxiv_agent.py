# agents/arxiv_agent.py
from langchain_core.messages import SystemMessage, AIMessage

from core.state import AgentState, ToolCall, is_circuit_breaker_triggered
from core.config import load_prompt
from core.llm import build_llm_with_tools, extract_text
from tools.registry import get_tools_for_agent


def arxiv_agent_node(state: AgentState) -> dict:
    """
    Nœud ReAct pour la recherche et le résumé d'articles ArXiv.

    Même cycle Reason → Act que flashcard_agent_node :
        1. Charger le system prompt depuis prompts/arxiv_agent.md
        2. Injecter les chunks RAG dans le contexte si disponibles
        3. Invoquer build_llm_with_tools(get_tools_for_agent("arxiv_agent"))
        4. Extraire les tool_calls ou produire final_response
        5. Incrémenter iterations

    Args:
        state: État courant (lu : messages, retrieved_chunks, iterations).

    Returns:
        dict partiel avec : messages, pending_tool_calls, iterations,
        et éventuellement final_response.
    """
    system_prompt = load_prompt("arxiv_agent")
    tools = get_tools_for_agent("arxiv_agent")
    llm = build_llm_with_tools(tools)

    rag_context = ""
    if state["retrieved_chunks"]:
        rag_context = "\n\nArticles déjà indexés (extraits) :\n" + "\n---\n".join(
            c["content"] for c in state["retrieved_chunks"]
        )

    messages = [SystemMessage(content=system_prompt + rag_context)] + state["messages"]
    response: AIMessage = llm.invoke(messages)

    if response.tool_calls:
        pending = [
            ToolCall(
                tool_name=tc["name"],
                tool_input=tc["args"],
                call_id=tc["id"],
            )
            for tc in response.tool_calls
        ]
        return {
            "messages": [response],
            "pending_tool_calls": pending,
            "iterations": state["iterations"] + 1,
        }

    return {
        "messages": [response],
        "pending_tool_calls": [],
        "final_response": extract_text(response.content),
        "iterations": state["iterations"] + 1,
    }


def should_continue_arxiv(state: AgentState) -> str:
    """
    Conditional edge après arxiv_agent_node.

    Args:
        state: État courant.

    Returns:
        "tool_executor" ou "synthesizer".
    """
    if is_circuit_breaker_triggered(state):
        return "synthesizer"
    if state["pending_tool_calls"]:
        return "tool_executor"
    return "synthesizer"
