from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RaceEntry:
    """A single driver's result in a single race."""

    cust_id: int
    name: str
    car_id: int
    car_name: str
    car_class_id: int
    car_number: str
    finish_pos: int
    start_pos: int
    laps_comp: int
    incidents: int
    average_lap_time_sec: float | None
    fastest_lap_time_sec: float | None
    race_date: datetime
    session_name: str
    field_size: int


@dataclass
class DriverSummary:
    """Aggregated data for a driver across multiple races."""

    cust_id: int
    name: str
    car_id: int
    car_name: str
    car_number: str
    entries: list[RaceEntry] = field(default_factory=list)
    last_race_date: datetime = field(default_factory=lambda: datetime.min)
