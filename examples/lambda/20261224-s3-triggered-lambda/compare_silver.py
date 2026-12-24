"""Compare the downloaded silver sample with the local reference, offline."""

from pathlib import Path

import pyarrow.parquet as pq

LAB = Path(__file__).resolve().parent


def compare(reference: Path, downloaded: Path) -> None:
    if reference.samefile(downloaded):
        raise ValueError("Choose a separate download for the silver sample.")

    expected = pq.read_table(reference)
    actual = pq.read_table(downloaded)
    # Compare the columns and their types independently of writer metadata.
    if not expected.schema.equals(actual.schema, check_metadata=False):
        raise ValueError(f"Schema mismatch. Expected {expected.schema}, got {actual.schema}")
    if not expected.equals(actual, check_metadata=False):
        raise ValueError(f"Rows differ. Expected {expected.to_pylist()}, got {actual.to_pylist()}")

    print(actual.to_pandas().to_string(index=False))
    print(f"Schema, row order and all {actual.num_rows} rows match.")
    # A different Parquet encoding can still represent the same table.
    print("Identical file bytes:", reference.read_bytes() == downloaded.read_bytes())


if __name__ == "__main__":
    compare(LAB / "example.parquet", LAB / "build/silver/example.parquet")
