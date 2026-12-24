"""Write the complete DGS10 series to the configured bronze test prefix."""

import os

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


def download_series():
    import boto3
    from fredapi import Fred

    parameter = boto3.client("ssm").get_parameter(
        Name="FRED_API_KEY", WithDecryption=True
    )
    fred = Fred(api_key=parameter["Parameter"]["Value"])
    return fred.get_series(SERIES_ID)


def lambda_handler(event, context):
    bucket, key = destination()
    import boto3

    data = download_series()
    if data.dropna().empty:
        raise ValueError("No usable DGS10 observations; leaving bronze unchanged")

    # Keep blank yields in bronze. The transformation filters them in silver.
    csv = data.to_csv(
        index_label="date", header=[SERIES_ID], date_format="%Y-%m-%d", na_rep=""
    )
    body = csv.encode("utf-8")
    response = boto3.client("s3").put_object(
        Bucket=bucket, Key=key, Body=body, ContentType="text/csv"
    )
    return {
        "status_code": response["ResponseMetadata"]["HTTPStatusCode"],
        "series_id": SERIES_ID,
        "observations": len(data),
        "nonblank_yields": int(data.count()),
        "bytes": len(body),
        "s3_uri": f"s3://{bucket}/{key}",
    }
