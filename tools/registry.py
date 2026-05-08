# tools/registry.py
from langchain_core.tools import BaseTool

from tools.flashcard_tools import FLASHCARD_TOOLS
from tools.arxiv_tools import ARXIV_TOOLS
from tools.calendar_tools import CALENDAR_TOOLS
from tools.rag_tools import RAG_TOOLS


# ─────────────────────────────────────────────
# Registre global des outils
# ─────────────────────────────────────────────

ALL_TOOLS: list[BaseTool] = FLASHCARD_TOOLS + ARXIV_TOOLS + CALENDAR_TOOLS + RAG_TOOLS

# Dictionnaire nom → outil pour lookup O(1) dans le ToolExecutor
TOOL_MAP: dict[str, BaseTool] = {tool.name: tool for tool in ALL_TOOLS}


def get_tools_for_agent(agent_name: str) -> list[BaseTool]:
    """
    Retourne la liste des outils assignés à un agent spécifique.

    Mapping attendu :
        "flashcard_agent" → FLASHCARD_TOOLS + RAG_TOOLS
        "arxiv_agent"     → ARXIV_TOOLS + RAG_TOOLS
        "calendar_agent"  → CALENDAR_TOOLS
        autre             → liste vide

    Utilisé dans les nœuds agents pour appeler build_llm_with_tools()
    avec uniquement les outils pertinents pour chaque agent.

    Args:
        agent_name: Identifiant de l'agent
                    (correspond à AgentState["active_agent"]).

    Returns:
        Liste de BaseTool assignés à cet agent.
    """
    mapping: dict[str, list[BaseTool]] = {
        "flashcard_agent": FLASHCARD_TOOLS + RAG_TOOLS,
        "arxiv_agent":     ARXIV_TOOLS + RAG_TOOLS,
        "calendar_agent":  CALENDAR_TOOLS,
    }
    return mapping.get(agent_name, [])


def get_tool(tool_name: str) -> BaseTool:
    """
    Récupère un outil par son nom depuis le registre global.

    Utilisé par le ToolExecutor pour résoudre un tool_name issu
    d'un ToolCall en la fonction exécutable correspondante.

    Args:
        tool_name: Nom de l'outil (attribut .name du @tool décoré).

    Returns:
        Instance BaseTool correspondante.

    Raises:
        KeyError: Si tool_name n'existe pas dans TOOL_MAP.
    """
    return TOOL_MAP[tool_name]
