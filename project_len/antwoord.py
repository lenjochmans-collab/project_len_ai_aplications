"""Stap 3: antwoord en sectiesamenvatting formuleren met een LLM (structured output).

Nog te kiezen/in te vullen zodra de LLM-provider (.env) gekozen is,
zoals beschreven in README.md. Geeft voorlopig None terug zodat api.py
en de webpagina 'nog niet gemaakt' tonen.
"""

import os
import time

from openai import InternalServerError, OpenAI, RateLimitError
from pydantic import BaseModel

from hulp import probeer

GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai/"
MODEL = "gemini-3.5-flash-lite"

OVERZICHT_PROMPT = """Analyseer deze Terms of Service en geef een beknopt, feitelijk overzicht als JSON.
Gebruik uitsluitend informatie die in de tekst (of eventuele bronnaam) staat.

Velden:
- site: de website of dienst waarop de TOS betrekking heeft (bv. "youtube.com" of "example.com").
- data_collected: lijst van soorten gegevens die volgens de tekst worden verzameld (korte termen, in het Nederlands).
- shared_with_third_parties: true als gegevens gedeeld worden met derden, false als dat expliciet wordt uitgesloten, of null als het niet duidelijk vermeld staat.
- can_delete_account: true als de gebruiker zijn account kan verwijderen/beëindigen, false als dat niet kan, of null als het niet vermeld staat.
- risky_clauses: lijst van opvallende of risicovolle clausules voor de gebruiker, telkens met "clause" (korte omschrijving of citaat) en "why" (waarom dit risicovol is, in het Nederlands).
- short_summary: een korte, heldere samenvatting van de TOS in 2 à 3 zinnen in het Nederlands.
"""


class TosAntwoord(BaseModel):
    """Gepland schema voor het eindantwoord van de LLM."""

    antwoord: str | None
    citaat: str | None
    staat_in_tos: bool
    zekerheid: str


class SectieSamenvatting(BaseModel):
    """Gepland schema voor een samenvatting per TOS-onderdeel."""

    sectie: str
    samenvatting: str
    risico: str


class RiskyClause(BaseModel):
    """Een risicovolle clausule uit de Terms of Service met uitleg."""

    clause: str
    why: str


class TosOverzicht(BaseModel):
    """Gestructureerd overzicht en korte samenvatting van een TOS."""

    site: str
    data_collected: list[str]
    shared_with_third_parties: bool | None = None
    can_delete_account: bool | None = None
    risky_clauses: list[RiskyClause]
    short_summary: str


def _maak_llm_client() -> OpenAI:
    """Maak de OpenAI-compatible client voor Gemini aan."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY ontbreekt. Voeg je sleutel toe aan .env om het TOS-overzicht te genereren."
        )
    return OpenAI(base_url=GOOGLE, api_key=api_key, max_retries=0)


def vat_tos_samen(tekst: str, bron: str | None = None) -> TosOverzicht:
    """Maak een kort gestructureerd overzicht van de opgegeven TOS-tekst."""
    schone_tekst = tekst.strip()
    if not schone_tekst:
        raise ValueError("De TOS-tekst is leeg.")

    client = _maak_llm_client()
    bron_info = f"Bronnaam: {bron}\n\n" if bron else ""
    bericht = f"{OVERZICHT_PROMPT}\n{bron_info}TOS-tekst:\n{schone_tekst}"

    laatste_fout: Exception | None = None
    for poging in range(2):
        try:
            antwoord = client.chat.completions.parse(
                model=MODEL,
                messages=[{"role": "user", "content": bericht}],
                response_format=TosOverzicht,
            )
            overzicht = antwoord.choices[0].message.parsed
            if overzicht is None:
                raise RuntimeError("Het taalmodel gaf geen geldig gestructureerd overzicht terug.")
            return overzicht
        except (RateLimitError, InternalServerError) as fout:
            laatste_fout = fout
            if poging == 0:
                time.sleep(2)
    raise RuntimeError(
        "Het taalmodel is tijdelijk niet bereikbaar (rate limit of serverfout). Probeer zo opnieuw."
    ) from laatste_fout


def formuleer_antwoord(vraag: str, passage: str | None = None) -> TosAntwoord | None:
    """Formuleer een duidelijk antwoord op basis van vraag + passage (nog te maken)."""
    return None


probeer(formuleer_antwoord)
