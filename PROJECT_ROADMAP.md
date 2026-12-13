# Roadmap

Completion weights each of the ten gates equally. A gate counts after its acceptance evidence is recorded.

| Gate | Acceptance |
|---|---|
| 1. Design | Requirements define all requested KPIs. Architecture and versioned contracts cover the requested sources |
| 2. Bootstrap | Local CLI regenerates byte-identical fixtures from a seed. Tests cover keys, configured volume and all anomaly scenarios |
| 3. Bronze | Immutable retention, schema validation, audit, quarantine and incremental replay pass integration tests |
| 4. Silver | PySpark and Delta tests cover typing, deduplication, integrity, schema evolution and repeatable MERGE |
| 5. Dimensions | As-of keys and SCD2 tests cover late updates and nonoverlapping history |
| 6. Gold and Warehouse | Fact grains reconcile in local SQL. Fabric-specific T-SQL stays independently identified |
| 7. Semantic model | Model specification, RLS and DAX measures trace to independent KPI expectations |
| 8. Production engineering | Failure recovery, governance, performance and notebook execution evidence are reviewed |
| 9. Deployment preparation | Fabric configurations, compatibility matrix, deployment order and rollback reviewed offline |
| 10. Handoff | Mandatory tests pass from a clean checkout. Runbooks, presentation, demo and 30+ interview exercises are complete |

Gates 1–3 have local test evidence. Gates 4–10 have framework or documentation deliverables with outstanding runtime acceptance. See [current evidence](PROJECT_STATUS.md).
