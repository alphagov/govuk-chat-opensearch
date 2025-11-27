# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "boto3",
#     "requests",
#     "requests-aws4auth",
# ]
# ///

import sys
import boto3
import requests
import os
from requests_aws4auth import AWS4Auth
from requests.auth import HTTPBasicAuth
from credentials import load_credentials

opensearch_credentials = load_credentials()

basic_auth = HTTPBasicAuth(opensearch_credentials["opensearch_username"], opensearch_credentials["opensearch_password"])

def create_repository(repository_name, bucket_name, read_only=False):
    service = "es"
    region = "eu-west-1"
    role_arn = "arn:aws:iam::430354129336:role/govuk-test-chat-embeddings-opensearch-snapshot-role"

    headers = {"Content-Type": "application/json"}

    payload = {
      "type": "s3",
      "settings": {
        "bucket": bucket_name,
        "region": region,
        "role_arn": role_arn,
        "readonly": read_only,
      }
    }

    credentials = boto3.Session().get_credentials()
    auth = AWS4Auth(credentials.access_key, credentials.secret_key, region, service, session_token=credentials.token)
    url = opensearch_credentials["opensearch_url"] + "/_snapshot/" + repository_name
    response = requests.put(url, auth=auth, json=payload, headers=headers)

    if response.status_code == 200:
      print(f"Created repository {repository_name}")
    else:
      print("Could not create repository\n")
      print(f"{response.status_code} - {response.text}\n")

def delete_repository(repository_name):
    url = opensearch_credentials["opensearch_url"] + "/_snapshot/" + repository_name
    response = requests.delete(url, auth=basic_auth)

    if response.status_code == 200:
      print(f"Deleted repository {repository_name}")
    else:
      print("Could not delete repository\n")
      print(f"{response.status_code} - {response.text}\n")

def list_repositories():
    url = opensearch_credentials["opensearch_url"] + "/_snapshot"
    response = requests.get(url, auth=basic_auth)

    if response.status_code == 200:
      repositories = response.json()
      del(repositories["cs-automated-enc"]) # automatically created by AWS

      if len(repositories) == 0:
        print("No repositories found")
        return

      for name, details in repositories.items():
        print(f"{name}")
        print(f"\tType: {details['type']}")
        print(f"\tS3 bucket: {details['settings']['bucket']}")
        print(f"\tRead only: {details['settings']['readonly']}")
    else:
      print("Could not list repositories\n")
      print(f"{response.status_code} - {response.text}\n")

if len(sys.argv) > 1:
  if sys.argv[1] == "create":
    if len(sys.argv) < 4:
      print(f"Usage python {os.path.basename(__file__)} create <repository_name> <s3_bucket_name> [--read-only]")
      exit(1)
    repository_name = sys.argv[2]
    bucket_name = sys.argv[3]
    read_only = len(sys.argv) == 5 and sys.argv[4] == "--read-only"

    create_repository(repository_name, bucket_name, read_only)
  elif sys.argv[1] == "delete":
    if len(sys.argv) < 3:
      print(f"Usage python {os.path.basename(__file__)} delete <repository_name>")
      exit(1)
    repository_name = sys.argv[2]
    delete_repository(repository_name)
  elif sys.argv[1] == "list":
    list_repositories()
  else:
    print(f"Invalid command: {sys.argv[1]}")
