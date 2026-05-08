# core/state.py
from typing import TypedDict, Annotated, Literal, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage
from core.config import get_settings
import operator


# ─────────────────────────────────────────────
# Types de domaine (structures de données)
# ─────────────────────────────────────────────

class ToolCall(TypedDict):
    """
    Représente une demande d'exécution d'outil émise par un agent.

    Champs :
        tool_name : Nom de la fonction à appeler (doit exister dans le registry).
        tool_input: Dictionnaire des arguments passés à la fonction.
        call_id   : UUID généré par l'agent pour relier l'appel à son résultat.
    """
    tool_name: str
    tool_input: dict
    call_id: str


class ToolResult(TypedDict):
    """
    Résultat retourné par le ToolExecutor après l'exécution d'un outil.

    Champs :
        call_id : Correspond au call_id du ToolCall d'origine.
        output  : Résultat brut (str ou dict sérialisable en JSON).
        success : False si une exception a été levée pendant l'exécution.
        error   : Message d'erreur si success=False, None sinon.
    """
    call_id: str
    output: str | dict
    success: bool
    error: Optional[str]


class RetrievedChunk(TypedDict):
    """
    Fragment de document retourné par une recherche sémantique RAG.

    Champs :
        content  : Texte brut du chunk.
        source   : Identifiant du document d'origine (chemin fichier ou arxiv_id).
        score    : Score de similarité cosinus entre 0.0 et 1.0.
        metadata : Métadonnées arbitraires stockées lors de l'indexation
                   (ex: {"page": 3, "section": "Introduction", "date": "2025-01"}).
    """
    content: str
    source: str
    score: float
    metadata: dict


# ─────────────────────────────────────────────
# État central du graphe LangGraph
# ─────────────────────────────────────────────

class AgentState(TypedDict):
    """
    Mémoire court-terme partagée entre tous les nœuds du graphe.

    LangGraph passe une copie de cet état à chaque nœud.
    Le nœud retourne un dictionnaire partiel (delta) — seules les clés
    présentes dans le delta sont mises à jour dans l'état global.

    Les champs annotés avec Annotated[list, reducer] sont fusionnés
    (append) plutôt que remplacés à chaque mise à jour.
    """

    # ── Entrée utilisateur ────────────────────────────────────────────
    user_input: str
    session_id: str

    # ── Routing (décidé par le Supervisor) ───────────────────────────
    intent: Literal["flashcard", "arxiv", "calendar", "rag_only", "unknown"]
    active_agent: Literal["flashcard_agent", "arxiv_agent", "calendar_agent", "none"]
    confidence: float

    # ── Cycle ReAct ───────────────────────────────────────────────────
    messages: Annotated[list[BaseMessage], add_messages]
    pending_tool_calls: list[ToolCall]
    tool_results: Annotated[list[ToolResult], operator.add]
    iterations: int
    max_iterations: int

    # ── Contexte RAG ──────────────────────────────────────────────────
    retrieved_chunks: list[RetrievedChunk]
    rag_query: Optional[str]

    # ── Artefacts produits ────────────────────────────────────────────
    flashcards: Optional[list[dict]]
    paper_summaries: Optional[list[dict]]
    calendar_events: Optional[list[dict]]

    # ── Sortie finale ─────────────────────────────────────────────────
    final_response: str
    error: Optional[str]


# ─────────────────────────────────────────────
# Fonctions utilitaires sur le State
# ─────────────────────────────────────────────

def create_initial_state(user_input: str, session_id: str) -> AgentState:
    """
    Construit l'état initial du graphe à partir d'une requête utilisateur.

    Appelé dans api/routes.py avant d'invoquer le graphe compilé.
    Initialise toutes les valeurs par défaut pour éviter les KeyError
    dans les nœuds qui lisent l'état sans y avoir écrit.

    Args:
        user_input : Requête brute de l'utilisateur.
        session_id : UUID de session (généré côté API).

    Returns:
        AgentState complet avec toutes les clés initialisées.
    """
    settings = get_settings()
    return {
        "user_input": user_input,
        "session_id": session_id,
        "intent": "unknown",
        "active_agent": "none",
        "confidence": 0.0,
        "messages": [HumanMessage(content=user_input)],
        "pending_tool_calls": [],
        "tool_results": [],
        "iterations": 0,
        "max_iterations": settings.agent.max_iterations,
        "retrieved_chunks": [],
        "rag_query": None,
        "flashcards": None,
        "paper_summaries": None,
        "calendar_events": None,
        "final_response": "",
        "error": None,
    }


def is_circuit_breaker_triggered(state: AgentState) -> bool:
    """
    Vérifie si le nombre de tours ReAct a atteint la limite.

    Utilisée dans la conditional edge `should_use_tools` de chaque agent.

    Args:
        state: État courant du graphe.

    Returns:
        True si state["iterations"] >= state["max_iterations"].
    """
    return state["iterations"] >= state["max_iterations"]


def get_last_tool_result(state: AgentState, call_id: str) -> Optional[ToolResult]:
    """
    Retrouve le résultat d'un tool call spécifique par son identifiant.

    Utilisée par les agents pour lire le résultat d'un outil précis
    parmi l'ensemble des tool_results accumulés dans le state.

    Args:
        state   : État courant du graphe.
        call_id : Identifiant du ToolCall dont on cherche le résultat.

    Returns:
        Le ToolResult correspondant, ou None s'il n'est pas encore disponible.
    """
    return next(
        (r for r in state["tool_results"] if r["call_id"] == call_id),
        None,
    )
