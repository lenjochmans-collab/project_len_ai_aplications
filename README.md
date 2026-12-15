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
  main.py            # indexeren: splitsen, embeddings, document store
  main2.py           # QA-pipeline: embedder, retriever, extractive reader
  main3.py           # command-line vraag-antwoordlus
  model.py           # (nog leeg) modellen / LLM met structured output
  document_store.py  # (nog leeg) opslag
  data/youtube_tos.txt
```

## Status

- [x] Embedding model + opsplitsen en indexeren
- [x] Task-specific model (extractive reader) + QA via command line
- [ ] LLM met structured output (antwoord en samenvatting)
- [ ] Splitsen per sectie in plaats van per 150 woorden
- [ ] Webpagina + Python-API
- [ ] Optioneel: agent die de TOS van een site zoekt

## Technologie

Python, Haystack, sentence-transformers, Hugging Face Transformers, uv.
