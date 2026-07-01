from dataclasses import dataclass, field


@dataclass
class IntelligenceResult:
    """
    Result produced by the deterministic
    Engineering Intelligence Engine.
    """

    productivity: str

    risk_level: str

    blocker_detected: bool = False

    blockers: list[str] = field(default_factory=list)

    observations: list[str] = field(default_factory=list)

    def to_dict(self):

        return {

            "productivity": self.productivity,

            "blocker_detected": self.blocker_detected,

            "blockers": self.blockers,

            "risk_level": self.risk_level,

            "observations": self.observations

        }


IntelligenceModel = IntelligenceResult
