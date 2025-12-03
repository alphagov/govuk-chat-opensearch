import requests
import os
import sys
from datetime import datetime
from requests.auth import HTTPBasicAuth
from credentials import load_credentials

credentials = load_credentials()
auth = HTTPBasicAuth(credentials["opensearch_username"], credentials["opensearch_password"])
# The repository name that we use for storing snapshots
repository_name = "embeddings-test-snapshot-repository"

def opensearch_url(path):
    return f"{credentials['opensearch_url']}{path}"

def get_request(path):
    return requests.get(opensearch_url(path), auth=auth)

def delete_request(path):
    return requests.delete(opensearch_url(path), auth=auth)

def post_request(path, json=None):
    if json is not None:
        return requests.post(opensearch_url(path), auth=auth, json=json)
    else:
        return requests.post(opensearch_url(path), auth=auth)

def put_request(path, json=None):
    if json is not None:
        return requests.put(opensearch_url(path), auth=auth, json=json)
    else:
        return requests.put(opensearch_url(path), auth=auth)

def request_error(response, message):
    print(message)
    print(f"{response.status_code} - {response.text}")
    exit(1)

def repository_names():
    response = get_request("/_snapshot")

    if response.status_code != 200:
        print(f"Error: {response.status_code} - {response.text}")
        exit(1)

    data = response.json()
    # Exclude "cs-automated-enc" from the list as it's the repository that AWS
    # creates for storing automated snapshots
    return [key for key in data.keys() if key != "cs-automated-enc"]

def get_snapshots_for_repository(repository_name):
    response = get_request(f"/_snapshot/{repository_name}/_all")

    if response.status_code != 200:
        request_error(response, f"\nError getting snapshots for repository {repository_name}")

    snapshots = response.json()["snapshots"]
    for snapshot in snapshots:
        snapshot["repository"] = repository_name

    return snapshots

def restore(repository_name, snapshot_name, index_name_from, index_name_to):
    if index_exists(index_name_to):
        print(f"\nIndex {index_name_to} already exists. Deleting it first...")
        response = delete_request(f"/{index_name_to}")

        if response.status_code != 200:
            request_error(response, f"\nError deleting index")

    body = {
        "indices": index_name_from,
        "rename_pattern": index_name_from,
        "rename_replacement": index_name_to,
    }
    response = post_request(f"/_snapshot/{repository_name}/{snapshot_name}/_restore", json=body)

    if response.status_code != 200:
        request_error(response, f"\nError restoring snapshot")

    # OpenSearch will never assign a replica to the same node as the primary shard.
    # We only have 1 node in the frozen cluster, so there's no additional node to
    # assign a replica to. This is fine for the test environment, but it means the
    # index will always appear as yellow health.
    # If we set the index replica count to 0, then it'll go green.
    response = put_request(f"/{index_name_to}/_settings", json={"index.number_of_replicas": 0})
    if response.status_code != 200:
        request_error(response, f"\nError setting replica count to 0")

    print(f"\nRestored snapshot '{snapshot_name}' to index '{index_name_to}'")
    print(f"This will take a while to restore the index.")
    print(f"Run this script with `list-indices` to see progress and wait for the health of '{index_name_to}' to go from 'yellow' to 'green'.")

def capture(name, index_name):
    if not name:
        print("No snapshot name provided")
        exit(1)
    if not index_name:
        print("No index name provided")
        exit(1)

    if not index_exists(index_name):
        print(f"Index '{index_name}' does not exist")
        exit(1)

    body = {
      "indices": index_name,
      "include_global_state": False
    }
    response = put_request(f"/_snapshot/{repository_name}/{name}", json=body)

    if response.status_code != 200:
        print(f"Error capturing snapshot: {response.status_code} - {response.text}")
        exit(1)

    print(f"\nSnapshot created.\n")
    print("Run this script with `list` to see progress\n")
    print(f"Or see the OpenSearch console for details (filter by Repository={repository_name} on the right):")
    print(f"{credentials['opensearch_url']}/_dashboards/app/opensearch_index_management_dashboards#/snapshots")

def delete(repository_name, snapshot_name):
    print("\nDeleting snapshot...\n")
    response = delete_request(f"/_snapshot/{repository_name}/{snapshot_name}")

    if response.status_code != 200:
        request_error(
            response,
            f"\nError deleting snapshot '{snapshot_name}' from repository '{repository_name}'"
        )

    print(f"Snapshot {snapshot_name} deleted")

def list_snapshots():
    print("")
    for repository in repository_names():
        print(f"=========== Repository: {repository} ===========\n")

        snapshots = get_snapshots_for_repository(repository)
        snapshots.sort(key=lambda snapshot: snapshot["start_time"])

        for snapshot in snapshots:
            created_at = snapshot["start_time"]
            created_date, created_time = created_at.split("T")
            created_time = created_time.split(".")[0]

            # We don't care about hidden indices
            useful_indices = [index for index in snapshot["indices"] if not index.startswith(".")]

            print(f"Name: {snapshot["snapshot"]}")
            print(f"\tCreated: {created_date} {created_time}")
            print(f"\tRepository: {snapshot['repository']}")
            print(f"\tIndices: {', '.join(sorted(useful_indices))}")
            print(f"\tState: {snapshot['state']}")
            print("")

def list_indices():
    response = get_request("/_cat/indices?format=json")

    if response.status_code != 200:
        request_error(response, f"\nError getting indices")

    for index in response.json():
        if index["index"].startswith("."):
            continue
        print(index["index"])
        print(f"\tDocs: {index['docs.count']}")
        print(f"\tSize: {index['store.size']}")
        print(f"\tHealth: {index['health']}")
        print("")

def delete_index(name):
    if not index_exists(name):
        print(f"\nIndex '{name}' does not exist")
        exit(1)

    response = delete_request(f"/{name}")
    if response.status_code != 200:
        request_error(response, f"\nError deleting index '{name}'")

    print(f"\nIndex '{name}' deleted")

def index_exists(name):
  url = f"{credentials['opensearch_url']}/{name}"
  response = requests.head(url, auth=auth)
  return response.status_code == 200

def usage():
    print(f"Usage: python {os.path.basename(__file__)} [capture|restore|delete|list|list-indices|delete-index]\n")

    print("\tlist")
    print("\t\tList all snapshots\n")

    print("\tlist-indices")
    print("\t\tList all the current indices in the cluster\n")

    print("\tdelete-index <name>")
    print("\t\tDelete an index from the cluster\n")

    print("\tcapture <snapshot_name> <index_name>")
    print("\t\tCaptures a snapshot of the specified OpenSearch index and saves it to S3 with the given name")
    print("\t\tTo find out the names of the current indices, run `list-indices`\n")

    print("\trestore <repository_name> <snapshot_name> <index_name_from> <index_name_to>")
    print("\t\tRestores an index from previously captured snapshot of the OpenSearch cluster")
    print("\t\tRunning `list` will show you the names of the indices available in each snapshot for use with `index_name_from`.")
    print("\t\tThe `index_name_to` is the name of the index you want to restore to. This can either be an existing index which will be overwritten, or a new index that will be created.\n")

    print("\tdelete <repository_name> <snapshot_name>")
    print("\t\tDeletes a snapshot from the specified repository")

if len(sys.argv) > 1:
    if sys.argv[1] == "list":
        list_snapshots()
    elif sys.argv[1] == "list-indices":
        list_indices()
    elif sys.argv[1] == "delete-index":
        delete_index(sys.argv[2])
    elif sys.argv[1] == "capture":
        if len(sys.argv) < 4:
            usage()
            exit(1)
        capture(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "restore":
        if len(sys.argv) < 6:
            usage()
            exit(1)
        restore(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    elif sys.argv[1] == "delete":
        if len(sys.argv) < 4:
            usage()
            exit(1)
        delete(sys.argv[2], sys.argv[3])
    else:
        usage()
else:
    usage()
