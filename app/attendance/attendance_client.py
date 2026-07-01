from pathlib import Path

from app.attendance.excel_parser import AttendanceExcelParser
from app.models.attendance_models import AttendanceRecord
from app.utils.logger import logger

from pathlib import Path
class AttendanceClient:
    """
    Attendance data source.

    Current Source
    --------------
    ERP Excel Export (.xlsx)

    Future Sources
    --------------
    - REST API
    - CSV Export
    - Database

    Other services should never know where
    attendance data comes from.
    """
    BASE_DIR = Path(__file__).resolve().parents[1]
    DEFAULT_DIRECTORY = BASE_DIR / "storage" / "attendance"

    def __init__(
        self,
        attendance_file: str | None = None
    ):

        self.parser = AttendanceExcelParser()

        self.attendance_file = attendance_file

    def get_attendance(self) -> list[AttendanceRecord]:
        """
        Load attendance records.

        Returns
        -------
        list[AttendanceRecord]
        """

        file_path = self._resolve_file()

        logger.info(
            f"Loading attendance from {file_path}"
        )

        records = self.parser.parse(
            str(file_path)
        )

        logger.info(
            f"Attendance records loaded: {len(records)}"
        )

        return records

    def _resolve_file(self) -> Path:
        """
        Resolve attendance file.

        Priority

        1. Explicit file passed by caller
        2. Latest Excel inside storage/attendance
        """

        #
        # Caller provided a file
        #

        if self.attendance_file:

            path = Path(self.attendance_file)

            if not path.exists():

                raise FileNotFoundError(

                    f"Attendance file not found: {path}"

                )

            return path

        #
        # Search default directory
        #

        if not self.DEFAULT_DIRECTORY.exists():

            raise FileNotFoundError(

                "Attendance directory does not exist."

            )

        excel_files = sorted(

            self.DEFAULT_DIRECTORY.glob("*.xlsx")

        )

        if len(excel_files) == 0:

            raise FileNotFoundError(

                "No attendance Excel files found."

            )

        #
        # Return newest file
        #

        return excel_files[-1]