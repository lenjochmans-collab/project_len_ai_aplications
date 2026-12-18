// TOS Assistant interface:
// 1. Bestaande TOS kiezen of eigen TOS-tekst plakken
// 2. Geavanceerd zoeken met exacte passage- en trefwoord-highlighting in het document
// 3. Chatvenster aan de zijkant (nog zonder functies)

const tosStatus = document.querySelector("#tos-status");
const tosBestand = document.querySelector("#tos-bestand");
const togglePlak = document.querySelector("#toggle-plak");
const plakForm = document.querySelector("#plak-form");
const plakNaam = document.querySelector("#plak-naam");
const plakTekst = document.querySelector("#plak-tekst");
const plakLaden = document.querySelector("#plak-laden");
const plakAnnuleer = document.querySelector("#plak-annuleer");

const zoekForm = document.querySelector("#zoek-form");
const zoekInput = document.querySelector("#zoek-input");
const voorbeeldVragen = document.querySelector("#voorbeeld-vragen");
const wisKnop = document.querySelector("#wis-knop");
const zoekSamenvatting = document.querySelector("#zoek-samenvatting");

const documentTitel = document.querySelector("#document-titel");
const tosViewer = document.querySelector("#tos-viewer");
const matchNavigatie = document.querySelector("#match-navigatie");
const matchTeller = document.querySelector("#match-teller");
const vorigeMatch = document.querySelector("#vorige-match");
const volgendeMatch = document.querySelector("#volgende-match");

const matchesPaneel = document.querySelector("#matches-paneel");
const matchesLijst = document.querySelector("#matches-lijst");

const overzichtSite = document.querySelector("#overzicht-site");
const genereerOverzicht = document.querySelector("#genereer-overzicht");
const toggleJsonInvoer = document.querySelector("#toggle-json-invoer");
const toggleJsonWeergave = document.querySelector("#toggle-json-weergave");
const overzichtStatus = document.querySelector("#overzicht-status");
const jsonInvoerForm = document.querySelector("#json-invoer-form");
const jsonInvoerTekst = document.querySelector("#json-invoer-tekst");
const jsonInvoerLaden = document.querySelector("#json-invoer-laden");
const jsonInvoerVoorbeeld = document.querySelector("#json-invoer-voorbeeld");
const jsonInvoerAnnuleer = document.querySelector("#json-invoer-annuleer");
const overzichtInhoud = document.querySelector("#overzicht-inhoud");
const overzichtSamenvatting = document.querySelector("#overzicht-samenvatting");
const overzichtDerden = document.querySelector("#overzicht-derden");
const overzichtVerwijderen = document.querySelector("#overzicht-verwijderen");
const overzichtGegevens = document.querySelector("#overzicht-gegevens");
const overzichtClausules = document.querySelector("#overzicht-clausules");
const overzichtJson = document.querySelector("#overzicht-json");

const VOORBEELD_OVERZICHT_JSON = {
  site: "example.com",
  data_collected: ["email", "location"],
  shared_with_third_parties: true,
  can_delete_account: false,
  risky_clauses: [
    {
      clause: "Unlimited license to user content",
      why: "De dienst mag geüploade inhoud wereldwijd en zonder vergoeding hergebruiken.",
    },
  ],
  short_summary: "Verzamelt e-mailadres en locatie, deelt gegevens met derden en biedt geen accountverwijdering.",
};

let actieveTekst = "";
let actieveMatches = [];
let huidigeMatchIndex = 0;

function el(tag, tekst, klasse) {
  const node = document.createElement(tag);
  if (tekst !== undefined && tekst !== null) node.textContent = tekst;
  if (klasse) node.className = klasse;
  return node;
}

function updateTosWeergave(data) {
  actieveTekst = data.tekst || "";
  actieveMatches = [];
  huidigeMatchIndex = 0;

  documentTitel.textContent = `Terms of Service · ${data.bron}`;
  tosStatus.textContent = `${data.bron} · ${data.aantal_passages} passages`;

  if (Array.isArray(data.bestanden)) {
    tosBestand.replaceChildren();
    for (const naam of data.bestanden) {
      const opt = el("option", naam);
      opt.value = naam;
      if (naam === data.bron) opt.selected = true;
      tosBestand.append(opt);
    }
    if (!data.bestanden.includes(data.bron)) {
      const eigenOpt = el("option", `${data.bron} (geplakt)`);
      eigenOpt.value = "";
      eigenOpt.selected = true;
      tosBestand.prepend(eigenOpt);
    }
  }

  wisZoekresultaten();
  laadTosOverzicht(false);
}

async function laadInitieleTos() {
  const [tosResp, vbResp] = await Promise.all([fetch("/tos"), fetch("/voorbeelden")]);
  if (tosResp.ok) {
    updateTosWeergave(await tosResp.json());
  }
  if (vbResp.ok) {
    for (const vb of await vbResp.json()) {
      voorbeeldVragen.append(el("option", vb.tekst));
    }
  }
}

// --- TOS kiezen of plakken ---
tosBestand.addEventListener("change", async () => {
  if (!tosBestand.value) return;
  tosStatus.textContent = `Laden van ${tosBestand.value}…`;
  const resp = await fetch("/tos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ bestand: tosBestand.value }),
  });
  if (resp.ok) {
    updateTosWeergave(await resp.json());
    plakForm.classList.add("verborgen");
  }
});

togglePlak.addEventListener("click", () => {
  plakForm.classList.toggle("verborgen");
  if (!plakForm.classList.contains("verborgen")) {
    plakTekst.focus();
  }
});

plakAnnuleer.addEventListener("click", () => {
  plakForm.classList.add("verborgen");
});

plakForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const inhoud = plakTekst.value.trim();
  if (!inhoud) return;

  plakLaden.disabled = true;
  plakLaden.textContent = "Indexeren…";
  tosStatus.textContent = "Geplakte TOS indexeren…";

  try {
    const resp = await fetch("/tos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tekst: inhoud,
        naam: plakNaam.value.trim() || "Geplakte TOS",
      }),
    });
    if (!resp.ok) {
      tosStatus.textContent = "Fout bij laden van TOS";
      return;
    }
    updateTosWeergave(await resp.json());
    plakForm.classList.add("verborgen");
  } finally {
    plakLaden.disabled = false;
    plakLaden.textContent = "Laad geplakte TOS";
  }
});

// --- Highlighting en documentrendering ---
function voegOverlappendeRangesSamen(matches) {
  const gesorteerd = [...matches]
    .map((m) => ({ start: m.start, end: m.end, matchIds: [m.id] }))
    .sort((a, b) => a.start - b.start);

  const samengevoegd = [];
  for (const bereik of gesorteerd) {
    const laatste = samengevoegd[samengevoegd.length - 1];
    if (laatste && bereik.start <= laatste.end) {
      laatste.end = Math.max(laatste.end, bereik.end);
      laatste.matchIds.push(...bereik.matchIds);
    } else {
      samengevoegd.push(bereik);
    }
  }
  return samengevoegd;
}

function bouwGemarkeerdFragment(stuk, queryWoorden) {
  if (!queryWoorden.length) return document.createTextNode(stuk);

  const escaped = queryWoorden.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const regex = new RegExp(`(${escaped.join("|")})`, "gi");
  const fragment = document.createDocumentFragment();
  let cursor = 0;

  for (const m of stuk.matchAll(regex)) {
    if (m.index > cursor) {
      fragment.append(document.createTextNode(stuk.slice(cursor, m.index)));
    }
    fragment.append(el("mark", m[0], "woord-hit"));
    cursor = m.index + m[0].length;
  }
  if (cursor < stuk.length) {
    fragment.append(document.createTextNode(stuk.slice(cursor)));
  }
  return fragment;
}

function renderTosDocument(matches, vraag = "") {
  tosViewer.replaceChildren();
  if (!actieveTekst) {
    tosViewer.textContent = "Geen TOS-tekst geladen.";
    return;
  }

  if (!matches.length) {
    tosViewer.textContent = actieveTekst;
    return;
  }

  const queryWoorden = vraag
    .split(/\s+/)
    .map((w) => w.replace(/[^\p{L}\p{N}-]/gu, ""))
    .filter((w) => w.length >= 3);

  const bereiken = voegOverlappendeRangesSamen(matches);
  const fragment = document.createDocumentFragment();
  let cursor = 0;

  for (const bereik of bereiken) {
    if (bereik.start > cursor) {
      fragment.append(document.createTextNode(actieveTekst.slice(cursor, bereik.start)));
    }
    const mark = el("mark", null, "passage-hit");
    mark.id = `hit-${bereik.matchIds[0]}`;
    mark.dataset.matchIds = bereik.matchIds.join(",");
    mark.append(bouwGemarkeerdFragment(actieveTekst.slice(bereik.start, bereik.end), queryWoorden));
    fragment.append(mark);
    cursor = bereik.end;
  }

  if (cursor < actieveTekst.length) {
    fragment.append(document.createTextNode(actieveTekst.slice(cursor)));
  }

  tosViewer.append(fragment);
}

function springNaarMatch(index) {
  if (!actieveMatches.length) return;
  huidigeMatchIndex = (index + actieveMatches.length) % actieveMatches.length;
  const match = actieveMatches[huidigeMatchIndex];

  matchTeller.textContent = `${huidigeMatchIndex + 1} / ${actieveMatches.length}`;

  for (const kaart of matchesLijst.querySelectorAll(".match-kaart")) {
    kaart.classList.toggle("actief", Number(kaart.dataset.index) === huidigeMatchIndex);
  }

  for (const mark of tosViewer.querySelectorAll("mark.passage-hit")) {
    const ids = (mark.dataset.matchIds || "").split(",");
    const isActief = ids.includes(String(match.id));
    mark.classList.toggle("actieve-hit", isActief);
    if (isActief) {
      mark.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }
}

function toonMatches(matches, vraag, duurMs) {
  actieveMatches = matches;
  renderTosDocument(matches, vraag);

  if (!matches.length) {
    zoekSamenvatting.textContent = "Geen overeenkomende passages gevonden.";
    zoekSamenvatting.classList.remove("verborgen");
    matchNavigatie.classList.add("verborgen");
    matchesPaneel.classList.add("verborgen");
    return;
  }

  zoekSamenvatting.replaceChildren(
    el("span", `${matches.length} gematchte passages gevonden (${duurMs} ms) — klik op een passage om ernaartoe te springen.`),
  );
  zoekSamenvatting.classList.remove("verborgen");
  matchNavigatie.classList.remove("verborgen");

  matchesLijst.replaceChildren();
  matches.forEach((m, idx) => {
    const kaart = el("button", null, "match-kaart");
    kaart.type = "button";
    kaart.dataset.index = idx;

    const kop = el("div", null, "match-kop");
    kop.append(el("strong", `Match #${m.id}`), el("span", `score ${m.score}`, "score-badge"));
    const snippet = m.tekst.length > 180 ? `${m.tekst.slice(0, 180)}…` : m.tekst;
    kaart.append(kop, el("p", snippet));
    kaart.addEventListener("click", () => springNaarMatch(idx));
    matchesLijst.append(kaart);
  });

  matchesPaneel.classList.remove("verborgen");
  springNaarMatch(0);
}

function wisZoekresultaten() {
  actieveMatches = [];
  huidigeMatchIndex = 0;
  zoekSamenvatting.classList.add("verborgen");
  matchNavigatie.classList.add("verborgen");
  matchesPaneel.classList.add("verborgen");
  renderTosDocument([]);
}

// --- Zoek-events ---
voorbeeldVragen.addEventListener("change", () => {
  if (voorbeeldVragen.value) {
    zoekInput.value = voorbeeldVragen.value;
    zoekForm.requestSubmit();
  }
});

wisKnop.addEventListener("click", () => {
  zoekInput.value = "";
  voorbeeldVragen.value = "";
  wisZoekresultaten();
});

vorigeMatch.addEventListener("click", () => springNaarMatch(huidigeMatchIndex - 1));
volgendeMatch.addEventListener("click", () => springNaarMatch(huidigeMatchIndex + 1));

zoekForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const vraag = zoekInput.value.trim();
  if (!vraag) return;

  zoekSamenvatting.textContent = "Bezig met geavanceerd zoeken…";
  zoekSamenvatting.classList.remove("verborgen");

  const start = performance.now();
  const resp = await fetch(`/zoeken?q=${encodeURIComponent(vraag)}&top_k=5`);
  if (!resp.ok) {
    zoekSamenvatting.textContent = "Fout tijdens het zoeken (controleer de API-terminal).";
    return;
  }

  const data = await resp.json();
  const duurMs = Math.round(performance.now() - start);
  toonMatches(data.matches || [], vraag, duurMs);
});

// --- TOS Overzicht & korte samenvatting ---
function zetBooleanBadge(node, waarde, waarIsRisico) {
  node.className = "kenmerk-badge";
  if (waarde === true) {
    node.textContent = "Ja";
    node.classList.add(waarIsRisico ? "waarschuwing" : "ja-goed");
  } else if (waarde === false) {
    node.textContent = "Nee";
    node.classList.add(waarIsRisico ? "ja-goed" : "waarschuwing");
  } else {
    node.textContent = "Niet vermeld";
    node.classList.add("onbekend");
  }
}

function renderTosOverzicht(data) {
  overzichtSite.textContent = data.site || "Onbekende site";
  overzichtSite.classList.remove("verborgen");

  overzichtSamenvatting.textContent = data.short_summary || "Geen samenvatting beschikbaar.";
  zetBooleanBadge(overzichtDerden, data.shared_with_third_parties, true);
  zetBooleanBadge(overzichtVerwijderen, data.can_delete_account, false);

  overzichtGegevens.replaceChildren();
  const gegevens = Array.isArray(data.data_collected) ? data.data_collected : [];
  if (gegevens.length) {
    for (const item of gegevens) {
      overzichtGegevens.append(el("span", item, "gegeven-chip"));
    }
  } else {
    overzichtGegevens.append(el("span", "Geen gegevens vermeld", "gegeven-chip"));
  }

  overzichtClausules.replaceChildren();
  const clausules = Array.isArray(data.risky_clauses) ? data.risky_clauses : [];
  if (clausules.length) {
    for (const item of clausules) {
      const kaart = el("div", null, "clausule-kaart");
      kaart.append(
        el("div", item.clause || "Onbekende clausule", "clausule-titel"),
        el("p", item.why || "", "clausule-uitleg"),
      );
      overzichtClausules.append(kaart);
    }
  } else {
    overzichtClausules.append(el("p", "Geen opvallende risicovolle clausules gevonden.", "clausule-uitleg"));
  }

  overzichtJson.textContent = JSON.stringify(data, null, 2);
  toggleJsonWeergave.classList.remove("verborgen");
  overzichtInhoud.classList.remove("verborgen");
  overzichtStatus.classList.add("verborgen");
  overzichtStatus.classList.remove("fout");
}

async function laadTosOverzicht(ververs = false) {
  genereerOverzicht.disabled = true;
  genereerOverzicht.textContent = "Samenvatten…";
  overzichtStatus.textContent = "Korte samenvatting en overzicht worden gemaakt…";
  overzichtStatus.classList.remove("verborgen", "fout");

  try {
    const resp = await fetch(`/tos/overzicht?ververs=${ververs ? "true" : "false"}`);
    if (!resp.ok) {
      let melding = "Kon het TOS-overzicht niet genereren.";
      try {
        const err = await resp.json();
        if (err.detail) melding = err.detail;
      } catch {
        // Negeer parse-fouten van foutpagina's
      }
      overzichtStatus.textContent = `${melding} (Je kunt ook handmatig JSON invoeren via “JSON invoeren”.)`;
      overzichtStatus.classList.add("fout");
      return;
    }
    const data = await resp.json();
    renderTosOverzicht(data);
  } catch {
    overzichtStatus.textContent = "Netwerkfout bij ophalen van het TOS-overzicht.";
    overzichtStatus.classList.add("fout");
  } finally {
    genereerOverzicht.disabled = false;
    genereerOverzicht.textContent = "Vernieuw samenvatting";
  }
}

genereerOverzicht.addEventListener("click", () => laadTosOverzicht(true));

toggleJsonInvoer.addEventListener("click", () => {
  jsonInvoerForm.classList.toggle("verborgen");
  if (!jsonInvoerForm.classList.contains("verborgen")) {
    jsonInvoerTekst.focus();
  }
});

jsonInvoerAnnuleer.addEventListener("click", () => {
  jsonInvoerForm.classList.add("verborgen");
});

jsonInvoerVoorbeeld.addEventListener("click", () => {
  jsonInvoerTekst.value = JSON.stringify(VOORBEELD_OVERZICHT_JSON, null, 2);
});

toggleJsonWeergave.addEventListener("click", () => {
  const verborgen = overzichtJson.classList.toggle("verborgen");
  toggleJsonWeergave.textContent = verborgen ? "Bekijk JSON" : "Verberg JSON";
});

jsonInvoerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  let parsed;
  try {
    parsed = JSON.parse(jsonInvoerTekst.value);
  } catch {
    overzichtStatus.textContent = "Ongeldige JSON. Controleer de syntax van de invoer.";
    overzichtStatus.classList.remove("verborgen");
    overzichtStatus.classList.add("fout");
    return;
  }

  jsonInvoerLaden.disabled = true;
  try {
    const resp = await fetch("/tos/overzicht", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed),
    });
    if (!resp.ok) {
      overzichtStatus.textContent = "De JSON mist verplichte velden (site, data_collected, risky_clauses, short_summary).";
      overzichtStatus.classList.remove("verborgen");
      overzichtStatus.classList.add("fout");
      return;
    }
    const gevalideerd = await resp.json();
    renderTosOverzicht(gevalideerd);
    jsonInvoerForm.classList.add("verborgen");
  } finally {
    jsonInvoerLaden.disabled = false;
  }
});

laadInitieleTos();
