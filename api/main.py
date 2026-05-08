# api/main.py
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from core.config import get_settings, ensure_output_dirs
from core.llm import check_llm_connection
from api.routes import router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Cycle de vie FastAPI : initialisation au démarrage, nettoyage à l'arrêt.

    Au démarrage :
        - Crée les dossiers de sortie (outputs/anki/, secrets/)
        - Vérifie la connexion au serveur LLM (fail-fast)
    """
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)

    logger.info("Démarrage de l'application...")
    ensure_output_dirs()

    if not check_llm_connection():
        logger.warning(
            "Serveur LLM inaccessible à %s — l'application démarre en mode dégradé.",
            settings.llm.base_url,
        )
    else:
        logger.info("Connexion LLM OK (%s)", settings.llm.model_name)

    yield

    logger.info("Arrêt de l'application.")


app = FastAPI(
    title="Agent IA",
    description="Assistant multi-agents : flashcards, ArXiv, Google Calendar",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{p}" for p in range(5173, 5180)] + ["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

# Serve React frontend (built via `npm run build`)
_frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
if _frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=_frontend_dist / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(_full_path: str = ""):
        return FileResponse(_frontend_dist / "index.html")
