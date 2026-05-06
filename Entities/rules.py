from dataclasses import dataclass


@dataclass(frozen=True)
class TransformationRules:
    break_minutes: int
    standard_day_hours: float
    jitter_minutes: int


@dataclass(frozen=True)
class ParserRules:
    min_entry_hour: int
    max_entry_hour: int
    min_exit_hour: int
    max_exit_hour: int


TYPE_A_RULES = TransformationRules(
    break_minutes=30,
    standard_day_hours=8.0,
    jitter_minutes=5,
)

TYPE_B_RULES = TransformationRules(
    break_minutes=30,
    standard_day_hours=8.0,
    jitter_minutes=5,
)

PARSER_RULES = ParserRules(
    min_entry_hour=5,
    max_entry_hour=10,
    min_exit_hour=13,
    max_exit_hour=23,
)
