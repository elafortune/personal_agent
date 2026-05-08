# agents/flashcard_agent.py
from langchain_core.messages import SystemMessage, AIMessage

from core.state import AgentState, ToolCall, is_circuit_breaker_triggered
from core.config import load_prompt
from core.llm import build_llm_with_tools, extract_text
from tools.registry import get_tools_for_agent


def flashcard_agent_node(state: AgentState) -> dict:
    """
    Nœud ReAct pour la génération de flashcards.

    Implémente une itération du cycle Reason → Act :
        1. Construire le contexte : system prompt + historique messages
           + chunks RAG récupérés (state["retrieved_chunks"])
        2. Appeler build_llm_with_tools(get_tools_for_agent("flashcard_agent"))
        3. Invoquer le LLM avec les messages
        4. Si la réponse contient des tool_calls → extraire les ToolCall
           et les mettre dans pending_tool_calls
        5. Sinon → mettre le contenu dans final_response
        6. Incrémenter iterations

    Le system prompt est chargé depuis prompts/flashcard_agent.md.

    Args:
        state: État courant (lu : messages, retrieved_chunks, iterations).

    Returns:
        dict partiel avec : messages, pending_tool_calls, iterations,
        et éventuellement final_response.
    """
    system_prompt = load_prompt("flashcard_agent")
    tools = get_tools_for_agent("flashcard_agent")
    llm = build_llm_with_tools(tools)

    rag_context = ""
    if state["retrieved_chunks"]:
        rag_context = "\n\nContexte des notes :\n" + "\n---\n".join(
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


def should_continue_flashcard(state: AgentState) -> str:
    """
    Conditional edge après flashcard_agent_node.

    Détermine si le cycle ReAct doit continuer :
        - "tool_executor"  : si pending_tool_calls n'est pas vide
        - "synthesizer"    : si final_response est remplie
        - "synthesizer"    : si le circuit breaker est déclenché
                             (is_circuit_breaker_triggered)

    Args:
        state: État courant.

    Returns:
        Nom du prochain nœud : "tool_executor" ou "synthesizer".
    """
    if is_circuit_breaker_triggered(state):
        return "synthesizer"
    if state["pending_tool_calls"]:
        return "tool_executor"
    return "synthesizer"
