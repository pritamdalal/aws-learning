import boto3
import json

# create an STS client
sts = boto3.client("sts")

# get the caller identity
response = sts.get_caller_identity()

# print(json.dumps(response, indent=4))

print(f"Account ID:  {response["Account"]}")
print(f"User ID:     {response["UserId"]}")
print(f"ARN:         {response["Arn"]}")