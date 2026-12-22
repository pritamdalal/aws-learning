import boto3


def upload_csv(file_path, bucket_name, object_key):
    """Upload a local CSV file to Amazon S3."""
    s3 = boto3.client("s3")
    s3.upload_file(
        Filename=file_path,
        Bucket=bucket_name,
        Key=object_key,
        ExtraArgs={"ContentType": "text/csv"},
    )
    print(f"Successfully uploaded to s3://{bucket_name}/{object_key}")


if __name__ == "__main__":
    upload_csv(
        file_path="/home/pritam/Downloads/example.csv",
        bucket_name="pritamdalal-data-lake-test",
        object_key="employees.csv",
    )
