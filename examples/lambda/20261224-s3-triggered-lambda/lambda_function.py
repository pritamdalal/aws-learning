"""Convert approved bronze DGS10 uploads to silver Parquet snapshots."""

import json
import os
import sys
from contextlib import closing
from datetime import date
from io import BytesIO
from urllib.parse import unquote_plus

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from transform import transform, transform_with_counts

BRONZE = "pritamdalal-data-lake-bronze"
INPUTS = {"fred/event-test/example.csv", "fred/event-test/DGS10.csv"}


def create_s3_client():
    # The layer check can run without AWS credentials or a client.
    import boto3

    return boto3.client("s3")


def check_layers():
    # __file__ shows which copy Python imported when multiple paths are available.
    report = {
        "python": sys.version.split()[0],
        "sys_path": sys.path,
        "libraries": {
            module.__name__: {"version": module.__version__, "path": module.__file__}
            for module in (np, pd, pa)
        },
    }
    print(json.dumps(report))

    # Run the actual transformation and read the Parquet bytes back without S3.
    raw = b"date,DGS10\n2026-12-22,4.31\n2026-12-21,\n2026-12-18,4.27\n"
    body = transform(raw)
    table = pq.read_table(BytesIO(body))
    expected = {
        "observation_date": [date(2026, 12, 18), date(2026, 12, 22)],
        "series_id": ["DGS10", "DGS10"],
        "yield_percent": [4.27, 4.31],
    }
    if table.to_pydict() != expected:
        raise ValueError("Parquet data did not match the expected DGS10 observations")

    report["parquet"] = {"verified": True, "rows": table.num_rows, "bytes": len(body)}
    print(json.dumps(report["parquet"]))
    return report


def lambda_handler(event, context):
    if event.get("check_layers") is True:
        return check_layers()

    # S3's notification setup check has no Records array.
    if event.get("Event") == "s3:TestEvent":
        print(json.dumps({"event": "s3:TestEvent"}))
        return

    target = os.environ.get("SILVER_BUCKET", "").strip()
    if not target or target == BRONZE or "/" in target:
        raise ValueError("Set SILVER_BUCKET to a separate bucket name without a path")

    s3 = None
    for record in event["Records"]:
        if record.get("eventSource") != "aws:s3" or not record["eventName"].startswith("ObjectCreated:"):
            print("Skipped an event other than S3 object creation")
            continue

        source = record["s3"]
        key = unquote_plus(source["object"]["key"])
        if source["bucket"]["name"] != BRONZE or key not in INPUTS:
            print("Skipped an unexpected bucket or key")
            continue

        if s3 is None:
            s3 = create_s3_client()
        # Read the current snapshot at this key. Let failures propagate to Lambda.
        response = s3.get_object(Bucket=BRONZE, Key=key)
        with closing(response["Body"]) as stream:
            raw = stream.read()
        body, rows_in, rows_out = transform_with_counts(raw)
        output_key = key.removesuffix(".csv") + ".parquet"
        s3.put_object(
            Bucket=target,
            Key=output_key,
            Body=body,
            ContentType="application/vnd.apache.parquet",
        )
        print(json.dumps({
            "event": record["eventName"],
            "source": f"s3://{BRONZE}/{key}",
            "destination": f"s3://{target}/{output_key}",
            "rows_in": rows_in,
            "rows_out": rows_out,
            "bytes_in": len(raw),
            "bytes_out": len(body),
        }))
