"""Stap 2: exacte antwoord en citaat aanwijzen met het extractive QA-model."""

from haystack import Document
from haystack_integrations.components.readers.transformers import (
    TransformersExtractiveReader,
)
from pydantic import BaseModel

from hulp import evalueer, probeer
from zoeken import haal_documenten

QA_MODEL = "deepset/roberta-base-squad2-distilled"
DREMPEL = 0.5

_reader = TransformersExtractiveReader(model=QA_MODEL)
_reader.warm_up()


class Extractie(BaseModel):
    """Resultaat van stap 2: het gevonden antwoord en de ondersteunende passage."""

    antwoord: str | None
    citaat: str | None
    score: float
    staat_in_tos: bool


def vind_antwoord(
    vraag: str,
    documenten: list[Document] | None = None,
) -> Extractie:
    """Zoek het exacte antwoord in de opgehaalde (of op te halen) TOS-passages."""
    docs = documenten if documenten is not None else haal_documenten(vraag, top_k=5)
    resultaat = _reader.run(query=vraag, documents=docs, top_k=3)
    geldige_antwoorden = [ans for ans in resultaat["answers"] if ans.data]

    if not geldige_antwoorden or float(geldige_antwoorden[0].score) < DREMPEL:
        score = round(float(geldige_antwoorden[0].score), 3) if geldige_antwoorden else 0.0
        return Extractie(
            antwoord=None,
            citaat=None,
            score=score,
            staat_in_tos=False,
        )

    beste = geldige_antwoorden[0]
    passage = beste.document.content.strip() if beste.document else None
    return Extractie(
        antwoord=beste.data,
        citaat=passage,
        score=round(float(beste.score), 3),
        staat_in_tos=True,
    )


probeer(vind_antwoord)
evalueer(vind_antwoord, "staat_in_tos")
