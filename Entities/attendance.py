from dataclasses import dataclass
from typing import Optional

@dataclass
class AttendanceRow:
    date: str
    day_of_week: str
    start_time: str
    end_time: str
    total_hours: float
    location: Optional[str] = None
    break_minutes: int = 30
    h100: Optional[float] = None
    h125: Optional[float] = None
    h150: Optional[float] = None
    shabbat: Optional[float] = None

@dataclass
class MonthlySummary:
    total_days: int
    total_hours: float
    total_payment: Optional[float] = None