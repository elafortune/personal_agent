# api/routes.py
from fastapi import APIRouter, HTTPException

from api.schemas import ChatRequest, ChatResponse, HealthResponse, GeminiRequest, GeminiResponse
from core.state import create_initial_state
from core.llm import check_llm_connection

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Vérifie l'état de santé de l'application.

    Teste la connexion au serveur LLM et retourne le statut global.
    """
    llm_ok = check_llm_connection()
    return HealthResponse(
        status="ok" if llm_ok else "degraded",
        llm_connected=llm_ok,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Point d'entrée principal : traite une requête utilisateur via le graphe.

    Crée l'état initial, invoque le graphe compilé et retourne
    la réponse finale avec les métadonnées de routage.
    """
    from graph.builder import build_graph

    try:
        graph = build_graph()
        initial_state = create_initial_state(request.message, request.session_id)
        result = await graph.ainvoke(initial_state)

        return ChatResponse(
            response=result["final_response"] or "Aucune réponse générée.",
            session_id=request.session_id,
            intent=result["intent"],
            confidence=result["confidence"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gemini", response_model=GeminiResponse)
async def gemini_chat(request: GeminiRequest):
    """
    Accès direct à Google Gemini via l'API Google AI Studio.

    Utilise langchain-google-genai pour invoquer le modèle Gemini
    avec le message, le modèle et la température fournis.
    Un prompt système optionnel peut être injecté.
    """
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.messages import HumanMessage, SystemMessage
    from core.config import get_settings

    settings = get_settings()

    if not settings.gemini.api_key:
        raise HTTPException(status_code=503, detail="Clé API Gemini non configurée (GEMINI_API_KEY manquant).")

    try:
        llm = ChatGoogleGenerativeAI(
            model=request.model,
            google_api_key=settings.gemini.api_key,
            temperature=request.temperature,
        )

        messages = []
        if request.system_prompt:
            messages.append(SystemMessage(content=request.system_prompt))
        messages.append(HumanMessage(content=request.message))

        response = await llm.ainvoke(messages)

        return GeminiResponse(
            response=response.content,
            model=request.model,
            session_id=request.session_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
