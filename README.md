# OpenSearch Snapshot Manager

These scripts allow you to capture, restore and delete snapshots of an OpenSearch cluster.

> [!TIP]
> You can run the scripts using `uv run <script>` or `python <script>`. Using `uv` will install the required dependencies and run the script.

> [!NOTE]
> You'll need to [set your AWS credentials](#setting-aws-credentials) before running this.

## Overview of snapshot management

An OpenSearch instance needs to be configured with a snapshot repository before snapshots can be captured/applied.

A repository is a collection of snapshots stored in a bucket on S3.

An instance can have multiple repositories, each with their own set of snapshots.

## Setup

Copy `.env.example` to `.env` and fill in the required environment variables.

## Repository management

If the OpenSearch instance is already registered with a repository, you can skip these steps.

<details>
<summary>Check if a repository is already registered</summary>

> [!NOTE]
> You'll need to [set your AWS credentials](#setting-aws-credentials) before running this.

```sh
python repository.py list
```

If there's a repository registered, you can use that to create/restore snapshots.
</details>

<details>
<summary>Register a repository</summary>

> [!NOTE]
> You'll need to [set your AWS credentials](#setting-aws-credentials) before running this.

> [!NOTE]
> You'll need to give your AWS role permission to manage snapshots.
> In the OpenSearch dashboard, go to Settings > Security > Roles and click on the "manage_snapshots" role
> Click "Mapped users" > "Manage mapping"
> In the "Backend roles" input field, enter your AWS IAM Role ID (e.g. "arn:aws:iam::430354129336:role/{name}-fulladmin")

To register a repository, run the following script:

```sh
python repository.py create <repository_name> <s3_bucket_name>
```

To make the repository read-only, run it with the `--read-only` flag. This allows you to restore a snapshot from the repository, but not to create or delete snapshots.

```sh
python repository.py create <s3_bucket_name> <repository_name> --read-only
```
</details>

<details>
<summary>Delete a repository</summary>

> [!NOTE]
> You'll need to [set your AWS credentials](#setting-aws-credentials) before running this.

To delete a repository, run the following script:

```sh
python repository.py delete <repository_name>
```
</details>

## Snapshot management

### List

List all snapshots and their status.

```sh
python snapshot.py list
```

### Capture

Captures a snapshot of an OpenSearch index and saves it to the repository.

Note that you need to specify the index name here rather than the snapshot capturing all indices in the cluster. This is so we have more control over capturing and restoring snapshots because one snapshot will contain one index, so it's easier to restore a snapshot into a cluster with some existing indices.

If you omit the index name, the script will list all indices in the cluster and you can choose one to capture.

```sh
python snapshot.py capture <snapshot_name> <index_name>
```

### Restore

Restores a snapshot of the OpenSearch index.

```sh
python snapshot.py restore
```

### Delete

Deletes a snapshot.

Shows a list of snapshots that are eligible for deletion.

```sh
python snapshot.py delete
```

## Setting AWS credentials

Some scripts require AWS credentials to be set in the environment. To set these credentials, run the following command:

```sh
eval $(gds aws govuk-test-fulladmin -e --art 8h)
```
