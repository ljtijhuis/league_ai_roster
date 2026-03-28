# League AI Roster Generator

Generate custom iRacing AI rosters from your league's race results. Drop your exported CSV files into a folder, run the script, and get a `roster.json` with AI versions of all your league drivers — complete with skill ratings derived from their real performance.

Built for the **BWRL GT3 Sprint Championship**, but works with any iRacing league that exports race results.

## How It Works

The script reads iRacing event result CSV exports, aggregates each driver's performance across all races, and generates an AI roster where driver attributes reflect real-world skill and behavior.

### Driver Attribute Derivation

| Attribute | Based On | How |
|---|---|---|
| **Skill** (55–100) | Finishing position | Average finish percentile across all races. Winning every race = 100, always last = 55. |
| **Aggression** (30–80) | Incident count | Incidents per lap, relative to all drivers. More incidents = more aggressive. |
| **Smoothness** (30–80) | Incident count | Inverse of aggression. Fewer incidents = smoother driving. |
| **Optimism** (30–70) | Position changes | Average positions gained (start pos − finish pos). Drivers who consistently move forward score higher. |
| **Pit Crew Skill** (40–70) | Random (seeded) | Deterministic random value, stable across regenerations. |
| **Strategy Riskiness** (30–70) | Random (seeded) | Deterministic random value, stable across regenerations. |
| **Age** (18–55) | Random (seeded) | Deterministic random value, stable across regenerations. |

Random attributes are seeded by the driver's iRacing customer ID, so they stay the same every time you regenerate the roster.

### Activity Filter

Only drivers who have raced within the configured time window (default: 3 months) are included. This keeps the roster fresh and avoids ghost entries from drivers who left.

## Quick Start

### Prerequisites

- Python 3.10 or newer
- iRacing race result CSV exports (download from the league results page on iRacing.com)

### Step-by-Step

1. **Export race results** — Go to your league's results on iRacing.com. For each race, click the export/download button to get the CSV file.

2. **Collect CSVs** — Put all CSV files in a single folder:
   ```
   csv_results/
   ├── eventresult_84419671_0.csv
   ├── eventresult_84419672_0.csv
   └── eventresult_84419673_0.csv
   ```

3. **Run the generator:**
   ```bash
   python generate_roster.py csv_results/ -o roster.json
   ```

4. **Install the roster in iRacing** — Copy the output to your iRacing AI rosters folder:
   ```
   Documents\iRacing\airosters\MyLeagueRoster\roster.json
   ```
   Create the `MyLeagueRoster` folder if it doesn't exist.

5. **Race!** — In iRacing, go to AI Racing and select your roster.

### CLI Options

```
python generate_roster.py <csv_folder> [-o OUTPUT] [--months MONTHS]

Arguments:
  csv_folder          Folder containing iRacing result CSV files

Options:
  -o, --output PATH   Output file path (default: roster.json)
  --months N          Activity window in months (default: 3)
```

## Integration (for Developers)

All functions are pure input→output with no side effects, designed for pipeline use:

```python
from pathlib import Path
from league_ai_roster import generate_roster

# One-liner: folder of CSVs → roster dict
roster = generate_roster(Path("./csv_results"), months=3)
```

Or step by step for custom logic:

```python
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from league_ai_roster import parse_csv_folder, summarize_drivers, build_roster
from league_ai_roster.car_mapping import DEFAULT_CAR_MAPPING

# 1. Parse all CSVs
entries = parse_csv_folder(Path("./csv_results"))

# 2. Filter to active drivers
cutoff = datetime.now(timezone.utc) - timedelta(days=90)
summaries = summarize_drivers(entries, cutoff)

# 3. Build the roster
roster = build_roster(summaries, DEFAULT_CAR_MAPPING)

# 4. Write to file
Path("roster.json").write_text(json.dumps(roster, indent="\t"))
```

### Available Functions

| Function | Input | Output |
|---|---|---|
| `parse_race_csv(path)` | Single CSV file path | `list[RaceEntry]` |
| `parse_csv_folder(path)` | Folder of CSV files | `list[RaceEntry]` |
| `summarize_drivers(entries, cutoff)` | Race entries + cutoff date | `list[DriverSummary]` |
| `build_roster(summaries, mapping)` | Driver summaries + car mapping | `dict` (roster.json) |
| `generate_roster(folder, months, mapping)` | Folder + config | `dict` (roster.json) |

## Adding New Cars

If the league introduces a new car not in the default mapping, add it to `league_ai_roster/car_mapping.py`:

```python
DEFAULT_CAR_MAPPING: dict[int, str] = {
    # ...existing entries...
    999: "newcarfoldername",  # New Car Name
}
```

The car ID comes from the `Car ID` column in the CSV. The folder name comes from `Documents\iRacing\setups\` on your machine.

If a car isn't in the mapping, a warning is printed and a random GT3 car is assigned as a fallback.
