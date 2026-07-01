from dataclasses import dataclass
from typing import Optional


@dataclass
class AttendanceRecord:
    """
    Represents attendance for a single engineer
    on a single working day.
    """

    employee: str

    date: str

    check_in: Optional[str]

    check_out: Optional[str]

    hours: float

    status: str

    def to_dict(self) -> dict:

        return {

            "employee": self.employee,

            "date": self.date,

            "check_in": self.check_in,

            "check_out": self.check_out,

            "hours": self.hours,

            "status": self.status

        }