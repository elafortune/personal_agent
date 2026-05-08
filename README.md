# Personal Agent

Un assistant IA multi-agents capable de router automatiquement les requêtes vers des agents spécialisés selon l'intention détectée.

## Objectif

Ce projet implémente un système d'assistant personnel qui orchestre plusieurs agents IA spécialisés via un superviseur LLM. L'utilisateur envoie un message en langage naturel, le superviseur détecte l'intention et délègue à l'agent approprié, qui exécute des outils réels (recherche ArXiv, Google Calendar, génération de flashcards Anki, RAG sur documents).

## Architecture

```
Requête utilisateur
       │
  Superviseur (intent detection)
       │
   ┌───┴──────────────────┐
   │                      │
Flashcard Agent     ArXiv Agent     Calendar Agent
   │                      │                │
 Anki export        ArXiv API       Google Calendar API
   │                      │                │
              Synthétiseur
                   │
             Réponse finale
```

Le graphe d'exécution est construit avec **LangGraph** selon le pattern ReAct (Reason + Act). Chaque agent itère sur un cycle outil → observation jusqu'à complétion, avec un circuit breaker à 10 itérations max.

## Agents disponibles

| Agent | Rôle | Outils |
|-------|------|--------|
| **Flashcard** | Génère des flashcards Anki depuis des notes ou documents | RAG, export `.apkg` |
| **ArXiv** | Recherche et résume des articles scientifiques | ArXiv API, RAG |
| **Calendar** | Consulte et gère des événements Google Calendar | Google Calendar API (OAuth2) |
| **Superviseur** | Détecte l'intention et route vers le bon agent | — |

Si l'intention est ambiguë (confiance < 0.6), le superviseur renvoie directement une réponse synthétisée via RAG.

## Stack technique

- **Orchestration** : LangGraph, LangChain
- **LLM** : Google Gemini (par défaut), Ollama ou vLLM (configurable)
- **Vector DB** : ChromaDB ou Qdrant
- **API** : FastAPI + Uvicorn
- **Spécifiques** : `arxiv`, `genanki`, `google-api-python-client`, `pypdf`

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Créer un fichier `.env` à la racine :

```env
# LLM
LLM_PROVIDER=gemini          # gemini | ollama | vllm
GEMINI_API_KEY=your_key

# Vector DB
VECTORDB_PROVIDER=chroma     # chroma | qdrant

# Google Calendar (OAuth2)
GOOGLE_CREDENTIALS_PATH=secrets/google_credentials.json
```

Pour Google Calendar, placer le fichier `credentials.json` issu de la Google Cloud Console dans `secrets/`.

## Lancement

```bash
python main.py
```

Le serveur démarre sur `http://localhost:8000`.

## API

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/v1/health` | Vérification de l'état du serveur |
| `POST` | `/api/v1/chat` | Envoi d'un message à l'agent |

### Exemple de requête

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Cherche des articles sur les transformers vision", "session_id": "abc123"}'
```

## Structure du projet

```
├── agents/          # Implémentations des agents ReAct
├── api/             # Routes FastAPI
├── core/            # Config, LLM, état partagé
├── frontend/        # Interface React + Tailwind
├── graph/           # Graphe LangGraph (superviseur, builder, synthétiseur)
├── prompts/         # Prompts système en Markdown
├── rag/             # Chunking, embeddings, vector DB
├── tools/           # Outils disponibles par agent
└── main.py          # Point d'entrée
```
