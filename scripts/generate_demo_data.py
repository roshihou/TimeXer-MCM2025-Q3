"""Generate deterministic toy inputs in the same schemas as the main pipeline."""

import argparse
import csv
import math
import random
from datetime import date
from pathlib import Path


MONTH_ABBREVIATIONS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def write_csv(path, rows):
    with path.open("w", encoding="ascii", newline="") as stream:
        csv.writer(stream).writerows(rows)


def generate(output):
    output.mkdir(parents=True, exist_ok=False)
    months = [date(year, month, 1) for year in range(2016, 2022) for month in range(1, 13)]
    randomizer = random.Random(2021)
    season = [math.sin(2 * math.pi * i / 12) for i in range(len(months))]
    counts = [max(0, round(18 + 0.07 * i + 4 * s + randomizer.gauss(0, 2)))
              for i, s in enumerate(season)]
    headers = [f"{MONTH_ABBREVIATIONS[month.month - 1]}-{month.year % 100:02d}" for month in months]
    write_csv(output / "VCDB_monthly_country_event_count.csv", (
        ["Country", "Total Events", *headers], ["US", sum(counts), *counts],
    ))
    data = {
        "demo_gdp.csv": [80 + i * 0.35 + s for i, s in enumerate(season)],
        "demo_internet.csv": [50 + i * 0.22 for i in range(len(months))],
        "demo_education.csv": [9 + i * 0.03 for i in range(len(months))],
        "demo_unemployment.csv": [5 + 0.8 * s for s in season],
    }
    for file, values in data.items():
        write_csv(output / file, [("date", "value"), *zip(months, map(lambda v: round(v, 6), values))])
    (output / "SYNTHETIC_DEMO.txt").write_text(
        "All values are deterministic toy data. The VCDB-like filename is used to test the schema.\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new synthetic data directory.")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("The output directory already exists. Choose a new path.")
    generate(args.output)
    print(f"Synthetic inputs: {args.output.resolve()}")


if __name__ == "__main__":
    main()
