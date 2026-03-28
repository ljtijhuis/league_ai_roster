#!/usr/bin/env python3
"""CLI tool to generate an iRacing AI roster from league race result CSVs."""

import argparse
import json
import sys
from pathlib import Path

from league_ai_roster import generate_roster


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an iRacing AI roster from league race result CSVs."
    )
    parser.add_argument(
        "csv_folder",
        type=Path,
        help="Path to folder containing iRacing event result CSV files.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("roster.json"),
        help="Output path for roster.json (default: ./roster.json).",
    )
    parser.add_argument(
        "--months",
        type=int,
        default=3,
        help="Only include drivers active within this many months (default: 3).",
    )

    args = parser.parse_args()

    if not args.csv_folder.is_dir():
        print(f"Error: '{args.csv_folder}' is not a directory.", file=sys.stderr)
        sys.exit(1)

    csv_count = len(list(args.csv_folder.glob("*.csv")))
    if csv_count == 0:
        print(f"Error: No CSV files found in '{args.csv_folder}'.", file=sys.stderr)
        sys.exit(1)

    roster = generate_roster(args.csv_folder, months=args.months)
    driver_count = len(roster["drivers"])

    args.output.write_text(json.dumps(roster, indent="\t"), encoding="utf-8")

    print(f"Processed {csv_count} CSV file(s).")
    print(f"Generated roster with {driver_count} driver(s) -> {args.output}")


if __name__ == "__main__":
    main()
