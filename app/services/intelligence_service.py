from app.models.engineering_models import EngineeringSnapshot
from app.models.intelligence_models import IntelligenceResult
from app.utils.logger import logger


class IntelligenceService:
    """
    Engineering Intelligence Engine.

    Performs deterministic analysis on the engineering
    snapshot before sending context to the LLM.

    Responsibilities
    ----------------
    - Productivity evaluation
    - Risk assessment
    - Blocker detection
    - Engineering observations
    """

    def execute(
        self,
        snapshot: EngineeringSnapshot
    ) -> IntelligenceResult:

        github = snapshot.github
        attendance = snapshot.attendance

        observations = []

        blocker_detected = False

        #
        # Attendance
        #

        if attendance.present:

            observations.append(

                f"Engineer present ({attendance.hours:.2f} hrs)."

            )

        else:

            observations.append(

                "Attendance unavailable."

            )

        #
        # GitHub Activity
        #

        if github.commits == 0:

            observations.append(

                "No commits detected."

            )

        else:

            observations.append(

                f"{github.commits} commits pushed."

            )

        if github.merged_prs > 0:

            observations.append(

                f"{github.merged_prs} PR(s) merged."

            )

        if github.open_issues > 0:

            observations.append(

                f"{github.open_issues} open issues."

            )

        #
        # Blocker Detection
        #

        if attendance.present and github.commits == 0:

            blocker_detected = True

            observations.append(

                "Possible engineering blocker detected."

            )

        blockers = []

        if blocker_detected:

            blockers.append(
                "Engineer is present but no commits were detected."
            )

        #
        # Productivity
        #

        score = github.engineering_score

        if score >= 85:

            productivity = "Excellent"

        elif score >= 70:

            productivity = "Healthy"

        elif score >= 50:

            productivity = "Moderate"

        else:

            productivity = "Needs Attention"

        #
        # Risk
        #

        if blocker_detected:

            risk_level = "High"

        elif github.open_issues >= 10:

            risk_level = "Medium"

        elif score < 50:

            risk_level = "Medium"

        else:

            risk_level = "Low"

        logger.debug(
            f"[Intelligence] Analysis: "
            f"score={score} → productivity={productivity}, "
            f"blocker={'Yes' if blocker_detected else 'No'}, "
            f"risk={risk_level}"
        )

        logger.debug(
            f"[Intelligence] Observations: {len(observations)} generated"
        )

        logger.info(
            f"Engineering intelligence generated: "
            f"productivity={productivity}, risk={risk_level}"
        )

        return IntelligenceResult(

            productivity=productivity,

            blocker_detected=blocker_detected,

            risk_level=risk_level,

            blockers=blockers,

            observations=observations

        )
