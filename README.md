# Enterprise Retail Fabric Lakehouse

How much profit did the business earn today, and how much did an earlier order ultimately earn? This project separates event dates from order cohorts using synthetic retail transactions across three markets.

**Start with the [standalone Python and SQLite notebook](notebooks/retail_fabric_walkthrough.ipynb).** Run all cells with USE_SPARK disabled. Expect $9.00 net revenue, $2.40 gross profit and 26.67% gross margin.

[Demo and 30 interview questions](PROJECT_LEARNING_GUIDE.md) · [Validation evidence](PROJECT_STATUS.md) · [Deployment and rollback](docs/fabric-deployment.md)

```mermaid
flowchart TD
 A[15 synthetic source contracts] --> B[Bronze hash and schema checks]
 B --> C[Quarantine and audit]
 B --> D[Silver versioned Delta records]
 D --> E[Customer and product history]
 D --> F[Sales, returns and inventory facts]
 E --> F
 F --> G[DuckDB comparison]
 A --> H[Independent Python calculations]
 H --> G
 G -->|match| I[Approved serving snapshot]
 I --> J[Power BI Direct Lake]
 I --> K[Warehouse SQL]
```

The diagram shows the Fabric target. The offline checks cover fixture generation, Bronze, financial examples and deployment metadata.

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
