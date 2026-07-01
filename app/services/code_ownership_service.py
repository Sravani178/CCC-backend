from pathlib import Path


class CodeOwnershipService:
    """
    Resolves likely helpers from CODEOWNERS plus local fallback ownership.
    """

    DEFAULT_OWNERSHIP = {
        "api": ["alex", "jordan"],
        "database": ["casey", "morgan"],
        "frontend": ["taylor", "sam"],
        "deployment": ["jamie", "alex"],
        "infrastructure": ["casey", "morgan"],
        "auth": ["jordan", "alex"],
        "testing": ["taylor", "sam", "jordan"],
    }

    CODEOWNERS_PATHS = [
        Path("CODEOWNERS"),
        Path(".github/CODEOWNERS"),
        Path("docs/CODEOWNERS")
    ]

    def __init__(self):

        self.ownership = dict(self.DEFAULT_OWNERSHIP)

        self._load_codeowners()

    def suggest_helper(
        self,
        blocker_text: str
    ) -> tuple[str | None, str]:

        blocker_lower = blocker_text.lower()

        for area, owners in self.ownership.items():

            normalized_area = area.lower().strip("/").replace("*", "")

            if normalized_area and normalized_area in blocker_lower and owners:

                helper = owners[0]

                return (
                    helper,
                    f"Matched '{area}' ownership from CODEOWNERS/fallback map."
                )

        return (
            None,
            ""
        )

    def _load_codeowners(self) -> None:

        for path in self.CODEOWNERS_PATHS:

            if path.exists():

                self._parse_codeowners(path)

                return

    def _parse_codeowners(
        self,
        path: Path
    ) -> None:

        with open(
            path,
            encoding="utf-8"
        ) as file:

            for line in file:

                text = line.strip()

                if not text or text.startswith("#"):

                    continue

                parts = text.split()

                if len(parts) < 2:

                    continue

                pattern = parts[0].strip("/")

                owners = [
                    owner.lstrip("@")
                    for owner in parts[1:]
                ]

                if pattern and owners:

                    self.ownership[pattern] = owners
