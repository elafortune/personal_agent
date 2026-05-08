# rag/vectordb.py
from typing import Optional
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from core.config import get_settings, VectorDBConfig
from core.state import RetrievedChunk
from rag.embedder import get_embedder


# Cache par collection : {"arxiv_papers": <VectorStore>, "user_notes": <VectorStore>}
_stores: dict[str, VectorStore] = {}


def build_vectorstore(
    collection_name: str,
    config: Optional[VectorDBConfig] = None,
) -> VectorStore:
    """
    Instancie un VectorStore connecté à ChromaDB ou Qdrant.

    ChromaDB → langchain_chroma.Chroma avec chromadb.HttpClient
    Qdrant   → langchain_qdrant.Qdrant avec qdrant_client.QdrantClient

    Les deux utilisent get_embedder() comme fonction d'embedding.

    Args:
        collection_name: Nom de la collection à utiliser
                         (ex: config.collection_papers ou config.collection_notes).
        config: VectorDBConfig optionnel (défaut : get_settings().vectordb).

    Returns:
        Instance VectorStore prête à indexer et rechercher.

    Raises:
        ValueError: Si config.provider est différent de "chroma" ou "qdrant".
    """
    if config is None:
        config = get_settings().vectordb

    if config.provider == "chroma":
        import chromadb
        from langchain_chroma import Chroma

        client = chromadb.HttpClient(host=config.host, port=config.port)
        return Chroma(
            client=client,
            collection_name=collection_name,
            embedding_function=get_embedder(),
        )
    elif config.provider == "qdrant":
        from qdrant_client import QdrantClient
        from langchain_qdrant import Qdrant

        client = QdrantClient(host=config.host, port=config.port)
        return Qdrant(
            client=client,
            collection_name=collection_name,
            embeddings=get_embedder(),
        )
    else:
        raise ValueError(
            f"Provider inconnu : '{config.provider}'. Valeurs acceptées : 'chroma', 'qdrant'."
        )


def get_vectorstore(
    collection_name: str,
    config: Optional[VectorDBConfig] = None,
) -> VectorStore:
    """
    Retourne le VectorStore singleton pour une collection donnée.

    Pattern identique à get_llm() mais par collection :
    le cache _stores évite de recréer la connexion à chaque appel.

    Args:
        collection_name: Clé du cache (ex: "arxiv_papers", "user_notes").
        config: VectorDBConfig optionnel (défaut : get_settings().vectordb).

    Returns:
        Instance VectorStore mise en cache pour cette collection.
    """
    if collection_name not in _stores:
        _stores[collection_name] = build_vectorstore(collection_name, config)
    return _stores[collection_name]


def index_documents(
    documents: list[Document],
    collection_name: str,
    config: Optional[VectorDBConfig] = None,
) -> None:
    """
    Indexe une liste de Documents LangChain dans le VectorStore.

    Appelle vectorstore.add_documents(documents) qui gère en interne
    l'embedding de chaque chunk et son insertion dans la base.

    Args:
        documents      : Chunks produits par load_and_chunk().
        collection_name: Collection cible (papers ou notes).
        config         : VectorDBConfig optionnel.
    """
    get_vectorstore(collection_name, config).add_documents(documents)


def search(
    query: str,
    collection_name: str,
    top_k: Optional[int] = None,
    score_threshold: Optional[float] = None,
    config: Optional[VectorDBConfig] = None,
) -> list[RetrievedChunk]:
    """
    Effectue une recherche sémantique et retourne les chunks les plus proches.

    Utilise similarity_search_with_score() du VectorStore pour obtenir
    le score de similarité cosinus en plus du contenu.

    Convertit chaque résultat (Document, score) en RetrievedChunk TypedDict :
        {
            "content" : doc.page_content,
            "source"  : doc.metadata.get("source", ""),
            "score"   : float(score),
            "metadata": doc.metadata,
        }

    Filtre les résultats dont le score est inférieur à score_threshold,
    et tronque à top_k résultats.

    Args:
        query           : Requête texte de l'utilisateur.
        collection_name : Collection à interroger.
        top_k           : Nombre max de chunks retournés
                          (défaut : config.rag_top_k depuis AgentConfig).
        score_threshold : Score minimum pour inclure un chunk
                          (défaut : config.rag_score_threshold depuis AgentConfig).
        config          : VectorDBConfig optionnel.

    Returns:
        Liste de RetrievedChunk triés par score décroissant.
    """
    agent_config = get_settings().agent

    if top_k is None:
        top_k = agent_config.rag_top_k
    if score_threshold is None:
        score_threshold = agent_config.rag_score_threshold

    results = get_vectorstore(collection_name, config).similarity_search_with_score(
        query, k=top_k
    )

    chunks: list[RetrievedChunk] = [
        {
            "content": doc.page_content,
            "source": doc.metadata.get("source", ""),
            "score": float(score),
            "metadata": doc.metadata,
        }
        for doc, score in results
        if float(score) >= score_threshold
    ]

    return sorted(chunks, key=lambda c: c["score"], reverse=True)
