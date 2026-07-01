from app.llm.gemma_client import GemmaClient


def main():

    client = GemmaClient()

    print("Testing Gemma Client...\n")

    response = client.generate(

        "Say hello in one sentence."

    )

    print(response)


if __name__ == "__main__":

    main()