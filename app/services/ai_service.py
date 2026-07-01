from app.llm.gemma_service import GemmaService
from app.models.ai_models import AIReportModel
from app.models.engineering_context import EngineeringContext
from app.utils.logger import logger


class AIService:
    """
    Engineering AI Service.

    Responsibilities
    ----------------
    - Build complete engineering context
    - Send context to Gemma
    - Validate AI response
    - Return AIReportModel

    Future
    ------
    - Multiple LLM providers
    - RAG
    - Prompt Versioning
    - Conversation Memory
    
    Logging
    -------
    - Tracks AI generation success/failure
    - Monitors response quality
    - Logs any fallback behavior
    """

    def __init__(self):

        self.gemma = GemmaService()

        logger.debug(
            "AIService initialized"
        )

    def execute(
        self,
        context: EngineeringContext
    ) -> AIReportModel:

        logger.info(
            "Generating AI engineering report..."
        )

        logger.debug(
            f"[AI] Context: score={context.snapshot.github.engineering_score}, "
            f"trend={context.trend.status}, "
            f"productivity={context.intelligence.productivity}"
        )

        try:

            report = self.gemma.analyze(
                context
            )

            logger.debug(
                f"[AI] Report generated: "
                f"summary_length={len(report.summary)}, "
                f"recommendations={len(report.recommendations)}"
            )

            logger.info(
                "AI report generated successfully."
            )

            return report

        except Exception as e:

            logger.error(
                f"AI generation failed: {e}"
            )

            raise