"""Run the lab offline with the sample CSV beside this script."""

from datetime import date
from io import BytesIO
from pathlib import Path

import pyarrow.parquet as pq

from transform import transform


def main():
    source = Path(__file__).with_name("example.csv")
    target = source.with_suffix(".parquet")
    raw = source.read_bytes()
    target.write_bytes(transform(raw))
    table = pq.read_table(target)
    assert table.to_pydict() == {
        "observation_date": [date(2026, 12, day) for day in (17, 18, 22)],
        "series_id": ["DGS10"] * 3,
        "yield_percent": [4.25, 4.27, 4.31],
    }
    # Compare the data from two independent runs, including column types.
    assert pq.read_table(BytesIO(transform(raw))).equals(table)
    zero = transform(b"date,DGS10\n2026-12-17,0\n")
    assert pq.read_table(BytesIO(zero))["yield_percent"].to_pylist() == [0.0]

    for row in ["bad-date,4", ",4", "2026-12-17,invalid", "2026-12-17,"]:
        try:
            transform(f"date,DGS10\n{row}\n".encode())
        except ValueError:
            continue
        raise AssertionError(f"Unexpectedly accepted {row!r}")

    print(table.schema.remove_metadata())
    print(table.to_pandas().to_string(index=False))
    print(f"Verified {target.name} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
