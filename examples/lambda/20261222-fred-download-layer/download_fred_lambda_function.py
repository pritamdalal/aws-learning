import sys

import boto3
import fredapi
import numpy as np
import pandas as pd
from fredapi import Fred

# Configuration
SERIES_ID = "DGS10"
BUCKET_NAME = "pritamdalal-data-lake-test"
PARAMETER_NAME = "FRED_API_KEY"
AWS_REGION = "us-east-1"


# Initialize AWS clients
ssm = boto3.client("ssm", region_name=AWS_REGION)
s3 = boto3.client("s3", region_name=AWS_REGION)


# Retrieve FRED API key from Parameter Store
parameter = ssm.get_parameter(
    Name=PARAMETER_NAME,
    WithDecryption=True,
)


# Initialize FRED client
fred = Fred(api_key=parameter["Parameter"]["Value"])


def download_series(series_id):
    """Download a time series from FRED."""

    data = fred.get_series(series_id)

    return data


def generate_csv(data, series_id):
    """Convert a pandas Series to a CSV string."""

    csv_data = data.to_csv(
        index_label="date",
        header=[series_id],
        date_format="%Y-%m-%d",
        na_rep="",
    )

    return csv_data


def upload_to_s3(csv_data, bucket_name, object_key):
    """Upload a CSV string to S3."""

    response = s3.put_object(
        Bucket=bucket_name,
        Key=object_key,
        Body=csv_data.encode("utf-8"),
        ContentType="text/csv",
    )

    return response


def lambda_handler(event, context):
    """Lambda function entry point."""

    # Download data
    data = download_series(SERIES_ID)

    # Generate CSV
    csv_data = generate_csv(data, SERIES_ID)

    # Upload to S3
    object_key = f"layer-test/{SERIES_ID}.csv"

    response = upload_to_s3(csv_data, BUCKET_NAME, object_key)

    # Return execution results
    return {
        "status_code": response["ResponseMetadata"]["HTTPStatusCode"],
        "series_id": SERIES_ID,
        "observations": len(data),
        "bytes": len(csv_data.encode("utf-8")),
        "s3_uri": f"s3://{BUCKET_NAME}/{object_key}",
        "diagnostics": {
            "python_version": sys.version,
            "fredapi_location": fredapi.__file__,
            "pandas_version": pd.__version__,
            "pandas_location": pd.__file__,
            "numpy_version": np.__version__,
            "numpy_location": np.__file__,
            "boto3_location": boto3.__file__,
            "search_path": sys.path,
        },
    }


# Local execution
if __name__ == "__main__":
    result = lambda_handler({}, None)
    print(result)