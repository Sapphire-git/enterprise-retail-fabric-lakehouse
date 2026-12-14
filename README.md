# Enterprise Retail Fabric Lakehouse

How much profit did the business earn today, and how much did an earlier order ultimately earn? This project separates event dates from order cohorts using synthetic retail transactions across three markets.

**Start with the [standalone Python and SQLite notebook](notebooks/retail_fabric_walkthrough.ipynb).** Run all cells with USE_SPARK disabled. Expect $9.00 net revenue, $2.40 gross profit and 26.67% gross margin.

[Demo and 30 interview questions](PROJECT_LEARNING_GUIDE.md) · [Validation evidence](PROJECT_STATUS.md) · [Deployment and rollback](docs/fabric-deployment.md)

## Architecture

The lakehouse uses Bronze to preserve source evidence, Silver to resolve revisions, and Gold to serve consistent retail facts. A reconciliation gate controls which Gold snapshot reaches consumers.

```mermaid
flowchart TD
    subgraph OFFLINE["Locally verified · source and Bronze"]
        SRC["15 source contracts + product schema v2"] --> CSV["Seeded CSVs + checksum manifest"]
        CSV --> BRONZE["Bronze · verify digests and validate rows"]
        BRONZE --> RAW["Immutable raw archive + audit"]
        BRONZE --> REJECT["Quarantine · row-level reason codes"]
        BRONZE --> ACCEPT["Accepted records"]
    end

    subgraph TARGET["Fabric target · deployment design"]
        SILVER["Silver · typed, deduplicated Delta versions"]
        HIST["Customer and product · Type 2 history"]
        GOLD["Gold · sales, returns and inventory facts"]
        GATE{"Gold totals match independent reference?"}
        APPROVED["Approved, versioned Gold snapshot"]
        HOLD["Hold publication · retain prior snapshot"]
        BI["Direct Lake semantic model → Power BI report"]
        WH["Fabric Warehouse → T-SQL consumers"]

        SILVER --> HIST --> GOLD
        SILVER --> GOLD
        GOLD --> GATE
        GATE -->|Pass| APPROVED
        GATE -->|Fail| HOLD
        APPROVED --> BI
        APPROVED --> WH
    end

    ACCEPT --> SILVER
    CSV --> REF["Independent Python finance reference"]
    REF -.-> GATE
```

| What runs locally | What still needs validation |
|---|---|
| Fixture generation, Bronze archive and replay, row quarantine, and independent Python and SQLite finance examples | Spark/Delta replay and DuckDB parity, followed by Fabric pipeline, Warehouse, Direct Lake, DAX, and role-access checks |

See the [dimensional model](docs/dimensional-model.md) for table grain and keys, and the [Fabric deployment design](docs/fabric-deployment.md) for orchestration, release checks, and rollback.

## Reproduce the offline checks

Use Python 3.12 in the repository root.

```sh
python -m unittest discover -s tests -v
python check_notebooks.py
```

For the [numbered notebooks](notebooks), start with 01–03 and 09. For 04–08 and 10 use a fresh Python 3.11/3.12 kernel, Java 17 and access to Python packages and Delta Maven artifacts. Run from a Git checkout. Check the printed SHA. Optional graphs use matplotlib. The local Spark builder must be adapted before Fabric deployment.

## Generate your own batches

```sh
python -m retail_fixture --output .local/clean --seed 42 --orders 100
python -m retail_fixture --output .local/scenario --seed 42 --orders 100 --anomalies
python -m unittest discover -s tests -v
```

Each invocation needs a fresh output path. The manifest records source schema versions, row counts, digests and the identities of injected defects. Source CSV files have stable ordering and checksums for a fixed seed and order count.

- [Business requirements and KPI definitions](docs/business-requirements.md)
- [Medallion architecture](docs/architecture.md)
- [Source contracts](contracts/README.md)
- [Project status](PROJECT_STATUS.md)
- [Next development session](NEXT_SESSION.md)
