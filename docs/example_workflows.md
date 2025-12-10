# Example workflow

Below outlines an example workflow of how you might use snapshots for testing.

Imagine a scenario where you might want to do some evaluation against the current state of the production OpenSearch index (i.e. current live GOV.UK content), for which a snapshot is automatically created every night.

## 1. Restore the production snapshot to the test environment instance

Find the snapshot from the production cluster (it'll be the one from the `govuk-production` repository):

```sh
uv run snapshot.py list
```

Note the snapshot name and the index name it contains, let's say it's called "govuk_chat_chunked_content_default".

Restore the snapshot into the frozen instance, specifying a new index called `yesterdays_production_index`.

Note that we're restoring a snapshot from the `govuk-production` repository here, as we're making a copy of the GOV.UK production index into our test OpenSearch instance.

```sh
uv run snapshot.py restore govuk-production "2025-11-2701:12:02-chat-opensearch" govuk_chat_chunked_content_default yesterdays_production_index
```

List the indices in the test cluster, wait for the "yesterdays_production_index" to show "health: green". This will take a little while.

```sh
uv run snapshot.py list-indices
```

## 2. Do your testing against the new index

Use the test environment OpenSearch credentials and target the `yesterdays_production_index` index.

## 3. Delete the index

Indices are expensive, so it’s good practice to clean up after yourself and delete the index once you’re done.

```sh
uv run snapshot.py delete-index yesterdays_production_index
```
