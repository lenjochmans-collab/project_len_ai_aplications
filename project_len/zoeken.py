"""Stap 1: relevante passages zoeken in de TOS met het embeddingmodel."""

from haystack import Document
from haystack.components.retrievers.in_memory import InMemoryEmbeddingRetriever
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.embedders.sentence_transformers import (
    SentenceTransformersTextEmbedder,
)
from pydantic import BaseModel

from document_store import EMBEDDING_MODEL, haal_actieve_tos
from hulp import probeer

_text_embedder = SentenceTransformersTextEmbedder(model=EMBEDDING_MODEL)
_text_embedder.warm_up()


class GevondenPassages(BaseModel):
    """Resultaat van stap 1: top-passages uit de Terms of Service."""

    aantal: int
    beste_score: float
    passages: list[str]


class PassageMatch(BaseModel):
    """Een gematchte passage met karakterposities voor highlighting in de UI."""

    id: int
    score: float
    start: int
    end: int
    tekst: str


def haal_documenten(
    vraag: str,
    top_k: int = 5,
    store: InMemoryDocumentStore | None = None,
) -> list[Document]:
    """Geef de top_k best passende Haystack-documenten voor een vraag terug."""
    actieve_store = store or haal_actieve_tos()["store"]
    embedding = _text_embedder.run(text=vraag)["embedding"]
    retriever = InMemoryEmbeddingRetriever(document_store=actieve_store)
    return retriever.run(query_embedding=embedding, top_k=top_k)["documents"]


def zoek_matches(
    vraag: str,
    top_k: int = 5,
    store: InMemoryDocumentStore | None = None,
) -> list[PassageMatch]:
    """Zoek passages op betekenis en geef exacte tekstposities terug."""
    documenten = haal_documenten(vraag, top_k=top_k, store=store)
    matches: list[PassageMatch] = []
    for idx, doc in enumerate(documenten):
        start = int(doc.meta.get("split_idx_start", 0))
        end = start + len(doc.content)
        matches.append(
            PassageMatch(
                id=idx + 1,
                score=round(float(doc.score or 0.0), 3),
                start=start,
                end=end,
                tekst=doc.content.strip(),
            )
        )
    return matches


def zoek_passages(
    vraag: str,
    top_k: int = 5,
    documenten: list[Document] | None = None,
) -> GevondenPassages:
    """Zoek de meest relevante TOS-passages voor de gegeven vraag."""
    docs = documenten if documenten is not None else haal_documenten(vraag, top_k=top_k)
    beste_score = round(float(docs[0].score or 0.0), 3) if docs else 0.0
    teksten = [doc.content.strip() for doc in docs]
    return GevondenPassages(
        aantal=len(teksten),
        beste_score=beste_score,
        passages=teksten,
    )


probeer(zoek_passages)
