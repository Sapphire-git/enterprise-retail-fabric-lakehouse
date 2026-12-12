# Enterprise Retail Fabric Lakehouse

An offline-first retail analytics engineering project with a Microsoft Fabric deployment target. The foundation covers synthetic sales, inventory, returns and multi-currency sources across three markets.

## Run locally

Use Python 3.12 from the repository root. The fixture generator needs only the Python standard library.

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
