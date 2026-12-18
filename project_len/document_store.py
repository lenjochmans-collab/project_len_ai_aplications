"""Laadt een lokale of geplakte Terms of Service, splitst ze in passages en bewaart embeddings in Haystack."""

from pathlib import Path

from haystack import Document
from haystack.components.preprocessors import DocumentSplitter
from haystack.components.writers import DocumentWriter
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.embedders.sentence_transformers import (
    SentenceTransformersDocumentEmbedder,
)

DATA_MAP = Path(__file__).resolve().parent / "data"
DATA_PAD = DATA_MAP / "youtube_tos.txt"
EMBEDDING_MODEL = "sentence-transformers/multi-qa-mpnet-base-dot-v1"

_splitter = DocumentSplitter(split_by="word", split_length=150, split_overlap=30)
_doc_embedder = SentenceTransformersDocumentEmbedder(model=EMBEDDING_MODEL)
_doc_embedder.warm_up()


def beschikbare_tos_bestanden() -> list[str]:
    """Geef alle beschikbare .txt-bestanden in de map data/ terug."""
    if not DATA_MAP.exists():
        return []
    return sorted(pad.name for pad in DATA_MAP.glob("*.txt"))


def laad_tos_tekst(pad: Path = DATA_PAD) -> str:
    """Lees een TOS-tekstbestand in als string."""
    return pad.read_text(encoding="utf-8")


def laad_tos_document(pad: Path = DATA_PAD) -> Document:
    """Lees een TOS-tekstbestand in als één Haystack-document."""
    return Document(content=laad_tos_tekst(pad), meta={"source": pad.name})


def bouw_document_store_uit_tekst(
    tekst: str,
    bron: str = "eigen_tos.txt",
) -> tuple[InMemoryDocumentStore, list[Document]]:
    """Splits tekst in overlappende passages, maak embeddings en sla ze op in InMemoryDocumentStore."""
    store = InMemoryDocumentStore()
    document = Document(content=tekst, meta={"source": bron})
    gesplitst = _splitter.run(documents=[document])["documents"]
    geembed = _doc_embedder.run(documents=gesplitst)["documents"]
    DocumentWriter(document_store=store).run(documents=geembed)
    passages = store.filter_documents()
    return store, passages


def bouw_document_store(
    pad: Path = DATA_PAD,
) -> tuple[InMemoryDocumentStore, list[Document]]:
    """Laad een TOS-bestand en bouw er een geëmbedde document store van."""
    return bouw_document_store_uit_tekst(laad_tos_tekst(pad), bron=pad.name)


_standaard_tekst = laad_tos_tekst(DATA_PAD)
document_store, passages = bouw_document_store_uit_tekst(_standaard_tekst, bron=DATA_PAD.name)

_bestand_cache: dict[str, tuple[str, InMemoryDocumentStore, list[Document]]] = {
    DATA_PAD.name: (_standaard_tekst, document_store, passages)
}
_actieve_tos: dict = {
    "bron": DATA_PAD.name,
    "tekst": _standaard_tekst,
    "store": document_store,
    "passages": passages,
}


def haal_actieve_tos() -> dict:
    """Geef de huidige actieve TOS (bron, tekst, store, passages) terug."""
    return _actieve_tos


def kies_tos_bestand(bestandsnaam: str) -> dict:
    """Laad een bestaand .txt-bestand uit data/ en maak het de actieve TOS."""
    veilige_naam = Path(bestandsnaam).name
    if veilige_naam not in beschikbare_tos_bestanden():
        raise FileNotFoundError(f"Onbekend TOS-bestand: {bestandsnaam}")

    if veilige_naam not in _bestand_cache:
        pad = DATA_MAP / veilige_naam
        tekst = laad_tos_tekst(pad)
        store, docs = bouw_document_store_uit_tekst(tekst, bron=veilige_naam)
        _bestand_cache[veilige_naam] = (tekst, store, docs)

    tekst, store, docs = _bestand_cache[veilige_naam]
    _actieve_tos.update({"bron": veilige_naam, "tekst": tekst, "store": store, "passages": docs})
    return _actieve_tos


def stel_actieve_tos_in(tekst: str, bron: str = "Geplakte TOS") -> dict:
    """Indexeer geplakte TOS-tekst in memory en stel die in als actieve TOS."""
    schone_tekst = tekst.strip()
    if not schone_tekst:
        raise ValueError("De geplakte TOS-tekst is leeg.")

    store, docs = bouw_document_store_uit_tekst(schone_tekst, bron=bron)
    _actieve_tos.update({"bron": bron, "tekst": schone_tekst, "store": store, "passages": docs})
    return _actieve_tos
