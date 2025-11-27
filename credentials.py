# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///

import os

def load_credentials():
  env_file = os.path.join(os.path.dirname(__file__), ".env")

  if not os.path.exists(env_file):
      print(f"No .env file found at {env_file}")
      exit(1)

  for line in open(env_file):
      if line.startswith("OPENSEARCH_"):
          key, value = line.strip().split("=")
          os.environ[key] = value

  opensearch_username = os.environ.get("OPENSEARCH_USERNAME")
  opensearch_password = os.environ.get("OPENSEARCH_PASSWORD")
  opensearch_url = os.environ.get("OPENSEARCH_URL")

  if not opensearch_username or not opensearch_password or not opensearch_url:
      print("Please set OPENSEARCH_USERNAME, OPENSEARCH_PASSWORD and OPENSEARCH_URL environment variables either in your shell or in the .env file")
      exit(1)

  return {
      "opensearch_username": opensearch_username,
      "opensearch_password": opensearch_password,
      "opensearch_url": opensearch_url,
  }
