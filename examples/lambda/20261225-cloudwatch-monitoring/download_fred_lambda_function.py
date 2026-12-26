"""Write the complete DGS10 series to the configured bronze test prefix."""

import json
import os
from time import perf_counter

from timing import elapsed_ms, measure

SERIES_ID = "DGS10"


def destination():
    """Validate the destination before contacting AWS or FRED."""
    bucket = os.environ.get("BRONZE_BUCKET", "").strip()
    prefix = os.environ.get("BRONZE_PREFIX", "").strip().rstrip("/")
    if not bucket or "/" in bucket:
        raise ValueError("Set BRONZE_BUCKET to a bucket name without a path")
    if not prefix or prefix.startswith("/") or "//" in prefix:
        raise ValueError("Set BRONZE_PREFIX to a relative S3 prefix")
    return bucket, f"{prefix}/{SERIES_ID}.csv"


def download_series(timings):
    with measure(timings, "imports_ms"):
        import boto3
        from fredapi import Fred

    with measure(timings, "parameter_store_ms"):
        parameter = boto3.client("ssm").get_parameter(
            Name="FRED_API_KEY", WithDecryption=True
        )
    # FRED exceptions can include a URL containing the API key.
    try:
        with measure(timings, "fred_ms"):
            fred = Fred(api_key=parameter["Parameter"]["Value"])
            return fred.get_series(SERIES_ID)
    except Exception as exc:
        raise RuntimeError(f"FRED download failed ({type(exc).__name__})") from None


def lambda_handler(event, context):
    start = perf_counter()
    timings = {}
    bucket, key = destination()
    data = download_series(timings)
    valid = data.dropna()
    if valid.empty:
        raise ValueError("No usable DGS10 observations; leaving bronze unchanged")

    # Keep blank yields in bronze, but exclude them from the freshness date.
    with measure(timings, "csv_ms"):
        csv = data.to_csv(
            index_label="date", header=[SERIES_ID], date_format="%Y-%m-%d", na_rep=""
        )
        body = csv.encode("utf-8")

    import boto3

    with measure(timings, "s3_upload_ms"):
        response = boto3.client("s3").put_object(
            Bucket=bucket, Key=key, Body=body, ContentType="text/csv"
        )

    uri = f"s3://{bucket}/{key}"
    summary = {
        "event": "ingestion_completed",
        "request_id": getattr(context, "aws_request_id", None),
        "series_id": SERIES_ID,
        "latest_observation": valid.index.max().date().isoformat(),
        "source": "FRED",
        "destination": uri,
        "rows_out": len(data),
        "bytes_out": len(body),
        "blank_yields": len(data) - len(valid),
        # Retain the original response fields for existing callers.
        "status_code": response["ResponseMetadata"]["HTTPStatusCode"],
        "observations": len(data),
        "nonblank_yields": len(valid),
        "bytes": len(body),
        "s3_uri": uri,
        **timings,
        "duration_ms": elapsed_ms(start),
    }
    print(json.dumps(summary))
    return summary
