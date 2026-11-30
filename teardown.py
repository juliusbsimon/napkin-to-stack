"""Delete every stack tagged project=napkin-to-stack.

    python teardown.py
"""
import boto3
from botocore.exceptions import WaiterError

from napkin import PREFIX, PROFILE, REGION, TAGS

cfn = boto3.Session(profile_name=PROFILE, region_name=REGION).client("cloudformation")
tag = TAGS[0]

stacks = [
    s["StackName"]
    for page in cfn.get_paginator("describe_stacks").paginate()
    for s in page["Stacks"]
    if tag in s.get("Tags", []) and s["StackName"].startswith(PREFIX)
]
if not stacks:
    print("Nothing to delete.")
for name in stacks:
    print(f"Deleting {name} ...", end=" ", flush=True)
    cfn.delete_stack(StackName=name)
    try:
        cfn.get_waiter("stack_delete_complete").wait(StackName=name, WaiterConfig={"Delay": 5, "MaxAttempts": 120})
        print("deleted")
    except WaiterError:
        print("FAILED - check the CloudFormation console (a non-empty S3 bucket blocks deletion)")
