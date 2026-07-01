import requests

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.config import (
    OLLAMA_URL,
    OLLAMA_MODEL
)

from app.utils.logger import logger


class GemmaClient:
    """
    Client responsible for communicating with the local Ollama server.
    """

    def __init__(self):

        retry_strategy = Retry(
            total=3,
            backoff_factor=2,
            status_forcelist=[
                429,
                500,
                502,
                503,
                504
            ]
        )

        adapter = HTTPAdapter(
            max_retries=retry_strategy
        )

        self.session = requests.Session()

        self.session.mount(
            "http://",
            adapter
        )

        self.url = f"{OLLAMA_URL}/api/generate"

        self.model = OLLAMA_MODEL

    def generate(
        self,
        prompt: str
    ) -> str:
        """
        Send prompt to Gemma and return response text.
        """

        logger.info(
            "Sending prompt to Gemma..."
        )

        try:

            response = self.session.post(

                self.url,

                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False
                },

                timeout=(5, 120)
            )

            response.raise_for_status()

            result = response.json()

            logger.info(
                "Gemma response received."
            )

            return result["response"]

        except requests.exceptions.ConnectTimeout:

            logger.error(
                "Gemma connection timeout."
            )

            raise Exception(
                "Unable to connect to Ollama."
            )

        except requests.exceptions.ReadTimeout:

            logger.error(
                "Gemma response timeout."
            )

            raise Exception(
                "Gemma took too long to respond."
            )

        except requests.exceptions.ConnectionError:

            logger.error(
                "Ollama server is not running."
            )

            raise Exception(
                "Ollama server unavailable."
            )