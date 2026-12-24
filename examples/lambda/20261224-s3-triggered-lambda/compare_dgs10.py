"""Check downloaded DGS10 snapshots offline, independently of transform.py."""

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

BUILD = Path(__file__).resolve().parent / "build"


def compare(bronze: Path, silver: Path):
    # A date identifies one observation in this single-series dataset.
    observations = {}
    with bronze.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["date", "DGS10"]:
            raise ValueError("Expected date,DGS10")
        for row in reader:
            day = date.fromisoformat(row["date"])
            if day in observations or None in row or row["DGS10"] is None:
                raise ValueError(f"Duplicate or malformed bronze row for {day}")
            rate = row["DGS10"].strip()
            observations[day] = Decimal(rate) if rate else None

    expected = sorted((d, v) for d, v in observations.items() if v is not None)
    table = pq.read_table(silver)
    if (table.column_names != ["observation_date", "series_id", "yield_percent"]
            or table.schema.types != [pa.date32(), pa.large_string(), pa.float64()]):
        raise ValueError(f"Unexpected silver schema: {table.schema}")
    if not expected or len(expected) != table.num_rows:
        raise ValueError(f"Expected {len(expected)} usable rows, found {table.num_rows}")

    for (day, rate), row in zip(expected, table.to_pylist(), strict=True):
        if (row["observation_date"] != day or row["series_id"] != "DGS10"
                or row["yield_percent"] is None or not rate.is_finite()
                or Decimal(str(row["yield_percent"])) != rate):
            raise ValueError(f"Expected {day} DGS10 {rate}, found {row}")

    print(f"Bronze: {len(observations):,}, blanks: {len(observations)-len(expected):,}")
    print(f"All {table.num_rows:,} silver dates and yields match in order.")
    print(f"First: {expected[0][0]} {expected[0][1]}%, last: {expected[-1][0]} {expected[-1][1]}%")
    before, after = bronze.stat().st_size, silver.stat().st_size
    print(f"{before:,} to {after:,} bytes, reduction: {1-after/before:.2%}")


if __name__ == "__main__":
    compare(BUILD / "bronze/DGS10.csv", BUILD / "silver/DGS10.parquet")
