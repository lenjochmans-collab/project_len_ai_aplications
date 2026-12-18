"""Hulp bij je app. Gebaseerd op de stijl van ehb-ai-applications-labos.

- leest je sleutel uit het bestand .env in de hoofdmap van de repo
- voorbeelden: de regels uit voorbeelden.csv, als een lijst van dictionaries
- probeer(functie): stuurt elke tekst uit voorbeelden.csv naar je functie en toont wat ze teruggeeft
- evalueer(functie, veld): vergelijkt per voorbeeld het veld uit je antwoord met de kolom in voorbeelden.csv
- altijd_vers(app): zet caching uit zodat wijzigingen in web/ meteen zichtbaar zijn
"""

import csv
import time
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel
from rich.console import Console
from rich.table import Table

MAP = Path(__file__).parent
load_dotenv(MAP.parent / ".env")
load_dotenv(MAP.parent.parent / "ehb-ai-applications-labos" / ".env")

console = Console()

with open(MAP / "voorbeelden.csv", encoding="utf-8-sig", newline="") as bestand:
    voorbeelden = list(csv.DictReader(bestand))


def als_tekst(waarde):
    """Zet een waarde uit een antwoord om naar leesbare tekst."""
    if waarde is None:
        return ""
    if isinstance(waarde, float):
        return str(round(waarde, 3))
    if isinstance(waarde, list):
        return f"{len(waarde)} items"
    return str(waarde).strip()


def probeer(functie):
    """Stuurt elke tekst uit voorbeelden.csv naar functie(tekst) en toont wat ze teruggeeft."""
    if functie.__module__ != "__main__":
        return  # api.py gebruikt je functie: dan proberen we niets

    tabel = Table(
        title=f"{functie.__name__} op voorbeelden.csv",
        title_justify="left",
        show_lines=True,
    )
    tabel.add_column("tekst", max_width=40)
    tabel.add_column("antwoord van je functie")
    for voorbeeld in voorbeelden:
        uitkomst = functie(voorbeeld["tekst"])
        if isinstance(uitkomst, BaseModel):
            uitkomst = uitkomst.model_dump()
        if uitkomst is None:
            tekst = "[yellow]None: nog niet gemaakt[/]"
        elif isinstance(uitkomst, dict):
            tekst = "\n".join(
                f"{sleutel}: {als_tekst(uitkomst[sleutel])}" for sleutel in uitkomst
            )
        else:
            tekst = (
                f"[red]geen dictionary of Pydantic-object maar "
                f"{type(uitkomst).__name__}[/]"
            )
        tabel.add_row(voorbeeld["tekst"], tekst)
    console.print(tabel)


def evalueer(functie, veld):
    """Vergelijkt functie(tekst)[veld] met de kolom veld in voorbeelden.csv."""
    if functie.__module__ != "__main__":
        return
    if veld not in voorbeelden[0]:
        console.print(f"[red]voorbeelden.csv heeft geen kolom {veld}[/]")
        return

    juist = 0
    gemeten = 0
    start = time.perf_counter()
    for voorbeeld in voorbeelden:
        if not voorbeeld[veld]:
            continue
        uitkomst = functie(voorbeeld["tekst"])
        if isinstance(uitkomst, BaseModel):
            uitkomst = uitkomst.model_dump()
        gemeten = gemeten + 1
        if (
            isinstance(uitkomst, dict)
            and als_tekst(uitkomst.get(veld)).lower() == voorbeeld[veld].strip().lower()
        ):
            juist = juist + 1
    if gemeten == 0:
        console.print(f"[yellow]nog geen labels in de kolom {veld}[/]")
        return
    seconden = (time.perf_counter() - start) / gemeten
    console.print(
        f"[bold]{veld}: {juist}/{gemeten} juist[/] · {seconden:.2f} seconden per voorbeeld"
    )


def altijd_vers(app):
    """Laat de browser bij elke keer laden nakijken of een bestand veranderd is."""

    @app.middleware("http")
    async def geen_cache(request, call_next):
        antwoord = await call_next(request)
        antwoord.headers["Cache-Control"] = "no-cache"
        return antwoord
