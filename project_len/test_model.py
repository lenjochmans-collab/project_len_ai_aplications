import json
import os
import re
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = os.environ.get("TOS_API_URL", "http://127.0.0.1:8000")
OVERLAP_DREMPEL = 0.70  # Minimale woord-overlapscore (0..1) om te slagen


def api_request(path: str, method: str = "GET", payload: dict | None = None) -> dict:
    url = f"{BASE_URL}{path}"
    data = None
    headers = {}

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} op {path}: {body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"Kan niet verbinden met {BASE_URL}. Start eerst de backend-server of zet TOS_API_URL."
        ) from e


# Testcases: 'verwacht_tekst' is telkens een letterlijk deel uit de tos_tekst
TEST_CASES = [
    {
        "naam": "Risky TOS",
        "tos_naam": "risky-example.com",
        "tos_tekst": (
            "Terms of Service for risky-example.com. "
            "We collect your email address, IP address, and precise GPS location. "
            "We share your personal data with third-party advertisers and partners. "
            "Accounts cannot be deleted once created, and you grant us a perpetual, "
            "worldwide, royalty-free unlimited license to all content you upload."
        ),
        "verwacht_overzicht": (
            "This service collects personal data such as email and location. "
            "It shares data with third parties and does not allow account deletion."
        ),
        "verwacht_overzicht_values": {
            "shared_with_third_parties": True,
            "can_delete_account": False,
            "data_collected_bevat": [["e-mail", "email"], ["locatie", "location"]],
            "min_risky_clauses": 1,
        },
        "vragen": [
            {
                "vraag": "What personal data do you collect?",
                "verwacht_tekst": "We collect your email address, IP address, and precise GPS location.",
            },
            {
                "vraag": "Do you share my data with third parties?",
                "verwacht_tekst": "We share your personal data with third-party advertisers and partners.",
            },
            {
                "vraag": "Can I delete my account?",
                "verwacht_tekst": "Accounts cannot be deleted once created",
            },
        ],
    },
    {
        "naam": "Safe TOS",
        "tos_naam": "safe-example.org",
        "tos_tekst": (
            "Terms of Service for safe-example.org. "
            "We only collect your username and email address to authenticate your session. "
            "We never sell or share your data with third parties. "
            "You can permanently delete your account and all associated data at any time from settings."
        ),
        "verwacht_overzicht": (
            "This service collects a username and email address for authentication. "
            "It does not share data with third parties and allows account deletion."
        ),
        "verwacht_overzicht_values": {
            "shared_with_third_parties": False,
            "can_delete_account": True,
            "data_collected_bevat": [["e-mail", "email"]],
            "min_risky_clauses": 0,
        },
        "vragen": [
            {
                "vraag": "How can I delete my account?",
                "verwacht_tekst": "You can permanently delete your account and all associated data at any time from settings.",
            },
            {
                "vraag": "Is data sold to third parties?",
                "verwacht_tekst": "We never sell or share your data with third parties.",
            },
        ],
    },
]


def aantal_zinnen(tekst: str) -> int:
    zinnen = re.findall(r"[^.!?]+[.!?]", tekst)
    return len(zinnen)


def tokenize(tekst: str) -> set[str]:
    return set(re.findall(r"\b\w+\b", tekst.lower()))


def bereken_woord_overlap(verwacht_tekst: str, gevonden_tekst: str) -> float:
    """Bereken overlap: overlappende unieke woorden / verwachte unieke woorden."""
    verwacht_woorden = tokenize(verwacht_tekst)
    gevonden_woorden = tokenize(gevonden_tekst)

    if not verwacht_woorden:
        return 0.0

    overlap = verwacht_woorden & gevonden_woorden
    return round(len(overlap) / len(verwacht_woorden), 2)


def print_tabel(titel: str, kolommen: list[tuple[str, str, int]], rijen: list[dict]) -> None:
    lijn = "+-" + "-+-".join("-" * breedte for _, _, breedte in kolommen) + "-+"
    header = "| " + " | ".join(f"{naam:<{breedte}}" for naam, _, breedte in kolommen) + " |"

    print(f"\n=== {titel} ===")
    print(lijn)
    print(header)
    print(lijn)

    for rij in rijen:
        gewikkelde_kolommen = []
        for _, sleutel, breedte in kolommen:
            waarde = " ".join(str(rij.get(sleutel, "")).split())
            regels = textwrap.wrap(waarde, width=breedte) or [""]
            gewikkelde_kolommen.append(regels)

        max_regels = max(len(r) for r in gewikkelde_kolommen)
        for i in range(max_regels):
            cellen = []
            for idx, (_, _, breedte) in enumerate(kolommen):
                tekst = gewikkelde_kolommen[idx][i] if i < len(gewikkelde_kolommen[idx]) else ""
                cellen.append(f"{tekst:<{breedte}}")
            print("| " + " | ".join(cellen) + " |")
        print(lijn)


def test_tos_zoeken_en_markering(case: dict) -> list[dict]:
    """Tabel 1: test top-passage retrieval + gemarkeerde tekst tegen een deel van de TOS."""
    rijen = []
    tos_tekst = case["tos_tekst"]

    for q in case["vragen"]:
        vraag = q["vraag"]
        verwacht = q["verwacht_tekst"]

        query = urllib.parse.urlencode({"q": vraag, "top_k": 5})
        resp = api_request(f"/zoeken?{query}")
        matches = resp.get("matches", [])

        if not matches:
            rijen.append(
                {
                    "case": case["naam"],
                    "vraag": vraag,
                    "verwacht": verwacht,
                    "uitkomst": "(geen matches teruggekregen)",
                    "score": "0.00",
                    "status": "FAIL",
                }
            )
            continue

        # Haal de gemarkeerde tekst op via start/end indices (of val terug op match['tekst'])
        kandidaten = []
        for m in matches:
            start = m.get("start")
            end = m.get("end")
            if isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(tos_tekst):
                gemarkeerd = tos_tekst[start:end]
            else:
                gemarkeerd = m.get("tekst", "")
            kandidaten.append((bereken_woord_overlap(verwacht, gemarkeerd), gemarkeerd))

        beste_score, beste_tekst = max(kandidaten, key=lambda x: x[0])

        rijen.append(
            {
                "case": case["naam"],
                "vraag": vraag,
                "verwacht": verwacht,
                "uitkomst": beste_tekst,
                "score": f"{beste_score:.2f}",
                "status": "OK" if beste_score >= OVERLAP_DREMPEL else "FAIL",
            }
        )

    return rijen


def test_task_specifiek_overzicht(case: dict, overzicht: dict) -> list[dict]:
    """Vergelijk de tekstuitvoer van het task-specifieke model."""
    verwachte_tekst = case["verwacht_overzicht"]
    raw_summary = overzicht.get("short_summary")
    is_text = isinstance(raw_summary, str) and bool(raw_summary.strip())
    gegenereerde_tekst = raw_summary.strip() if isinstance(raw_summary, str) else ""

    score = bereken_woord_overlap(verwachte_tekst, gegenereerde_tekst)
    zinnen = aantal_zinnen(gegenereerde_tekst)

    heeft_meerdere_zinnen = 2 <= zinnen <= 3

    geslaagd = is_text and heeft_meerdere_zinnen and score >= OVERLAP_DREMPEL

    return [
        {
            "case": case["naam"],
            "controle": "Task-specifiek tekstoverzicht",
            "verwacht": verwachte_tekst,
            "uitkomst": gegenereerde_tekst or "(leeg)",
            "score": f"{score:.2f}",
            "status": "OK" if geslaagd else "FAIL",
        },
        {
            "case": case["naam"],
            "controle": "Aantal zinnen",
            "verwacht": "tussen 2 en 3 zinnen",
            "uitkomst": f"{zinnen} zin(nen)",
            "score": "1.00" if heeft_meerdere_zinnen else "0.00",
            "status": "OK" if heeft_meerdere_zinnen else "FAIL",
        },
    ]


def run_tests() -> None:
    tos_rijen: list[dict] = []
    task_rijen: list[dict] = []

    for case in TEST_CASES:
        api_request(
            "/tos",
            method="POST",
            payload={"tekst": case["tos_tekst"], "naam": case["tos_naam"]},
        )

        # Tabel 1: TOS top-matches & gemarkeerde tekst
        tos_rijen.extend(test_tos_zoeken_en_markering(case))

        # Tabel 2: Task-specifiek model (/tos/overzicht)
        overzicht = api_request("/tos/overzicht?ververs=true")
        task_rijen.extend(test_task_specifiek_overzicht(case, overzicht))

    tos_kolommen = [
        ("Case", "case", 12),
        ("Vraag", "vraag", 34),
        ("Verwacht (deel uit TOS)", "verwacht", 45),
        ("Gemarkeerde Uitkomst", "uitkomst", 50),
        ("Score", "score", 6),
        ("Status", "status", 6),
    ]
    print_tabel("TABEL 1: TOS Zoeken & Gemarkeerde Tekst (Top-passages)", tos_kolommen, tos_rijen)

    task_kolommen = [
        ("Case", "case", 12),
        ("Controle", "controle", 30),
        ("Verwacht", "verwacht", 34),
        ("Uitkomst", "uitkomst", 55),
        ("Score", "score", 6),
        ("Status", "status", 6),
    ]
    print_tabel("TABEL 2: Task-specifiek Model (/tos/overzicht)", task_kolommen, task_rijen)

    alle_rijen = tos_rijen + task_rijen
    totaal = len(alle_rijen)
    geslaagd = sum(1 for r in alle_rijen if r["status"] == "OK")
    print(f"\nTotaal resultaat: {geslaagd}/{totaal} checks geslaagd.")
    if geslaagd != totaal:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()