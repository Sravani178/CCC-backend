from app.llm.gemma_client import (
    GemmaClient
)


def main():

    print(
        "Testing Gemma API..."
    )

    client = GemmaClient()

    prompt = """
    You are a productivity assistant.

    Repository Metrics:

    Commits: 6
    Pull Requests: 2
    Issues: 3

    Provide a short productivity summary.
    """

    response = client.generate(
        prompt
    )

    print("\nMODEL RESPONSE:\n")

    print(response)


if __name__ == "__main__":
    main()