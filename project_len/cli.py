"""Interactieve command-line vraag-antwoordlus voor de YouTube Terms of Service."""

from lezen import vind_antwoord


def stel_vraag(vraag: str) -> None:
    """Voer de QA-pipeline uit en print het antwoord en de ondersteunende passage."""
    extractie = vind_antwoord(vraag)
    if not extractie.staat_in_tos or not extractie.antwoord:
        print("\nAntwoord: Geen duidelijk antwoord gevonden in de YouTube Terms of Service.\n")
        return

    print(f"\nAntwoord: {extractie.antwoord} (score: {extractie.score:.3f})")
    print("Ondersteunende passage:")
    print(extractie.citaat or "(Geen passage beschikbaar)")
    print()


def main() -> None:
    """Vraag interactief vragen aan de gebruiker totdat die stopt."""
    print("YouTube Terms of Service Q&A (typ 'exit' of 'quit' om te stoppen)")
    while True:
        try:
            vraag = input("Vraag: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGestopt.")
            break

        if not vraag:
            continue
        if vraag.lower() in {"exit", "quit", "q", "stop"}:
            print("Gestopt.")
            break

        stel_vraag(vraag)


if __name__ == "__main__":
    main()
