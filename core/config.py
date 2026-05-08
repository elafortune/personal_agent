import os
from typing import Literal
from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env", override=False)

# Fix SSL certs for conda on Windows (override bad conda path)
try:
    import certifi
    _cert = certifi.where()
    os.environ["SSL_CERT_FILE"] = _cert
    os.environ["REQUESTS_CA_BUNDLE"] = _cert
except ImportError:
    pass

class LLMConfig(BaseSettings):
    """
    Paramètres de connexion au LLM Qwen via Ollama ou vLLM.
    Chargés depuis les variables d'environnement (préfixe LLM_).
    """

    provider: Literal["ollama", "vllm", "gemini"] = Field(
        default="gemini",
        description="Backend d'inférence à utiliser"
    )
    base_url: str = Field(
        default="http://localhost:11434",
        description="URL de base de l'API Ollama ou vLLM (ignoré si provider=gemini)"
    )
    model_name: str = Field(
        default="gemini-2.5-flash",
        description="Nom du modèle"
    )
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, gt=0)
    timeout: int = Field(default=120, description="Timeout en secondes")

    class Config:
        env_prefix = "LLM_"


class VectorDBConfig(BaseSettings):
    """
    Paramètres de connexion à ChromaDB ou Qdrant.
    """

    provider: Literal["chroma", "qdrant"] = Field(default="chroma")
    host: str = Field(default="localhost")
    port: int = Field(default=8001)
    collection_papers: str = Field(default="arxiv_papers")
    collection_notes: str = Field(default="user_notes")
    embedding_model: str = Field(
        default="nomic-embed-text",
        description="Modèle d'embedding via Ollama"
    )
    embedding_dim: int = Field(default=768)

    class Config:
        env_prefix = "VECTORDB_"


class AnkiConfig(BaseSettings):
    """
    Chemins et paramètres pour l'export Anki.
    """

    output_dir: Path = Field(
        default=Path("./outputs/anki"),
        description="Dossier de destination des fichiers .apkg"
    )
    default_deck: str = Field(default="Agent IA — Notes")
    default_tags: list[str] = Field(default_factory=lambda: ["agent-ia", "auto"])

    class Config:
        env_prefix = "ANKI_"


class GoogleConfig(BaseSettings):
    """
    Credentials Google Calendar API (OAuth2).
    """

    credentials_path: Path = Field(
        default=Path("./secrets/google_credentials.json"),
        description="Fichier credentials OAuth2 téléchargé depuis Google Cloud Console"
    )
    token_path: Path = Field(
        default=Path("./secrets/google_token.json"),
        description="Token OAuth2 généré après le premier login (auto-rafraîchi)"
    )
    scopes: list[str] = Field(
        default_factory=lambda: [
            "https://www.googleapis.com/auth/calendar",
            "https://www.googleapis.com/auth/calendar.events",
        ]
    )
    default_calendar_id: str = Field(default="primary")
    default_timezone: str = Field(default="Europe/Paris")

    class Config:
        env_prefix = "GOOGLE_"


class GeminiConfig(BaseSettings):
    """
    Paramètres d'accès à Google Gemini via l'API Google AI Studio.
    """
    api_key: str = Field(default="", description="Clé API Google AI Studio")
    model_name: str = Field(default="gemini-2.5-flash")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=8192)

    class Config:
        env_prefix = "GEMINI_"


class AgentConfig(BaseSettings):
    """
    Paramètres de comportement du graphe LangGraph.
    """
    max_iterations: int = Field(
        default=10,
        description="Nombre max de tours ReAct avant circuit breaker"
    )
    supervisor_confidence_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Sous ce seuil, le supervisor route vers 'unknown'"
      )
    arxiv_max_results: int = Field(default=10)
    rag_top_k: int = Field(default=5)
    rag_score_threshold: float = Field(default=0.70)

    class Config:
        env_prefix = "AGENT_"


class Settings(BaseSettings):
    """
    Objet racine agrégeant toutes les configurations.
    Instancié une fois (singleton) et importé partout.
    """

    llm: LLMConfig = Field(default_factory=LLMConfig)
    vectordb: VectorDBConfig = Field(default_factory=VectorDBConfig)
    anki: AnkiConfig = Field(default_factory=AnkiConfig)
    google: GoogleConfig = Field(default_factory=GoogleConfig)
    gemini: GeminiConfig = Field(default_factory=GeminiConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    debug: bool = Field(default=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

_settings: Settings | None = None
def get_settings() -> Settings:
    """
    Retourne l'instance singleton des settings.
    Utilise le pattern module-level cache : appelé une fois au démarrage,
    réutilisé partout via `from core.config import get_settings`.

    Returns:
        Instance Settings chargée depuis .env et variables d'environnement.

    Raises:
        pydantic.ValidationError: Si une variable obligatoire est manquante
                                    ou d'un type incorrect.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_prompt(prompt_name: str) -> str:
    """
      Charge un prompt système depuis le dossier prompts/.

      Args:
          prompt_name: Nom du fichier sans extension
                       (ex: "supervisor" → lit "prompts/supervisor.md")

      Returns:
          Contenu brut du fichier Markdown.

      Raises:
          FileNotFoundError: Si le fichier n'existe pas dans prompts/
    """
    path = Path(__file__).parent.parent / "prompts" / f"{prompt_name}.md"
    if not path.exists():
        raise FileNotFoundError(f"Prompt '{prompt_name}' introuvable : {path}")
    return path.read_text(encoding="utf-8")


def ensure_output_dirs() -> None:
    """
    Crée les dossiers de sortie s'ils n'existent pas.

    Appelé au démarrage de l'application (lifespan FastAPI ou main.py).
    Crée : outputs/anki/, secrets/ (vide, pour les credentials Google).
    """
    settings = get_settings()
    directories = [settings.anki.output_dir, Path("secrets")]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)