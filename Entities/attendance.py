from dataclasses import dataclass
from typing import Optional
import datetime

@dataclass(frozen=True)
class AttendanceRow:
    date: str
    day_of_week: str
    start_time: datetime.time
    end_time: datetime.time
    total_hours: float
    location: Optional[str] = None
    break_minutes: int = 30
    h100: Optional[float] = None
    h125: Optional[float] = None
    h150: Optional[float] = None
    shabbat: Optional[float] = None

    def __post_init__(self) -> None:
        if self.end_time <= self.start_time:
            raise ValueError(f"exit {self.end_time} must be after entry {self.start_time}")

@dataclass(frozen=True)
class MonthlySummary:
    total_days: int
    total_hours: float
    total_payment: Optional[float] = None