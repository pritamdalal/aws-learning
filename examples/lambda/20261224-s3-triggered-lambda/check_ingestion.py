"""Offline pipeline check with mocked Parameter Store, FRED and S3."""
import json
import os
import sys
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import quote_plus

import pandas as pd
import pyarrow.parquet as pq

import download_fred_lambda_function as ingest
import lambda_function as transform


def main():
    folder = Path(__file__).resolve().parent
    policy = json.loads((folder / "ingestion-s3-policy.json").read_text())
    settings = {
        "BRONZE_BUCKET": transform.BRONZE,
        "BRONZE_PREFIX": "fred/event-test/",
        "SILVER_BUCKET": "pritamdalal-data-lake-silver",
    }
    ssm, s3, fredapi, boto3 = Mock(), Mock(), Mock(), Mock()
    boto3.client.side_effect = {"ssm": ssm, "s3": s3}.__getitem__
    ssm.get_parameter.return_value = {"Parameter": {"Value": object()}}
    s3.put_object.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
    get_series = fredapi.Fred.return_value.get_series
    sample = (folder / "example.csv").read_bytes()
    series = pd.read_csv(BytesIO(sample), parse_dates=["date"], index_col="date")["DGS10"]

    with patch.dict(sys.modules, {"boto3": boto3, "fredapi": fredapi}), patch.dict(
        os.environ, settings
    ):
        for variable in ("BRONZE_PREFIX", "BRONZE_BUCKET"):
            with patch.dict(os.environ, {variable: ""}):
                try:
                    ingest.lambda_handler({}, None)
                except ValueError:
                    continue
                raise AssertionError("Missing destination accepted")
        boto3.client.assert_not_called()
        get_series.return_value = series.dropna().iloc[:0]
        try:
            ingest.lambda_handler({}, None)
        except ValueError:
            pass
        else:
            raise AssertionError("Empty input accepted")
        s3.put_object.assert_not_called()

        get_series.return_value = series
        result = ingest.lambda_handler({}, None)
        bronze = s3.put_object.call_args.kwargs
        bucket, key = bronze["Bucket"], bronze["Key"]
        assert policy["Statement"][0]["Resource"] == f"arn:aws:s3:::{bucket}/{key}"
        assert bronze["Body"] == sample
        assert result["observations"] == 4 and result["nonblank_yields"] == 3
        print(result)

        # Simulate the notification from the actual mocked write.
        record = {
            "eventSource": "aws:s3",
            "eventName": "ObjectCreated:Put",
            "s3": {"bucket": {"name": bucket}, "object": {"key": quote_plus(key)}},
        }
        s3.get_object.return_value = {"Body": BytesIO(bronze["Body"])}
        transform.lambda_handler({"Records": [record]}, None)
        s3.get_object.assert_called_once_with(Bucket=bucket, Key=key)
        assert s3.put_object.call_count == 2
        silver = s3.put_object.call_args.kwargs
        assert silver["Bucket"] == settings["SILVER_BUCKET"]
        assert silver["Key"] == "fred/event-test/DGS10.parquet"
        assert pq.read_table(BytesIO(silver["Body"])).equals(pq.read_table(folder / "example.parquet"))
        print("Silver table matches the reference.")


if __name__ == "__main__":
    main()
