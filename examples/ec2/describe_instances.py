import boto3
from pprint import pprint

# regions = ["us-east-1", "us-east-2", "us-west-2"]

ec2 = boto3.client("ec2", region_name="us-east-1")

response = ec2.describe_regions()

regions =[
    region["RegionName"]
    for region in response["Regions"]
]

for region in regions:
    ec2 = boto3.client("ec2", region_name=region)
    paginator = ec2.get_paginator("describe_instances")
    count = 0
    for page in paginator.paginate():
        for reservation in page["Reservations"]:
            for instance in reservation["Instances"]:
                count += 1

    print(f"{region}: {count} instances")



# # create client
# ec2 = boto3.client("ec2", region_name="us-east-1")
# # ec2 = boto3.client("ec2")

# # describe ec2 instances
# # response = ec2.describe_instances()
# response = ec2.describe_instances(
#     Filters=[
#         {
#             "Name": "instance-state-name",
#             "Values": ["running"],
#         }
#     ]
# )


# # # print the response
# # pprint(response)
# # print(ec2.meta.region_name)

# for reservation in response["Reservations"]:
#     for instance in reservation["Instances"]:
#         print(f"Instance ID: {instance['InstanceId']}")
#         print(f"Instance Type: {instance['InstanceType']}")
#         print(f"State: {instance['State']['Name']}")
#         print(f"Availability Zone: {instance['Placement']['AvailabilityZone']}")
#         print("-" * 40)