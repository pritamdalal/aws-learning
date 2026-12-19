import boto3
from pprint import pprint

# create client
s3 = boto3.client("s3")

# # # list buckets
# response = s3.list_buckets()

# # pprint(response)

# for bucket in response["Buckets"]:
#     print(bucket["Name"])

# print(f"Total buckets: {len(response["Buckets"])}")

paginator = s3.get_paginator("list_buckets")

pages = paginator.paginate(
    PaginationConfig={"PageSize": 1}
)

for page in pages:
    for bucket in page["Buckets"]:
        print(bucket["Name"])

