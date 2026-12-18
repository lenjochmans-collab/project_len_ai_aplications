"""FastAPI-server voor de TOS Assistant, in de stijl van ehb-ai-applications-labos."""

import hashlib
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from antwoord import TosOverzicht, formuleer_antwoord, vat_tos_samen
from document_store import (
    beschikbare_tos_bestanden,
    haal_actieve_tos,
    kies_tos_bestand,
    stel_actieve_tos_in,
)
from hulp import altijd_vers, voorbeelden
from lezen import vind_antwoord
from opslag import alle_resultaten, bewaar
from zoeken import haal_documenten, zoek_matches, zoek_passages

app = FastAPI(title="TOS Assistant")


class TosSelectie(BaseModel):
    """Keuze voor een bestaand TOS-bestand of zelf geplakte tekst."""

    bestand: str | None = None
    tekst: str | None = None
    naam: str | None = None


@app.get("/tos")
def toon_tos():
    """Geef de actieve TOS-tekst, bron en beschikbare bestanden terug."""
    actief = haal_actieve_tos()
    return {
        "bron": actief["bron"],
        "tekst": actief["tekst"],
        "aantal_passages": len(actief["passages"]),
        "bestanden": beschikbare_tos_bestanden(),
    }


@app.post("/tos")
def laad_tos(selectie: TosSelectie):
    """Wissel naar een bestaand TOS-bestand of indexeer geplakte TOS-tekst."""
    try:
        if selectie.bestand:
            actief = kies_tos_bestand(selectie.bestand)
        elif selectie.tekst is not None:
            naam = (selectie.naam or "").strip() or "Geplakte TOS"
            actief = stel_actieve_tos_in(selectie.tekst, bron=naam)
        else:
            raise HTTPException(status_code=400, detail="Geef een bestand of tekst mee.")
    except FileNotFoundError as fout:
        raise HTTPException(status_code=404, detail=str(fout)) from fout
    except ValueError as fout:
        raise HTTPException(status_code=400, detail=str(fout)) from fout

    return {
        "bron": actief["bron"],
        "tekst": actief["tekst"],
        "aantal_passages": len(actief["passages"]),
        "bestanden": beschikbare_tos_bestanden(),
    }


_overzicht_cache: dict[tuple[str, str], TosOverzicht] = {}


@app.get("/tos/overzicht", response_model=TosOverzicht)
def toon_tos_overzicht(ververs: bool = False):
    """Maak een kort gestructureerd overzicht van de actieve TOS via een LLM."""
    actief = haal_actieve_tos()
    sleutel = (
        actief["bron"],
        hashlib.sha256(actief["tekst"].encode("utf-8")).hexdigest(),
    )
    if not ververs and sleutel in _overzicht_cache:
        return _overzicht_cache[sleutel]

    try:
        overzicht = vat_tos_samen(actief["tekst"], bron=actief["bron"])
    except ValueError as fout:
        raise HTTPException(status_code=400, detail=str(fout)) from fout
    except RuntimeError as fout:
        raise HTTPException(status_code=503, detail=str(fout)) from fout

    _overzicht_cache[sleutel] = overzicht
    return overzicht


@app.post("/tos/overzicht", response_model=TosOverzicht)
def laad_tos_overzicht_json(overzicht: TosOverzicht):
    """Valideer en geef een handmatig ingevoerd TOS-overzicht (JSON) terug."""
    return overzicht


@app.get("/zoeken")
def geavanceerd_zoeken(q: str, top_k: int = 5):
    """Zoek op betekenis in de actieve TOS en geef matches met posities terug."""
    vraag = q.strip()
    if not vraag:
        raise HTTPException(status_code=400, detail="Zoekopdracht mag niet leeg zijn.")
    actief = haal_actieve_tos()
    matches = zoek_matches(vraag, top_k=top_k, store=actief["store"])
    return {
        "vraag": vraag,
        "bron": actief["bron"],
        "matches": matches,
    }


@app.get("/analyse")
def analyse(tekst: str):
    """Voer stap 1 (passages zoeken), stap 2 (extractive QA) en stap 3 (LLM) uit."""
    documenten = haal_documenten(tekst, top_k=5)
    stap1 = zoek_passages(tekst, documenten=documenten)
    stap2 = vind_antwoord(tekst, documenten=documenten)
    stap3 = formuleer_antwoord(tekst, passage=stap2.citaat)
    return {
        "Stap 1 · Passages zoeken (embeddings)": stap1,
        "Stap 2 · Antwoord vinden (extractive QA)": stap2,
        "Stap 3 · Antwoord formuleren (LLM)": stap3,
    }


@app.get("/tos-info")
def toon_tos_info():
    """Basisinformatie over de ingeladen Terms of Service."""
    actief = haal_actieve_tos()
    return {
        "bron": actief["bron"],
        "aantal_passages": len(actief["passages"]),
    }


class Resultaat(BaseModel):
    """Een vraag en resultaat om op te slaan in SQLite."""

    tekst: str
    resultaat: dict


@app.get("/voorbeelden")
def toon_voorbeelden():
    """Geef de voorbeeldvragen uit voorbeelden.csv terug."""
    return voorbeelden


@app.get("/resultaten")
def toon_resultaten():
    """Geef alle bewaarde analyses terug."""
    return alle_resultaten()


@app.post("/resultaten")
def bewaar_resultaat(resultaat: Resultaat):
    """Bewaar een vraag met bijhorende stappen in app.db."""
    bewaar(resultaat.tekst, resultaat.resultaat)


# Zo ziet de browser elke wijziging in web/ meteen.
altijd_vers(app)
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))
