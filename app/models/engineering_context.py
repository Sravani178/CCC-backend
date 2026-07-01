from dataclasses import dataclass, field
from datetime import datetime

from app.models.engineering_models import EngineeringSnapshot
from app.models.intelligence_models import IntelligenceResult
from app.models.trend_models import TrendModel


@dataclass
class EngineeringContext:
    """
    Complete engineering context supplied to the AI layer.

    Every AI capability should consume this object.
    """

    snapshot: EngineeringSnapshot

    trend: TrendModel

    intelligence: IntelligenceResult

    generated_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )