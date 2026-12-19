import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

import boto3
from botocore.exceptions import ClientError


def main():
    name = input("SSM parameter name or path (not the key): ").strip()
    ssm = boto3.client("ssm")
    try:
        key = ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"].strip()
    except ClientError as exc:
        raise SystemExit(f"SSM in {ssm.meta.region_name}: {exc.response['Error']['Code']}") from None

    print("Parameter retrieved. Checking FRED...")
    query = urlencode(dict(series_id="UNRATE", api_key=key, file_type="json"))
    try:
        with urlopen("https://api.stlouisfed.org/fred/series?" + query, timeout=15) as response:
            series = json.load(response)["seriess"][0]
        print(series["id"], series["title"])
    except HTTPError as exc:
        raise SystemExit(f"FRED returned HTTP {exc.code}. Check the stored key format.") from None
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise SystemExit("Could not connect to FRED or read its response.") from None


if __name__ == "__main__":
    main()
