import json
import re

from app.llm.gemma_client import GemmaClient
from app.llm.prompts import build_engineering_prompt

from app.models.ai_models import AIReportModel
from app.models.engineering_context import EngineeringContext

from app.utils.logger import logger


class GemmaService:
    """
    Service responsible for interacting with the local Gemma model.
    
    Features
    --------
    - Robust JSON parsing with fallback strategies
    - Automatic JSON recovery for common formatting issues
    - Graceful degradation when Gemma output cannot be parsed
    """

    def __init__(self):

        self.client = GemmaClient()

    def analyze(
        self,
        context: EngineeringContext
    ) -> AIReportModel:

        logger.info(
            "Generating engineering AI report..."
        )

        prompt = build_engineering_prompt(
            context
        )

        response = self.client.generate(
            prompt
        )

        logger.info(
            "Gemma response received."
        )

        return self._parse_response(
            response
        )

    def _extract_json_from_text(
        self,
        text: str
    ) -> str | None:
        """
        Attempt to extract JSON from text that may contain extra content.
        Handles cases where Gemma wraps JSON in markdown or extra text.
        """

        # Try to find JSON object in the text
        json_match = re.search(
            r'\{[\s\S]*\}',
            text
        )

        if json_match:

            return json_match.group(0)

        return None

    def _parse_response(
        self,
        response: str
    ) -> AIReportModel:

        try:

            # Attempt direct JSON parse
            data = json.loads(response)

            logger.debug(
                "Gemma JSON parsed successfully on first attempt."
            )

            return self._build_report_from_data(
                data
            )

        except json.JSONDecodeError as e:

            logger.warning(
                f"Direct JSON parse failed: {e}"
            )

            # Try to extract JSON from text
            extracted_json = self._extract_json_from_text(
                response
            )

            if extracted_json:

                try:

                    data = json.loads(
                        extracted_json
                    )

                    logger.info(
                        "JSON recovered from response text."
                    )

                    return self._build_report_from_data(
                        data
                    )

                except json.JSONDecodeError as e2:

                    logger.warning(
                        f"Extracted JSON still invalid: {e2}"
                    )

            # Fallback: extract text content
            logger.warning(
                "Could not parse JSON. Using text fallback."
            )

            return self._build_report_from_text(
                response
            )

        except Exception as error:

            logger.exception(
                f"Unexpected error parsing Gemma response: {error}"
            )

            return self._default_report()

    def _build_report_from_data(
        self,
        data: dict
    ) -> AIReportModel:
        """
        Build AIReportModel from parsed JSON data.
        """

        summary = str(
            data.get(
                "summary",
                ""
            )
        ).strip()

        recommendations = data.get(
            "recommendations",
            []
        )

        if not isinstance(
            recommendations,
            list
        ):
            recommendations = []

        recommendations = [

            str(item).strip()

            for item in recommendations

            if str(item).strip()

        ]

        logger.info(
            f"Report parsed: {len(recommendations)} recommendations."
        )

        return AIReportModel(

            summary=summary,

            recommendations=recommendations

        )

    def _build_report_from_text(
        self,
        text: str
    ) -> AIReportModel:
        """
        Build AIReportModel from raw text when JSON fails.
        Extracts summary and recommendation-like lines.
        """

        lines = [
            line.strip()
            for line in text.split('\n')
            if line.strip()
        ]

        summary = lines[0] if lines else "Engineering analysis completed."

        # Look for lines that might be recommendations
        recommendations = [
            line.lstrip('- ').lstrip('* ')
            for line in lines[1:5]
            if line.strip() and len(line) > 10
        ]

        logger.info(
            "Extracted fallback report from text."
        )

        return AIReportModel(

            summary=summary,

            recommendations=recommendations if recommendations else [
                "Review Gemma output for detailed analysis."
            ]

        )

    def _default_report(
        self
    ) -> AIReportModel:
        """
        Return default report when all parsing fails.
        """

        logger.warning(
            "Returning default report due to parsing failure."
        )

        return AIReportModel(

            summary=(
                "Engineering metrics collected successfully. "
                "AI analysis unavailable due to parsing error. "
                "Please review Gemma output manually."
            ),

            recommendations=[

                "Verify Gemma server is running properly.",

                "Check Gemma model output format.",

                "Review GitHub activity manually.",

                "Review attendance records.",

            ]

        )