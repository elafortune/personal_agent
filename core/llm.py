# core/llm.py
from typing import Optional
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel

from core.config import get_settings, LLMConfig


_llm: BaseChatModel | None = None


def build_llm(config: Optional[LLMConfig] = None) -> BaseChatModel:
    """
    Instancie le LLM Qwen selon le provider configuré (Ollama ou vLLM).

    Ollama → utilise langchain_ollama.ChatOllama
    vLLM   → utilise langchain_openai.ChatOpenAI avec base_url pointant
             vers le serveur vLLM (compatible API OpenAI)

    Args:
        config: LLMConfig à utiliser. Si None, lit depuis get_settings().

    Returns:
        Instance BaseChatModel prête à être appelée avec .invoke() ou .stream().

    Raises:
        ValueError: Si config.provider est différent de "ollama" ou "vllm".
        ConnectionError: Si le serveur LLM n'est pas joignable au démarrage.
    """
    if config is None:
        config = get_settings().llm

    if config.provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        api_key = get_settings().gemini.api_key
        if not api_key:
            raise ValueError("GEMINI_API_KEY non configuré dans .env")
        return ChatGoogleGenerativeAI(
            model=config.model_name,
            google_api_key=api_key,
            temperature=config.temperature,
        )
    elif config.provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            base_url=config.base_url,
            model=config.model_name,
            temperature=config.temperature,
            num_predict=config.max_tokens,
        )
    elif config.provider == "vllm":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            base_url=f"{config.base_url}/v1",
            model=config.model_name,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout,
            api_key="not-needed",
        )
    else:
        raise ValueError(
            f"Provider inconnu : '{config.provider}'. Valeurs acceptées : 'gemini', 'ollama', 'vllm'."
        )


def build_structured_llm(
    schema: type[BaseModel],
    config: Optional[LLMConfig] = None,
) -> BaseChatModel:
    """
    Retourne un LLM configuré pour produire une sortie JSON conforme à un schéma Pydantic.

    Utilisé par le Supervisor pour retourner SupervisorDecision
    et par les agents pour parser les tool calls de façon fiable.

    Implémentation attendue : llm.with_structured_output(schema)

    Args:
        schema: Classe Pydantic définissant la structure de sortie attendue.
        config: LLMConfig optionnel (défaut : get_settings()).

    Returns:
        Runnable LangChain qui retourne directement une instance de `schema`.
    """
    return build_llm(config).with_structured_output(schema)


def build_llm_with_tools(
    tools: list,
    config: Optional[LLMConfig] = None,
) -> BaseChatModel:
    """
    Retourne un LLM avec des outils LangChain liés via bind_tools().

    Utilisé par les nœuds agents (flashcard, arxiv, calendar) pour
    que le LLM puisse générer des tool calls structurés dans ses réponses.

    Args:
        tools:  Liste de fonctions décorées avec @tool (LangChain).
        config: LLMConfig optionnel (défaut : get_settings()).

    Returns:
        Runnable LangChain qui inclut les définitions des tools dans
        chaque appel et retourne des AIMessage avec tool_calls si besoin.
    """
    return build_llm(config).bind_tools(tools)


def check_llm_connection(config: Optional[LLMConfig] = None) -> bool:
    """
    Vérifie que le serveur LLM répond avant de démarrer l'application.

    Envoie un message court et vérifie qu'une réponse arrive dans le
    délai imparti. Appelé dans le lifespan FastAPI pour un fail-fast
    au démarrage.

    Args:
        config: LLMConfig optionnel (défaut : get_settings()).

    Returns:
        True si le LLM répond, False sinon (ne lève pas d'exception).
    """
    try:
        llm = build_llm(config)
        llm.invoke("ping")
        return True
    except Exception:
        return False


def extract_text(content) -> str:
    """Extrait le texte d'un AIMessage.content qui peut être string ou liste (Gemini thinking)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
            if isinstance(part, dict) and part.get("type") != "thinking"
        )
    return str(content)


def get_llm() -> BaseChatModel:
    """
    Retourne l'instance singleton du LLM de base (sans tools ni schema).

    Même pattern singleton que get_settings() : instancié une fois,
    réutilisé par tous les modules qui importent ce fichier.

    Returns:
        Instance BaseChatModel mise en cache.
    """
    global _llm
    if _llm is None:
        _llm = build_llm()
    return _llm
