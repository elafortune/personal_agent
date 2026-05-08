# tools/rag_tools.py
import json
from pathlib import Path
from typing import Optional
from langchain_core.tools import tool

from core.config import get_settings


# ─────────────────────────────────────────────
# Outils LangChain (@tool)
# ─────────────────────────────────────────────

@tool
def search_notes(query: str, top_k: Optional[int] = None) -> str:
    """
    Recherche sémantique dans les notes personnelles indexées.

    Interroge la collection VectorDBConfig.collection_notes via
    rag.vectordb.search() et retourne les chunks les plus proches.

    Args:
        query : Requête texte de l'utilisateur.
        top_k : Nombre max de chunks retournés
                (défaut : AgentConfig.rag_top_k).

    Returns:
        Chaîne JSON représentant une liste de dicts :
        [{"content": "...", "source": "...", "score": 0.87, "metadata": {...}}, ...]
    """
    from rag.vectordb import search

    collection = get_settings().vectordb.collection_notes
    chunks = search(query=query, collection_name=collection, top_k=top_k)
    return json.dumps(chunks, ensure_ascii=False, indent=2)


@tool
def search_papers(query: str, top_k: Optional[int] = None) -> str:
    """
    Recherche sémantique dans les articles ArXiv indexés.

    Interroge la collection VectorDBConfig.collection_papers via
    rag.vectordb.search() et retourne les chunks les plus proches.

    Args:
        query : Requête texte de l'utilisateur.
        top_k : Nombre max de chunks retournés
                (défaut : AgentConfig.rag_top_k).

    Returns:
        Chaîne JSON représentant une liste de dicts :
        [{"content": "...", "source": "...", "score": 0.87, "metadata": {...}}, ...]
    """
    from rag.vectordb import search

    collection = get_settings().vectordb.collection_papers
    chunks = search(query=query, collection_name=collection, top_k=top_k)
    return json.dumps(chunks, ensure_ascii=False, indent=2)


@tool
def index_note(file_path: str) -> str:
    """
    Indexe un fichier Markdown ou PDF dans la collection des notes personnelles.

    Étapes :
        1. Convertir file_path en Path et vérifier son existence
        2. Appeler load_and_chunk(path) (rag/chunker.py)
        3. Appeler index_documents(docs, collection_notes) (rag/vectordb.py)

    Args:
        file_path: Chemin absolu ou relatif vers le fichier .md ou .pdf.

    Returns:
        Message de confirmation avec le nombre de chunks indexés.
        Ex: "Fichier 'notes.md' indexé : 15 chunks dans 'user_notes'."

    Raises:
        FileNotFoundError: Si le fichier n'existe pas.
        ValueError       : Si l'extension n'est pas supportée.
    """
    from rag.chunker import load_and_chunk
    from rag.vectordb import index_documents

    path = Path(file_path)
    collection = get_settings().vectordb.collection_notes
    docs = load_and_chunk(path)
    index_documents(docs, collection)
    return f"Fichier '{path.name}' indexé : {len(docs)} chunks dans '{collection}'."


# ─────────────────────────────────────────────
# Liste exportée pour bind_tools()
# ─────────────────────────────────────────────

RAG_TOOLS = [search_notes, search_papers, index_note]
