from __future__ import annotations

import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .car_mapping import DEFAULT_CAR_MAPPING, resolve_car_path
from .csv_parser import parse_csv_folder
from .models import DriverSummary, RaceEntry

# Namespace UUID for generating deterministic driver IDs from cust_id.
_NAMESPACE = uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")


def summarize_drivers(
    entries: list[RaceEntry], cutoff_date: datetime
) -> list[DriverSummary]:
    """Group race entries by driver, filter by activity, and compute summaries.

    Args:
        entries: Flat list of race entries from all parsed CSVs.
        cutoff_date: Only include drivers who raced on or after this date.

    Returns:
        List of DriverSummary sorted by average finish percentile (best first).
    """
    by_driver: dict[int, list[RaceEntry]] = {}
    for entry in entries:
        by_driver.setdefault(entry.cust_id, []).append(entry)

    summaries: list[DriverSummary] = []
    for cust_id, driver_entries in by_driver.items():
        driver_entries.sort(key=lambda e: e.race_date)
        last_entry = driver_entries[-1]

        if last_entry.race_date < cutoff_date:
            continue

        summaries.append(
            DriverSummary(
                cust_id=cust_id,
                name=last_entry.name,
                car_id=last_entry.car_id,
                car_name=last_entry.car_name,
                car_number=last_entry.car_number,
                entries=driver_entries,
                last_race_date=last_entry.race_date,
            )
        )

    summaries.sort(key=lambda s: _avg_finish_percentile(s), reverse=True)
    return summaries


def compute_attributes(
    summary: DriverSummary, all_summaries: list[DriverSummary]
) -> dict:
    """Derive iRacing AI behavioral attributes from a driver's race history.

    Attribute derivation:
        driverSkill      — average finish percentile, scaled 55–100
        driverAggression — incidents per lap, scaled 30–80 (more inc = higher)
        driverOptimism   — avg positions gained (start - finish), scaled 30–70
        driverSmoothness — inverse of inc/lap, scaled 30–80 (fewer inc = higher)
        pitCrewSkill     — deterministic random 40–70 (seeded by cust_id)
        strategyRiskiness— deterministic random 30–70 (seeded by cust_id)
        driverAge        — deterministic random 18–55 (seeded by cust_id)

    Args:
        summary: The driver to compute attributes for.
        all_summaries: All active drivers (used for relative ranking).

    Returns:
        Dict with the 7 attribute keys and integer values (0-100).
    """
    # --- Skill: average finish percentile → 55-100 ---
    pct = _avg_finish_percentile(summary)
    driver_skill = _scale(pct, 0.0, 1.0, 55, 100)

    # --- Aggression: incidents per lap → 30-80 ---
    inc_per_lap = _avg_incidents_per_lap(summary)
    all_inc = [_avg_incidents_per_lap(s) for s in all_summaries]
    min_inc, max_inc = min(all_inc), max(all_inc)
    if max_inc > min_inc:
        inc_norm = (inc_per_lap - min_inc) / (max_inc - min_inc)
    else:
        inc_norm = 0.5
    driver_aggression = _scale(inc_norm, 0.0, 1.0, 30, 80)

    # --- Smoothness: inverse of inc/lap → 30-80 ---
    driver_smoothness = _scale(1.0 - inc_norm, 0.0, 1.0, 30, 80)

    # --- Optimism: average positions gained → 30-70 ---
    pos_gain = _avg_position_gain(summary)
    all_gains = [_avg_position_gain(s) for s in all_summaries]
    min_gain, max_gain = min(all_gains), max(all_gains)
    if max_gain > min_gain:
        gain_norm = (pos_gain - min_gain) / (max_gain - min_gain)
    else:
        gain_norm = 0.5
    driver_optimism = _scale(gain_norm, 0.0, 1.0, 30, 70)

    # --- Seeded random attributes (stable across regenerations) ---
    rng = random.Random(summary.cust_id)
    pit_crew_skill = rng.randint(40, 70)
    strategy_riskiness = rng.randint(30, 70)
    driver_age = rng.randint(18, 55)

    return {
        "driverSkill": driver_skill,
        "driverAggression": driver_aggression,
        "driverOptimism": driver_optimism,
        "driverSmoothness": driver_smoothness,
        "pitCrewSkill": pit_crew_skill,
        "strategyRiskiness": strategy_riskiness,
        "driverAge": driver_age,
    }


def build_roster(
    summaries: list[DriverSummary],
    car_mapping: dict[int, str] | None = None,
) -> dict:
    """Build a complete iRacing AI roster dict from driver summaries.

    Args:
        summaries: Active driver summaries (from summarize_drivers).
        car_mapping: Car ID → carPath mapping. Defaults to DEFAULT_CAR_MAPPING.

    Returns:
        Dict in iRacing roster.json format: {"drivers": [...]}.
    """
    mapping = car_mapping if car_mapping is not None else DEFAULT_CAR_MAPPING

    drivers = []
    for idx, summary in enumerate(summaries):
        attrs = compute_attributes(summary, summaries)

        car_path, resolved = resolve_car_path(
            summary.car_id, summary.car_name, mapping
        )
        if not resolved:
            # Pick a random car from the mapping for unresolved cars
            rng = random.Random(summary.cust_id + 1)
            fallback_path = rng.choice(list(mapping.values()))
            print(
                f"WARNING: Unknown car path for '{summary.car_name}' "
                f"(ID {summary.car_id}). Using '{fallback_path}'. "
                f"Add this car to the mapping.",
                file=sys.stderr,
            )
            car_path = fallback_path

        # Deterministic UUID from cust_id
        driver_id = str(uuid.uuid5(_NAMESPACE, str(summary.cust_id)))

        driver = {
            "driverName": summary.name,
            "carDesign": "2,111111,ffffff,000000",
            "carNumber": summary.car_number,
            "suitDesign": "2,111111,ffffff,000000",
            "helmetDesign": "2,111111,ffffff,000000",
            "carPath": car_path,
            "carId": summary.car_id,
            "sponsor1": 0,
            "sponsor2": 0,
            "numberDesign": "0,0,,,",
            "driverSkill": attrs["driverSkill"],
            "driverAggression": attrs["driverAggression"],
            "driverOptimism": attrs["driverOptimism"],
            "driverSmoothness": attrs["driverSmoothness"],
            "pitCrewSkill": attrs["pitCrewSkill"],
            "strategyRiskiness": attrs["strategyRiskiness"],
            "driverAge": attrs["driverAge"],
            "id": driver_id,
            "rowIndex": idx,
        }
        drivers.append(driver)

    return {"drivers": drivers}


def generate_roster(
    csv_folder: Path,
    months: int = 3,
    car_mapping: dict[int, str] | None = None,
) -> dict:
    """High-level convenience: folder of CSVs → roster dict.

    Args:
        csv_folder: Path to directory containing iRacing result CSV exports.
        months: Only include drivers active within this many months.
        car_mapping: Optional car ID → carPath override.

    Returns:
        Dict in iRacing roster.json format.
    """
    entries = parse_csv_folder(csv_folder)
    cutoff = datetime.now(timezone.utc) - timedelta(days=months * 30)
    summaries = summarize_drivers(entries, cutoff)
    return build_roster(summaries, car_mapping)


# --- Internal helpers ---


def _avg_finish_percentile(summary: DriverSummary) -> float:
    """Average finish percentile across all races (1.0 = always first)."""
    if not summary.entries:
        return 0.0
    percentiles = []
    for e in summary.entries:
        if e.field_size > 1:
            percentiles.append((e.field_size - e.finish_pos) / (e.field_size - 1))
        else:
            percentiles.append(1.0)
    return sum(percentiles) / len(percentiles)


def _avg_incidents_per_lap(summary: DriverSummary) -> float:
    """Average incidents per lap across all races."""
    total_inc = 0
    total_laps = 0
    for e in summary.entries:
        total_inc += e.incidents
        total_laps += e.laps_comp
    return total_inc / total_laps if total_laps > 0 else 0.0


def _avg_position_gain(summary: DriverSummary) -> float:
    """Average positions gained (positive = gained, negative = lost)."""
    if not summary.entries:
        return 0.0
    gains = [e.start_pos - e.finish_pos for e in summary.entries]
    return sum(gains) / len(gains)


def _scale(value: float, in_min: float, in_max: float, out_min: int, out_max: int) -> int:
    """Linearly scale a value from [in_min, in_max] to [out_min, out_max], clamped."""
    if in_max == in_min:
        return (out_min + out_max) // 2
    normalized = (value - in_min) / (in_max - in_min)
    normalized = max(0.0, min(1.0, normalized))
    return round(out_min + normalized * (out_max - out_min))
