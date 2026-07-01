from dataclasses import dataclass, field
from typing import List


@dataclass
class TrendModel:
    """
    Represents the productivity trend between
    the latest snapshot and the previous snapshot.
    """

    status: str

    changes: List[str] = field(default_factory=list)

    score_change: int = 0

    commit_change: int = 0

    merged_pr_change: int = 0

    issue_change: int = 0

    def to_dict(self) -> dict:
        """
        Convert TrendModel into a serializable dictionary.
        """

        return {

            "status": self.status,

            "changes": self.changes,

            "score_change": self.score_change,

            "commit_change": self.commit_change,

            "merged_pr_change": self.merged_pr_change,

            "issue_change": self.issue_change

        }