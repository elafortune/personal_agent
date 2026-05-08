# tools/arxiv_tools.py
import json
import tempfile
from pathlib import Path
from typing import Optional
from langchain_core.tools import tool

from core.config import get_settings


# ─────────────────────────────────────────────
# Outils LangChain (@tool)
# ─────────────────────────────────────────────

@tool
def search_arxiv(query: str, max_results: Optional[int] = None) -> str:
    """
    Recherche des articles sur ArXiv et retourne leurs métadonnées.

    Utilise la bibliothèque arxiv (pip install arxiv) :
        import arxiv
        client = arxiv.Client()
        search = arxiv.Search(query=query, max_results=max_results)

    Chaque résultat est converti en dict :
        {
            "arxiv_id" : result.get_short_id(),   # ex: "2301.07041"
            "title"    : result.title,
            "authors"  : [a.name for a in result.authors],
            "abstract" : result.summary,
            "published": result.published.strftime("%Y-%m-%d"),
            "pdf_url"  : result.pdf_url,
        }

    Args:
        query      : Requête de recherche (ex: "vision transformer image classification").
        max_results: Nombre max de résultats
                     (défaut : AgentConfig.arxiv_max_results).

    Returns:
        Chaîne JSON représentant une liste de dicts de métadonnées.
    """
    import arxiv

    if max_results is None:
        max_results = get_settings().agent.arxiv_max_results

    client = arxiv.Client()
    search = arxiv.Search(query=query, max_results=max_results)

    papers = [
        {
            "arxiv_id": result.get_short_id(),
            "title": result.title,
            "authors": [a.name for a in result.authors],
            "abstract": result.summary,
            "published": result.published.strftime("%Y-%m-%d"),
            "pdf_url": result.pdf_url,
        }
        for result in client.results(search)
    ]

    return json.dumps(papers, ensure_ascii=False, indent=2)


@tool
def fetch_paper_abstract(arxiv_id: str) -> str:
    """
    Récupère les métadonnées complètes d'un article par son identifiant ArXiv.

    Utilise arxiv.Search(id_list=[arxiv_id]) pour cibler un article précis.
    Retourne le même format dict que search_arxiv(), mais pour un seul article.

    Args:
        arxiv_id: Identifiant ArXiv (ex: "2301.07041" ou "2301.07041v2").

    Returns:
        Chaîne JSON représentant le dict de métadonnées de l'article.

    Raises:
        ValueError: Si aucun article ne correspond à arxiv_id.
    """
    import arxiv

    client = arxiv.Client()
    results = list(client.results(arxiv.Search(id_list=[arxiv_id])))

    if not results:
        raise ValueError(f"Article introuvable : {arxiv_id}")

    result = results[0]
    paper = {
        "arxiv_id": result.get_short_id(),
        "title": result.title,
        "authors": [a.name for a in result.authors],
        "abstract": result.summary,
        "published": result.published.strftime("%Y-%m-%d"),
        "pdf_url": result.pdf_url,
    }

    return json.dumps(paper, ensure_ascii=False, indent=2)


@tool
def index_paper_to_rag(arxiv_id: str) -> str:
    """
    Télécharge le PDF d'un article ArXiv et l'indexe dans le VectorStore.

    Étapes :
        1. Récupérer l'article avec arxiv.Search(id_list=[arxiv_id])
        2. Télécharger le PDF dans un dossier temporaire avec result.download_pdf()
        3. Découper avec chunk_pdf() (rag/chunker.py)
        4. Indexer les chunks avec index_documents() dans la collection
           VectorDBConfig.collection_papers (rag/vectordb.py)
        5. Supprimer le PDF temporaire

    Args:
        arxiv_id: Identifiant ArXiv de l'article à indexer.

    Returns:
        Message de confirmation avec le nombre de chunks indexés.
        Ex: "Article 2301.07041 indexé : 42 chunks dans 'arxiv_papers'."

    Raises:
        ValueError: Si aucun article ne correspond à arxiv_id.
    """
    import arxiv
    from rag.chunker import chunk_pdf
    from rag.vectordb import index_documents

    client = arxiv.Client()
    results = list(client.results(arxiv.Search(id_list=[arxiv_id])))

    if not results:
        raise ValueError(f"Article introuvable : {arxiv_id}")

    result = results[0]
    collection = get_settings().vectordb.collection_papers

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = Path(result.download_pdf(dirpath=tmpdir))
        docs = chunk_pdf(pdf_path)
        index_documents(docs, collection)

    return f"Article {arxiv_id} indexé : {len(docs)} chunks dans '{collection}'."


# ─────────────────────────────────────────────
# Liste exportée pour bind_tools()
# ─────────────────────────────────────────────

ARXIV_TOOLS = [search_arxiv, fetch_paper_abstract, index_paper_to_rag]
