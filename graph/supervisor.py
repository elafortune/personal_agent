# graph/supervisor.py
from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage

from core.state import AgentState
from core.config import get_settings, load_prompt


# ─────────────────────────────────────────────
# Schéma de sortie structurée du Supervisor
# ─────────────────────────────────────────────

class SupervisorDecision(BaseModel):
    """
    Décision de routage retournée par le Supervisor via structured output.

    Champs :
        intent      : Intention détectée dans la requête utilisateur.
        active_agent: Nœud agent à activer en conséquence.
        confidence  : Score de confiance entre 0.0 et 1.0.
        reasoning   : Explication courte de la décision (pour le debug).
    """
    intent: Literal["flashcard", "arxiv", "calendar", "rag_only", "unknown"] = Field(
        description="Intention principale de la requête"
    )
    active_agent: Literal["flashcard_agent", "arxiv_agent", "calendar_agent", "none"] = Field(
        description="Agent à activer pour traiter la requête"
    )
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="Score de confiance de la classification"
    )
    reasoning: str = Field(
        description="Explication courte de la décision de routage"
    )


# ─────────────────────────────────────────────
# Nœud LangGraph
# ─────────────────────────────────────────────

def supervisor_node(state: AgentState) -> dict:
    """
    Nœud LangGraph qui classifie la requête et décide du routage.

    Appelé en premier dans le graphe. Lit state["user_input"],
    construit un prompt à partir de prompts/supervisor.md,
    et utilise build_structured_llm(SupervisorDecision) pour obtenir
    une décision de routage typée.

    Si la confidence est inférieure à AgentConfig.supervisor_confidence_threshold,
    force intent="unknown" et active_agent="none".

    Retourne un delta de state avec :
        intent, active_agent, confidence mis à jour.

    Args:
        state: État courant du graphe (lu : user_input).

    Returns:
        dict partiel : {"intent": ..., "active_agent": ..., "confidence": ...}
    """
    from core.llm import build_structured_llm

    llm = build_structured_llm(SupervisorDecision)
    system_prompt = load_prompt("supervisor")

    decision: SupervisorDecision = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["user_input"]),
    ])

    threshold = get_settings().agent.supervisor_confidence_threshold
    if decision.confidence < threshold:
        decision.intent = "unknown"
        decision.active_agent = "none"

    return {
        "intent": decision.intent,
        "active_agent": decision.active_agent,
        "confidence": decision.confidence,
    }


def route_after_supervisor(
    state: AgentState,
) -> Literal["flashcard_agent", "arxiv_agent", "calendar_agent", "synthesizer"]:
    """
    Conditional edge appelée après supervisor_node.

    Lit state["active_agent"] et retourne le nom du nœud suivant.
    Si active_agent == "none" (intent unknown), route vers "synthesizer"
    qui produira une réponse de fallback.

    Args:
        state: État courant (lu : active_agent).

    Returns:
        Nom du prochain nœud LangGraph.
    """
    agent = state["active_agent"]
    if agent == "none":
        return "synthesizer"
    return agent
