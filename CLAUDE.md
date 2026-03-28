# League AI Roster

Generates iRacing AI roster files (`roster.json`) from league race result CSV exports. Used by BWRL GT3 Sprint Championship to let fans race against AI versions of league drivers.

## Tech

- Python 3.10+, standard library only (no dependencies)
- Pure functions: all core functions are input→output with no side effects
- Deterministic output: random values (pitCrewSkill, strategyRiskiness, driverAge) are seeded by cust_id

## Key Design Decisions

- iRacing CSV exports are NOT pure CSVs — they have a 2-row metadata header, a blank line, then the actual data. The parser handles this explicitly.
- Car ID → carPath mapping is maintained manually in `car_mapping.py`. When a car can't be resolved, a warning is printed and a random GT3 car is assigned.
- Driver attributes (skill, aggression, etc.) are derived from race performance data — see `roster.py:compute_attributes` for the formulas.
- All random values use `random.Random(cust_id)` for per-driver determinism across regenerations.

## Layout

- `league_ai_roster/` — importable package (models, csv_parser, roster, car_mapping)
- `generate_roster.py` — CLI entry point
- `docs/` — example CSV and roster.json for reference

## Testing

```
python generate_roster.py docs/ -o test_output.json
```

Verify output has 60 drivers, Jeff Kaufhold (P1) has highest skill, carPaths resolve for all 10 GT3 cars.
