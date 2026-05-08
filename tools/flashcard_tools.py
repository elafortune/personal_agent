# tools/flashcard_tools.py
import json
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool

from core.config import get_settings


# ─────────────────────────────────────────────
# Schémas Pydantic pour la sortie structurée
# ─────────────────────────────────────────────

class Flashcard(BaseModel):
    """Une flashcard question / réponse."""
    question: str = Field(description="Question courte et précise")
    answer: str = Field(description="Réponse concise (1-3 phrases)")
    tags: list[str] = Field(default_factory=list, description="Mots-clés thématiques")


class FlashcardList(BaseModel):
    """Liste de flashcards générées depuis un texte source."""
    flashcards: list[Flashcard] = Field(description="Liste des flashcards produites")


# ─────────────────────────────────────────────
# Outils LangChain (@tool)
# ─────────────────────────────────────────────

@tool
def generate_flashcards(text: str, num_cards: int = 10) -> str:
    """
    Génère des flashcards question/réponse depuis un texte source.

    Utilise build_structured_llm(FlashcardList) pour obtenir une sortie
    JSON structurée. Le prompt système demande au LLM de produire
    exactement num_cards flashcards couvrant les concepts clés du texte.

    Args:
        text     : Texte source (notes Markdown ou extrait de PDF).
        num_cards: Nombre de flashcards à générer (défaut : 10).

    Returns:
        Chaîne JSON représentant une liste de dicts :
        [{"question": "...", "answer": "...", "tags": [...]}, ...]

    Raises:
        ValueError: Si text est vide.
    """
    if not text or not text.strip():
        raise ValueError("Le texte source ne peut pas être vide.")

    from core.llm import build_structured_llm

    prompt = (
        f"Génère exactement {num_cards} flashcards depuis ce texte.\n"
        "Chaque flashcard doit avoir une question courte et précise, "
        "une réponse concise (1-3 phrases), et des tags thématiques.\n\n"
        f"{text}"
    )

    llm = build_structured_llm(FlashcardList)
    result: FlashcardList = llm.invoke(prompt)

    return json.dumps(
        [fc.model_dump() for fc in result.flashcards],
        ensure_ascii=False,
        indent=2,
    )


@tool
def export_to_anki(flashcards_json: str, deck_name: Optional[str] = None) -> str:
    """
    Exporte une liste de flashcards vers un fichier Anki (.apkg).

    Utilise la bibliothèque genanki pour créer un deck Anki avec
    un modèle Basic (Recto/Verso). Le fichier est sauvegardé dans
    le dossier configuré dans AnkiConfig.output_dir.

    Étapes internes :
        1. Parser flashcards_json → list[dict]
        2. Créer un genanki.Model (Basic) et un genanki.Deck
        3. Ajouter une genanki.Note par flashcard (front=question, back=answer)
        4. Écrire le paquet avec genanki.Package.write_to_file()

    Args:
        flashcards_json: Sortie JSON de generate_flashcards().
        deck_name      : Nom du deck Anki (défaut : AnkiConfig.default_deck).

    Returns:
        Chemin absolu du fichier .apkg créé.

    Raises:
        ValueError: Si flashcards_json n'est pas un JSON valide.
    """
    import genanki

    try:
        flashcards = json.loads(flashcards_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"flashcards_json invalide : {e}") from e

    anki_config = get_settings().anki

    if deck_name is None:
        deck_name = anki_config.default_deck

    # IDs fixes pour éviter la création de doublons à chaque import dans Anki
    model = genanki.Model(
        model_id=1_357_924_680,
        name="Agent IA — Basic",
        fields=[{"name": "Question"}, {"name": "Answer"}],
        templates=[{
            "name": "Card",
            "qfmt": "{{Question}}",
            "afmt": '{{FrontSide}}<hr id="answer">{{Answer}}',
        }],
    )

    deck = genanki.Deck(deck_id=2_468_013_579, name=deck_name)

    for fc in flashcards:
        note = genanki.Note(
            model=model,
            fields=[fc.get("question", ""), fc.get("answer", "")],
            tags=fc.get("tags", []) + anki_config.default_tags,
        )
        deck.add_note(note)

    output_dir: Path = anki_config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = deck_name.replace(" ", "_").replace("—", "-")
    output_path = output_dir / f"{safe_name}.apkg"

    genanki.Package(deck).write_to_file(str(output_path))

    return str(output_path.resolve())


# ─────────────────────────────────────────────
# Liste exportée pour bind_tools()
# ─────────────────────────────────────────────

FLASHCARD_TOOLS = [generate_flashcards, export_to_anki]
