from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from pathlib import Path

from .models import RaceEntry


def _parse_lap_time(raw: str) -> float | None:
    """Parse an iRacing lap time string like '2:00.333' or '1:58.281' to seconds.

    Returns None for empty strings or zero times ('00.000').
    """
    raw = raw.strip()
    if not raw or raw == "00.000":
        return None

    if ":" in raw:
        parts = raw.split(":")
        minutes = int(parts[0])
        seconds = float(parts[1])
        return minutes * 60.0 + seconds

    val = float(raw)
    return val if val > 0 else None


def parse_race_csv(csv_path: Path) -> list[RaceEntry]:
    """Parse a single iRacing event result export file.

    iRacing exports are NOT pure CSVs. Format:
        Row 1: metadata headers (Start Time, Track, Series, Hosted Session Name)
        Row 2: metadata values
        Row 3: blank
        Row 4: data column headers
        Row 5+: data rows

    The Start Time from the metadata is used as the race date.

    Args:
        csv_path: Path to the iRacing event result CSV file.

    Returns:
        List of RaceEntry objects, one per driver in the race.
    """
    text = csv_path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()

    if len(lines) < 5:
        return []

    # --- Parse metadata section (rows 1-2) ---
    meta_headers = next(csv.reader(io.StringIO(lines[0])))
    meta_values = next(csv.reader(io.StringIO(lines[1])))
    meta = dict(zip(meta_headers, meta_values))

    start_time_str = meta.get("Start Time", "").strip()
    if start_time_str:
        race_date = datetime.fromisoformat(start_time_str.replace("Z", "+00:00"))
    else:
        race_date = datetime.now(timezone.utc)

    session_name = meta.get("Hosted Session Name", meta.get("Session Name", ""))

    # --- Find the data section (skip blank lines after metadata) ---
    data_start = 2
    while data_start < len(lines) and not lines[data_start].strip():
        data_start += 1

    if data_start >= len(lines):
        return []

    data_text = "\n".join(lines[data_start:])
    reader = csv.DictReader(io.StringIO(data_text))

    entries: list[RaceEntry] = []
    for row in reader:
        try:
            entry = RaceEntry(
                cust_id=int(row["Cust ID"]),
                name=row["Name"].strip(),
                car_id=int(row["Car ID"]),
                car_name=row["Car"].strip(),
                car_class_id=int(row["Car Class ID"]),
                car_number=row["Car #"].strip(),
                finish_pos=int(row["Fin Pos"]),
                start_pos=int(row["Start Pos"]),
                laps_comp=int(row["Laps Comp"]),
                incidents=int(row["Inc"]),
                average_lap_time_sec=_parse_lap_time(row["Average Lap Time"]),
                fastest_lap_time_sec=_parse_lap_time(row["Fastest Lap Time"]),
                race_date=race_date,
                session_name=session_name,
                field_size=0,  # filled in below
            )
            entries.append(entry)
        except (KeyError, ValueError):
            continue

    # Set field size on all entries
    field_size = len(entries)
    for entry in entries:
        entry.field_size = field_size

    return entries


def parse_csv_folder(folder: Path) -> list[RaceEntry]:
    """Parse all iRacing result CSV files in a folder.

    Args:
        folder: Path to directory containing CSV files.

    Returns:
        Flat list of all RaceEntry objects across all files.
    """
    entries: list[RaceEntry] = []
    csv_files = sorted(folder.glob("*.csv"))

    for csv_file in csv_files:
        entries.extend(parse_race_csv(csv_file))

    return entries
