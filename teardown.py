"""Delete every stack tagged project=napkin-to-stack, plus undeployed napkin- previews.
Files in those stacks' S3 buckets are deleted too.

    python teardown.py
"""
import boto3
from botocore.exceptions import ClientError, WaiterError

from napkin import PREFIX, PROFILE, REGION, TAGS

session = boto3.Session(profile_name=PROFILE, region_name=REGION)
cfn = session.client("cloudformation")
s3 = session.resource("s3")
tag = TAGS[0]

stacks = [
    s["StackName"]
    for page in cfn.get_paginator("describe_stacks").paginate()
    for s in page["Stacks"]
    if tag in s.get("Tags", []) and s["StackName"].startswith(PREFIX)
]
# Previewed but never deployed: empty drafts that describe_stacks does not list and that
# carry no tags yet. They hold no resources, so the napkin- prefix is enough to pick them.
stacks += [
    s["StackName"]
    for page in cfn.get_paginator("list_stacks").paginate(StackStatusFilter=["REVIEW_IN_PROGRESS"])
    for s in page["StackSummaries"]
    if s["StackName"].startswith(PREFIX) and s["StackName"] not in stacks
]
if not stacks:
    print("Nothing to delete.")
for name in stacks:
    print(f"Deleting {name} ...", end=" ", flush=True)
    # CloudFormation cannot delete a bucket that still holds files, so empty them first.
    for page in cfn.get_paginator("list_stack_resources").paginate(StackName=name):
        for r in page["StackResourceSummaries"]:
            if r["ResourceType"] == "AWS::S3::Bucket" and r.get("PhysicalResourceId"):
                try:
                    bucket = s3.Bucket(r["PhysicalResourceId"])
                    bucket.object_versions.delete()
                    bucket.objects.delete()
                except ClientError as e:
                    if e.response["Error"]["Code"] != "NoSuchBucket":
                        raise
    cfn.delete_stack(StackName=name)
    try:
        cfn.get_waiter("stack_delete_complete").wait(StackName=name, WaiterConfig={"Delay": 5, "MaxAttempts": 120})
        print("deleted")
    except WaiterError:
        print("FAILED - check the CloudFormation console for the reason")
