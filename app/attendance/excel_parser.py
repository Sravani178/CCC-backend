from pathlib import Path
from datetime import datetime

from openpyxl import load_workbook

from app.models.attendance_models import AttendanceRecord
from app.utils.logger import logger


class AttendanceExcelParser:
    """
    Production-ready ERP Attendance Excel Parser.

    Supports multiple ERP export formats through
    configurable header aliases.

    Converts ERP work duration (HH:MM) into float hours.
    """

    COLUMN_ALIASES = {
        "employee": [
            "Employee",
            "Employee Name",
            "Name"
        ],
        "date": [
            "Date",
            "Attendance Date"
        ],
        "check_in": [
            "Check In",
            "InTime",
            "Punch In",
            "Login Time"
        ],
        "check_out": [
            "Check Out",
            "OutTime",
            "Punch Out",
            "Logout Time"
        ],
        "hours": [
            "Hours",
            "Work Dur.",
            "Working Hours",
            "Total Hours"
        ],
        "status": [
            "Status",
            "Attendance Status"
        ]
    }

    REQUIRED_FIELDS = [
        "employee",
        "check_in",
        "check_out",
        "hours",
        "status"
    ]

    def parse(
        self,
        file_path: str
    ) -> list[AttendanceRecord]:

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Attendance file not found: {file_path}"
            )

        logger.info(
            f"Reading attendance file: {file_path}"
        )

        workbook = load_workbook(
            filename=path,
            data_only=True
        )

        sheet = workbook.active

        headers = [
            str(cell.value).strip()
            if cell.value is not None else ""
            for cell in sheet[1]
        ]

        logger.info(
            f"Detected ERP headers: {headers}"
        )

        column_map = self._build_column_map(headers)

        missing = [

            field

            for field in self.REQUIRED_FIELDS

            if field not in column_map

        ]

        if missing:

            raise ValueError(

                f"Missing required ERP columns: {', '.join(missing)}"

            )

        records = []

        for row in sheet.iter_rows(

            min_row=2,

            values_only=True

        ):

            if all(value is None for value in row):

                continue

            try:

                employee = row[
                    column_map["employee"]
                ]

                check_in = row[
                    column_map["check_in"]
                ]

                check_out = row[
                    column_map["check_out"]
                ]

                hours = row[
                    column_map["hours"]
                ]

                status = row[
                    column_map["status"]
                ]

                #
                # Date is optional in ERP export
                #

                if "date" in column_map:

                    attendance_date = row[
                        column_map["date"]
                    ]

                else:

                    attendance_date = datetime.now().strftime(
                        "%Y-%m-%d"
                    )

                if isinstance(attendance_date, datetime):

                    attendance_date = attendance_date.strftime(
                        "%Y-%m-%d"
                    )

                if isinstance(check_in, datetime):

                    check_in = check_in.strftime(
                        "%H:%M"
                    )

                if isinstance(check_out, datetime):

                    check_out = check_out.strftime(
                        "%H:%M"
                    )

                working_hours = self._convert_duration(
                    hours
                )

                status_text = "" if status is None else str(status).strip()

                employee_text = "" if employee is None else str(employee).strip()

                record = AttendanceRecord(

                    employee=employee_text,

                    date=str(attendance_date),

                    check_in=None if check_in is None else str(check_in).strip(),

                    check_out=None if check_out is None else str(check_out).strip(),

                    hours=working_hours,

                    status=status_text

                )

                records.append(record)

            except Exception as error:

                logger.warning(

                    f"Skipping attendance row: {error}"

                )

        logger.info(

            f"{len(records)} attendance records parsed."

        )

        return records

    def _build_column_map(
        self,
        headers: list[str]
    ) -> dict:

        mapping = {}

        for field, aliases in self.COLUMN_ALIASES.items():

            for alias in aliases:

                if alias in headers:

                    mapping[field] = headers.index(alias)

                    break

        return mapping

    def _convert_duration(
        self,
        value
    ) -> float:

        if value is None:

            return 0.0

        if isinstance(value, (int, float)):

            return float(value)

        text = str(value).strip()

        if ":" not in text:

            try:

                return float(text)

            except ValueError:

                return 0.0

        try:

            parts = text.split(":")

            if len(parts) == 2:

                hours, minutes = parts

                seconds = 0

            elif len(parts) == 3:

                hours, minutes, seconds = parts

            else:

                return 0.0

            return round(

                int(hours) + int(minutes) / 60 + int(seconds) / 3600,

                2

            )

        except Exception:

            return 0.0
