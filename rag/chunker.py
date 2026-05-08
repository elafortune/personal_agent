# rag/chunker.py
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


# Valeurs par défaut pour le découpage
DEFAULT_CHUNK_SIZE = 512
DEFAULT_CHUNK_OVERLAP = 64


def chunk_markdown(
    path: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """
    Charge un fichier Markdown et le découpe en chunks LangChain.

    Utilise RecursiveCharacterTextSplitter avec des séparateurs adaptés
    au Markdown : ["\\n## ", "\\n### ", "\\n\\n", "\\n", " "].
    Chaque Document produit a pour metadata :
        {"source": str(path), "file_type": "markdown"}

    Args:
        path        : Chemin vers le fichier .md à indexer.
        chunk_size  : Taille max d'un chunk en caractères.
        chunk_overlap: Chevauchement entre deux chunks consécutifs.

    Returns:
        Liste de Document(page_content=..., metadata={...}).

    Raises:
        FileNotFoundError: Si le fichier n'existe pas.
    """
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    text = path.read_text(encoding="utf-8")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )

    return splitter.create_documents(
        texts=[text],
        metadatas=[{"source": str(path), "file_type": "markdown"}],
    )


def chunk_pdf(
    path: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """
    Charge un fichier PDF page par page et découpe chaque page en chunks.

    Utilise PyPDFLoader (langchain_community) pour extraire le texte,
    puis RecursiveCharacterTextSplitter pour découper.
    Chaque Document produit a pour metadata :
        {"source": str(path), "file_type": "pdf", "page": <numéro de page>}

    Args:
        path        : Chemin vers le fichier .pdf à indexer.
        chunk_size  : Taille max d'un chunk en caractères.
        chunk_overlap: Chevauchement entre deux chunks consécutifs.

    Returns:
        Liste de Document(page_content=..., metadata={...}).

    Raises:
        FileNotFoundError: Si le fichier n'existe pas.
    """
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    from langchain_community.document_loaders import PyPDFLoader

    docs = PyPDFLoader(str(path)).load()

    # Ajouter file_type aux métadonnées déjà remplies par PyPDFLoader (source, page)
    for doc in docs:
        doc.metadata["source"] = str(path)
        doc.metadata["file_type"] = "pdf"

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    return splitter.split_documents(docs)


def load_and_chunk(
    path: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """
    Point d'entrée unique : détecte le type de fichier et appelle
    chunk_markdown() ou chunk_pdf() selon l'extension.

    Extensions reconnues : .md → chunk_markdown | .pdf → chunk_pdf

    Args:
        path        : Chemin vers le fichier à indexer.
        chunk_size  : Transmis à la fonction spécialisée.
        chunk_overlap: Transmis à la fonction spécialisée.

    Returns:
        Liste de Document produite par la fonction spécialisée.

    Raises:
        ValueError      : Si l'extension n'est pas .md ou .pdf.
        FileNotFoundError: Si le fichier n'existe pas.
    """
    suffix = path.suffix.lower()

    if suffix == ".md":
        return chunk_markdown(path, chunk_size, chunk_overlap)
    elif suffix == ".pdf":
        return chunk_pdf(path, chunk_size, chunk_overlap)
    else:
        raise ValueError(
            f"Extension non supportée : '{suffix}'. Valeurs acceptées : '.md', '.pdf'."
        )
