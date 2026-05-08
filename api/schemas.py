# api/schemas.py
import uuid
from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Corps de la requête POST /chat."""
    message: str = Field(description="Requête texte de l'utilisateur")
    session_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="UUID de session (généré automatiquement si absent)",
    )


class ChatResponse(BaseModel):
    """Corps de la réponse POST /chat."""
    response: str = Field(description="Réponse finale de l'agent")
    session_id: str = Field(description="UUID de session")
    intent: str = Field(description="Intention détectée par le supervisor")
    confidence: float = Field(description="Score de confiance du routage")


class HealthResponse(BaseModel):
    """Corps de la réponse GET /health."""
    status: str = Field(description="'ok' si tout est opérationnel")
    llm_connected: bool = Field(description="True si le serveur LLM répond")


class GeminiRequest(BaseModel):
    """Corps de la requête POST /gemini."""
    message: str = Field(description="Message de l'utilisateur")
    model: str = Field(default="gemini-2.0-flash", description="Modèle Gemini à utiliser")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    system_prompt: Optional[str] = Field(default=None, description="Prompt système optionnel")
    session_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="UUID de session",
    )


class GeminiResponse(BaseModel):
    """Corps de la réponse POST /gemini."""
    response: str = Field(description="Réponse de Gemini")
    model: str = Field(description="Modèle utilisé")
    session_id: str
