from datetime import date

from app.attendance.attendance_client import AttendanceClient
from app.models.attendance_models import AttendanceRecord
from app.utils.logger import logger


class AttendanceService:
    """
    Attendance business service.

    Responsibilities
    ----------------
    - Load attendance records with caching
    - Get today's attendance
    - Lookup employee attendance
    - Calculate attendance statistics

    Data Source
    -----------
    AttendanceClient

    Caching
    -------
    Implements in-memory caching to avoid
    redundant file reads within a single request.
    """

    def __init__(
        self,
        attendance_file: str | None = None
    ):

        self.client = AttendanceClient(
            attendance_file
        )

        # In-memory cache for attendance records
        self._cache: list[AttendanceRecord] | None = None

    def _load_records_cached(
        self
    ) -> list[AttendanceRecord]:
        """
        Load attendance records with caching.
        Only reads from client once per service instance.
        """

        if self._cache is None:

            logger.debug(
                "Loading attendance records from file..."
            )

            self._cache = self.client.get_attendance()

            logger.debug(
                f"Cached {len(self._cache)} attendance records."
            )

        return self._cache

    def clear_cache(
        self
    ) -> None:
        """
        Manually clear the cache.
        Useful for testing or forcing refresh.
        """

        self._cache = None

        logger.debug(
            "Attendance cache cleared."
        )

    def get_all_records(
        self
    ) -> list[AttendanceRecord]:

        return self._load_records_cached()

    def get_today_records(
        self
    ) -> list[AttendanceRecord]:

        today = date.today().strftime("%Y-%m-%d")

        records = self._load_records_cached()

        return [

            record

            for record in records

            if record.date == today

        ]

    def get_employee_record(
        self,
        employee: str
    ) -> AttendanceRecord | None:

        employee = employee.lower()

        for record in self._load_records_cached():

            if record.employee.lower() == employee:

                return record

        return None

    def get_present_employees(
        self
    ) -> list[AttendanceRecord]:

        return [

            record

            for record in self._load_records_cached()

            if record.status.strip().lower() == "present"

        ]

    def get_absent_employees(
        self
    ) -> list[AttendanceRecord]:

        return [

            record

            for record in self._load_records_cached()

            if record.status.strip().lower() == "absent"

        ]

    def average_working_hours(
        self
    ) -> float:

        present = self.get_present_employees()

        if not present:

            return 0.0

        total = sum(

            employee.hours

            for employee in present

        )

        return round(

            total / len(present),

            2

        )

    def attendance_summary(
        self
    ) -> dict:

        records = self._load_records_cached()

        present = self.get_present_employees()

        absent = self.get_absent_employees()

        summary = {

            "total_employees": len(records),

            "present": len(present),

            "absent": len(absent),

            "average_hours": self.average_working_hours()

        }

        logger.info(

            f"Attendance Summary: {summary}"

        )

        return summary
