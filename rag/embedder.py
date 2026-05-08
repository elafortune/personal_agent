# rag/embedder.py
from typing import Optional
from langchain_core.embeddings import Embeddings

from core.config import get_settings, VectorDBConfig


_embedder: Embeddings | None = None


def build_embedder(config: Optional[VectorDBConfig] = None) -> Embeddings:
    """
    Instancie le modèle d'embedding Ollama configuré dans VectorDBConfig.

    Utilise langchain_ollama.OllamaEmbeddings avec :
        - base_url  : déduit de la config LLM (même serveur Ollama)
        - model     : config.embedding_model  (ex: "nomic-embed-text")

    Le modèle doit avoir été téléchargé dans Ollama au préalable :
        ollama pull nomic-embed-text

    Args:
        config: VectorDBConfig à utiliser. Si None, lit depuis get_settings().

    Returns:
        Instance Embeddings prête à être passée au VectorStore.
    """
    from langchain_ollama import OllamaEmbeddings

    if config is None:
        config = get_settings().vectordb

    base_url = get_settings().llm.base_url

    return OllamaEmbeddings(
        base_url=base_url,
        model=config.embedding_model,
    )


def get_embedder() -> Embeddings:
    """
    Retourne l'instance singleton de l'embedder.

    Même pattern que get_llm() : instancié une fois au premier appel,
    puis réutilisé par vectordb.py sans re-créer la connexion Ollama.

    Returns:
        Instance Embeddings mise en cache.
    """
    global _embedder
    if _embedder is None:
        _embedder = build_embedder()
    return _embedder
