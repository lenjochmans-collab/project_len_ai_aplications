from main2 import extractive_qa_pipeline


def ask_question(query: str) -> None:
    """Run extractive QA for a query and print the best answer and supporting passage."""
    result = extractive_qa_pipeline.run(
        data={
            "embedder": {"text": query},
            "retriever": {"top_k": 5},
            "reader": {"query": query, "top_k": 3},
        }
    )
    answers = result["reader"]["answers"]
    valid_answers = [ans for ans in answers if ans.data]

    if not valid_answers:
        print("\nAnswer: No clear answer found in the YouTube Terms of Service.\n")
        return

    best = valid_answers[0]
    passage = best.document.content.strip() if best.document else "(Passage unavailable)"

    print(f"\nAnswer: {best.data} (score: {best.score:.3f})")
    print("Supporting Terms passage:")
    print(passage)
    print()


def main() -> None:
    """Interactively prompt the user for questions about YouTube Terms of Service."""
    print("YouTube Terms of Service Q&A (type 'exit' or 'quit' to stop)")
    while True:
        try:
            query = input("Question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not query:
            continue
        if query.lower() in {"exit", "quit", "q"}:
            print("Exiting.")
            break

        ask_question(query)


if __name__ == "__main__":
    main()
