from __future__ import annotations

import re

# Car ID → iRacing internal folder name.
# Built from matching iRacing CSV car names to Documents/iRacing/setups/ folder names.
# Extend this dict when new cars are added to the league.
DEFAULT_CAR_MAPPING: dict[int, str] = {
    132: "bmwm4gt3",             # BMW M4 GT3 EVO
    133: "lamborghinievogt3",    # Lamborghini Huracán GT3 EVO
    156: "mercedesamggt3",       # Mercedes-AMG GT3 2020
    169: "porsche992rgt3",       # Porsche 911 GT3 R (992)
    173: "ferrari296gt3",        # Ferrari 296 GT3
    184: "chevyvettez06rgt3",    # Chevrolet Corvette Z06 GT3.R
    185: "fordmustanggt3",       # Ford Mustang GT3
    188: "mclaren720sgt3",       # McLaren 720S GT3 EVO
    194: "acuransxevo22gt3",     # Acura NSX GT3 EVO 22
    206: "amvantageevogt3",      # Aston Martin Vantage GT3 EVO
}


def resolve_car_path(
    car_id: int, car_name: str, mapping: dict[int, str] | None = None
) -> tuple[str, bool]:
    """Resolve a car ID to its iRacing folder path.

    Returns:
        A tuple of (car_path, resolved) where resolved is True if the car was
        found in the mapping, False if a best-guess normalization was used.
    """
    lookup = mapping if mapping is not None else DEFAULT_CAR_MAPPING

    if car_id in lookup:
        return lookup[car_id], True

    # Best-effort: strip non-alphanumeric, lowercase
    guess = re.sub(r"[^a-z0-9]", "", car_name.lower())
    return guess, False
