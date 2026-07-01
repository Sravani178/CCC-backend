from dataclasses import dataclass


@dataclass
class DashboardResponse:

    repository: dict

    metrics: dict

    generated_at: str