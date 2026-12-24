"""Turn a bronze DGS10 CSV into a complete silver Parquet snapshot."""

from io import BytesIO

import numpy as np
import pandas as pd


def transform(raw: bytes) -> bytes:
    """Return just the Parquet bytes for the existing lab checks."""
    body, _, _ = transform_with_counts(raw)
    return body


def transform_with_counts(raw: bytes) -> tuple[bytes, int, int]:
    """Return the Parquet snapshot, input row count and output row count."""
    # Keep blanks distinct from other text, such as an invalid rate of "N/A".
    data = pd.read_csv(BytesIO(raw), dtype=str, keep_default_na=False)
    if list(data.columns) != ["date", "DGS10"]:
        raise ValueError("Expected date,DGS10")

    dates = pd.to_datetime(data["date"], format="%Y-%m-%d", errors="raise")
    if dates.isna().any():
        raise ValueError("Missing observation date")

    rates = data["DGS10"].str.strip()
    keep = rates.ne("")
    if not keep.any():
        raise ValueError("No usable observations")
    yields = pd.to_numeric(rates[keep], errors="raise").astype(float)
    if not np.isfinite(yields).all():
        raise ValueError("Expected finite yields")

    # Use calendar dates and keep the original units (4.25 means 4.25%).
    silver = pd.DataFrame({
        "observation_date": dates[keep].dt.date,
        "series_id": "DGS10",
        "yield_percent": yields,
    }).sort_values("observation_date")

    # Returning bytes lets the same function work locally and inside Lambda.
    body = silver.to_parquet(engine="pyarrow", compression="snappy", index=False)
    return body, len(data), len(silver)
