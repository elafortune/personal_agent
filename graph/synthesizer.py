# graph/synthesizer.py
from langchain_core.messages import SystemMessage, HumanMessage

from core.state import AgentState
from core.config import load_prompt
from core.llm import get_llm, extract_text


def synthesizer_node(state: AgentState) -> dict:
    """
    Nœud final du graphe : produit la réponse utilisateur.

    Si final_response est déjà remplie par un agent (réponse directe
    sans outil), ce nœud ne fait rien et laisse passer.

    Sinon, génère une réponse synthétisée à partir :
        - de la requête utilisateur (state["user_input"])
        - des résultats d'outils accumulés (state["tool_results"])
        - des chunks RAG récupérés (state["retrieved_chunks"])

    Utilise le system prompt prompts/synthesizer.md et get_llm()
    (LLM de base sans tools ni schema).

    Args:
        state: État courant.

    Returns:
        dict partiel : {"final_response": <réponse finale>}
        ou {} si final_response était déjà remplie.
    """
    if state.get("final_response"):
        return {}

    llm = get_llm()
    system_prompt = load_prompt("synthesizer")

    context_parts = []

    if state["retrieved_chunks"]:
        context_parts.append(
            "Contexte des documents :\n" + "\n---\n".join(
                c["content"] for c in state["retrieved_chunks"]
            )
        )

    if state["tool_results"]:
        successful = [r for r in state["tool_results"] if r["success"]]
        if successful:
            context_parts.append(
                "Résultats des outils :\n" + "\n\n".join(
                    str(r["output"]) for r in successful
                )
            )

    context = "\n\n".join(context_parts)
    human_content = f"Requête : {state['user_input']}"
    if context:
        human_content += f"\n\n{context}"

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_content),
    ])

    return {"final_response": extract_text(response.content)}
