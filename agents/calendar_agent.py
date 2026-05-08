# agents/calendar_agent.py
from langchain_core.messages import SystemMessage, AIMessage

from core.state import AgentState, ToolCall, is_circuit_breaker_triggered
from core.config import load_prompt
from core.llm import build_llm_with_tools, extract_text
from tools.registry import get_tools_for_agent


def calendar_agent_node(state: AgentState) -> dict:
    """
    Nœud ReAct pour la gestion du Google Calendar.

    Même cycle Reason → Act que les autres agents :
        1. Charger le system prompt depuis prompts/calendar_agent.md
        2. Invoquer build_llm_with_tools(get_tools_for_agent("calendar_agent"))
        3. Extraire les tool_calls ou produire final_response
        4. Incrémenter iterations

    Args:
        state: État courant (lu : messages, iterations).

    Returns:
        dict partiel avec : messages, pending_tool_calls, iterations,
        et éventuellement final_response.
    """
    system_prompt = load_prompt("calendar_agent")
    tools = get_tools_for_agent("calendar_agent")
    llm = build_llm_with_tools(tools)

    messages = [SystemMessage(content=system_prompt)] + state["messages"]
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


def should_continue_calendar(state: AgentState) -> str:
    """
    Conditional edge après calendar_agent_node.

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
