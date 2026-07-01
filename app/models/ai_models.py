from dataclasses import dataclass
from typing import List


@dataclass
class AIReportModel:

    summary: str 

    recommendations: List[str]