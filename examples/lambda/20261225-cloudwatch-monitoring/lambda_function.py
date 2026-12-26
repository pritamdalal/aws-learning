"""Convert approved bronze DGS10 uploads to silver Parquet snapshots."""

import json
import os
import sys
from contextlib import closing
from datetime import date
from io import BytesIO
from time import perf_counter
from urllib.parse import unquote_plus

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from timing import elapsed_ms, measure
from transform import clean_csv, to_parquet, transform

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
    table = pq.ParquetFile(BytesIO(body)).read(use_threads=False)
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

        # Measure each accepted object separately for multi-record events.
        start = perf_counter()
        timings = {}
        if s3 is None:
            s3 = create_s3_client()
        # Read the current snapshot at this key. Let failures propagate to Lambda.
        with measure(timings, "s3_download_ms"):
            response = s3.get_object(Bucket=BRONZE, Key=key)
            with closing(response["Body"]) as stream:
                raw = stream.read()
        with measure(timings, "pandas_ms"):
            silver, rows_in = clean_csv(raw)
        with measure(timings, "parquet_ms"):
            body = to_parquet(silver)

        output_key = key.removesuffix(".csv") + ".parquet"
        with measure(timings, "s3_upload_ms"):
            s3.put_object(
                Bucket=target,
                Key=output_key,
                Body=body,
                ContentType="application/vnd.apache.parquet",
            )

        # Notification metadata describes the event. A later overwrite may
        # have changed the current object by the time we read the key.
        summary = {
            "event": "transformation_completed",
            "request_id": getattr(context, "aws_request_id", None),
            "s3_event": record["eventName"],
            "event_time": record.get("eventTime"),
            "sequencer": source["object"].get("sequencer"),
            "version_id": source["object"].get("versionId"),
            "series_id": "DGS10",
            "is_sample": key.endswith("/example.csv"),
            "latest_observation": silver["observation_date"].iloc[-1].isoformat(),
            "source": f"s3://{BRONZE}/{key}",
            "destination": f"s3://{target}/{output_key}",
            "rows_in": rows_in,
            "rows_out": len(silver),
            "blank_yields": rows_in - len(silver),
            "bytes_in": len(raw),
            "bytes_out": len(body),
            **timings,
            "duration_ms": elapsed_ms(start),
        }
        print(json.dumps(summary))
