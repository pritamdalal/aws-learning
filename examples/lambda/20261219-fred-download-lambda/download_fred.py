import os
import boto3
from fredapi import Fred

# Initialize the FRED client
fred = Fred(api_key=os.environ["FRED_API_KEY"])

# Download the 10-Year Treasury Constant Maturity Rate
series_id = "DGS10"

data = fred.get_series(series_id)

# # Display the five most recent observations
# print(data.tail())

# print("\nData type:")
# print(type(data))

# print("\nFirst five observations:")
# print(data.head())

# print("\nNumber of observations:")
# print(len(data))

# print("\nDate range:")
# print(data.index.min())
# print(data.index.max())

# print("\nMissing observations:")
# print(data.isna().sum())

# print("\nSummary statistics:")
# print(data.describe())


# Convert the pandas Series to CSV
csv_data = data.to_csv(
    index_label="date",
    header=[series_id],
    date_format="%Y-%m-%d",
    na_rep="",
)

# # Examine the CSV
# print("\nCSV data type:")
# print(type(csv_data))

# print("\nFirst 10 lines of CSV:")
# print("\n".join(csv_data.splitlines()[:10]))

# print("\nCSV size in bytes:")
# print(len(csv_data.encode("utf-8")))



# Configure S3 destination
bucket_name = "pritamdalal-data-lake-test"
object_key = f"{series_id}.csv"

# Create an S3 client
s3 = boto3.client("s3")

# Upload CSV to S3
response = s3.put_object(
    Bucket=bucket_name,
    Key=object_key,
    Body=csv_data.encode("utf-8"),
    ContentType="text/csv",
)

# Display upload results
print("\nS3 upload status:")
print(response["ResponseMetadata"]["HTTPStatusCode"])

print("\nS3 object location:")
print(f"s3://{bucket_name}/{object_key}")