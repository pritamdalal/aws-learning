import boto3

# create an s3 client
s3 = boto3.client("s3")

# define upload parameters
bucket_name = "pritamdalal-data-lake-test"
file_path = "/home/pritam/Downloads/example.csv"
object_key = "employees.csv"

s3.upload_file(
    Filename=file_path,
    Bucket=bucket_name,
    Key=object_key,
    ExtraArgs={"ContentType": "text/csv"}
)

print(f"Successfully uploaded to s3://{bucket_name}/{object_key}")