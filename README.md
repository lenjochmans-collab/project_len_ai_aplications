# TOS Assistant

Een app die de Terms of Service (TOS) van een website samenvat en vragen erover beantwoordt, met een citaat uit de originele tekst als bewijs.

Portfolio-project voor het vak AI Applications (Erasmushogeschool Brussel).

## Doel

De gebruiker geeft een TOS (nu: `project_len/data/youtube_tos.txt`) en kan:

1. de TOS laten samenvatten per onderdeel;
2. vragen stellen en een antwoord krijgen met de exacte passage uit de tekst.

## Modellen en wie wat doet

| Taak | Model | Rol |
|---|---|---|
| Relevante stukken zoeken | Embedding model: `sentence-transformers/multi-qa-mpnet-base-dot-v1` | Zet de TOS-stukken en de vraag om in vectoren en zoekt de best passende passages (retrieval). |
| Exacte plek van het antwoord vinden | Task-specific model: `deepset/roberta-base-squad2` (extractive QA, via Haystack `TransformersExtractiveReader`) | Wijst in de passages het stuk tekst aan dat het antwoord bevat, met score en positie. Geeft geen antwoord als er niets past. |
| Antwoord en samenvatting formuleren | LLM met structured output (nog te kiezen) | Maakt van vraag + passage een JSON-antwoord (`antwoord`, `citaat`, `staat_in_tos`, `zekerheid`) en per sectie een korte samenvatting (`sectie`, `samenvatting`, `risico`). |
| Optioneel: TOS zelf vinden | Agent (LLM met tools) | Zoekt de TOS-pagina van een opgegeven site, haalt de tekst op en start de pipeline. |

## Pipeline

**Voorbereiding (eenmalig per TOS)**
1. TOS inladen en opsplitsen in stukken.
2. Embeddings maken en opslaan in de document store.
3. (Gepland) per sectie een korte samenvatting laten maken door de LLM en bewaren.

**Per vraag**
1. Embedding model zoekt de top 5 passages.
2. Extractive reader wijst het antwoord en de plek in de tekst aan.
3. LLM met structured output geeft het eindantwoord als JSON, met citaat uit de TOS.

## Projectstructuur

```
project_len/
  document_store.py  # indexeren: TOS inladen, splitsen, embeddings, document store
  zoeken.py          # stap 1: relevante passages zoeken (embeddings)
  lezen.py           # stap 2: exacte antwoord + citaat zoeken (extractive QA)
  antwoord.py        # stap 3: LLM met structured output (nog te kiezen)
  cli.py             # command-line vraag-antwoordlus
  api.py             # FastAPI-server (/analyse, /voorbeelden, /resultaten, /tos-info)
  hulp.py            # voorbeelden.csv, probeer(), evalueer(), altijd_vers()
  opslag.py          # SQLite-opslag (app.db) voor bewaarde vragen en antwoorden
  voorbeelden.csv    # voorbeeldvragen voor de UI en evaluatie
  web/               # eenvoudige HTML/CSS/JS-webpagina
  data/youtube_tos.txt
```

## Gebruik

Vanuit de map `project_len`:

**Webinterface starten:**
```bash
uv run fastapi dev api.py
```
Open daarna <http://127.0.0.1:8000>.

**Losse stappen proberen en evalueren:**
```bash
uv run zoeken.py
uv run lezen.py
uv run antwoord.py
```

**Command-line Q&A:**
```bash
uv run cli.py
```

## Status

- [x] Embedding model + opsplitsen en indexeren (`document_store.py`, `zoeken.py`)
- [x] Task-specific model (extractive reader) + QA via command line (`lezen.py`, `cli.py`)
- [x] Webpagina + Python-API + opslag (`api.py`, `web/`, `opslag.py`)
- [ ] LLM met structured output (antwoord en samenvatting in `antwoord.py`)
- [ ] Splitsen per sectie in plaats van per 150 woorden
- [ ] Optioneel: agent die de TOS van een site zoekt

## Technologie

Python, Haystack, sentence-transformers, Hugging Face Transformers, FastAPI, SQLite, uv.
