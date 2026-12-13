# Release checks after handoff

1. Clone the delivered revision in a fresh environment. Repeat both README commands. Capture the SHA and dependency versions.
2. Execute 04–08 and 10 with Java 17 and pinned dependencies. Save Spark history, Delta versions, replay counts and six KPI comparisons. Block promotion on missing keys, duplicate grains or differences.
3. Extend both calculations to the remaining six KPIs. Test missing inventory dates, SCD revisions, late refunds, empty prior windows and leap years.
4. Before any live rollout, review the [deployment plan](docs/fabric-deployment.md), check role isolation, validate DAX against approved totals, rehearse rollback and obtain workspace authorization.
