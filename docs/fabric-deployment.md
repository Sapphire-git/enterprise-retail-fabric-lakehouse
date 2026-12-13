# Fabric deployment rehearsal

The JSON is a dependency specification. Build the activities in Fabric Data Factory before use. No resources are provisioned by this example.

```mermaid
flowchart TD
 A[CSV and manifest] --> B{Digest and schema}
 B -->|invalid| Q[Quarantine and alert]
 B -->|valid| C[Bronze archive and audit]
 C --> D[Silver Delta versions]
 D --> E[As-of dimensions and Gold facts]
 E --> F{SQL versus CSV checks}
 F -->|fail| H[Hold last good snapshot]
 F -->|pass| G[Approved Lakehouse tables]
 G --> I[Direct Lake semantic model]
 G --> J[Warehouse SQL consumers]
```

| Component | Local | Fabric adaptation |
|---|---|---|
| Intake | Python paths and atomic local publication | Land under Files/landing/batch_id. Use a control table and publish only committed batches. |
| Compute | Python 3.12, Java 17, Spark 3.5.3, Delta 3.2.1 | Attach the target Lakehouse, use its managed Spark session and check decimal, timezone and MERGE behavior on a disposable batch. |
| Serving | Parquet and DuckDB | Register approved Delta tables, map Warehouse DDL and refresh model metadata after reconciliation. |

Create separate development and production workspaces. Bind workspace, lakehouse, batch ID, cutoff and run ID as environment parameters. Grant intake identity write access to landing only, transformation identity access to processing tables and readers access to approved outputs only. Store connections outside source control.

Trigger after the manifest arrives. Record input hash, counts, rejects, duration and output versions. Retry transient reads twice. Stop on conflicting digests or a failed comparison. Notify the catalog owner with run ID and failing check. Repair upstream data under a new batch ID. Replay unchanged batches only after checking the audit. Restore prior serving versions and refresh the model if smoke tests fail.

Test one allowed and one denied store per role, verify no direct table access bypasses restrictions, and compare totals under each role. Record lineage from source to measure and confirm classification with owners before release.
