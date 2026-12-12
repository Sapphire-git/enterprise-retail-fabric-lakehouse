# Architecture

```mermaid
flowchart LR
    Source[Seeded source batches] --> Bronze[Bronze raw and audit]
    Bronze --> Q[Quarantine]
    Bronze --> Silver[Silver Delta tables]
    Silver --> Gold[Gold dimensional tables]
    Gold --> BI[Direct Lake semantic model]
    Gold --> W[Fabric Warehouse SQL serving]
```

Bronze retains raw inputs and records batch IDs, checksums, schema versions, ingestion timestamps and validation outcomes. Retries compare checksums. A reused ID with different content fails closed. Silver enforces types and keys, deduplicates by event identity and authoritative update time, and applies Delta MERGE. Attribute validity uses half-open UTC intervals for customer and product history. Gold resolves dimension surrogate keys as of transaction time.

FactSales has one row per order line. FactReturns has one row per refund event against an order line. FactInventorySnapshot has one row per business date, location and product. Customer, Product, Store, Date, Currency and Sales Channel are conformed dimensions. Warehouse consumes curated outputs for T-SQL serving and reconciliation. Power BI uses the curated Delta star as its Direct Lake source.

The offline runtime starts with Python and CSV. Later phases add Spark and Delta for table processing and DuckDB for reference SQL tests. Fabric, OneLake, Direct Lake and Purview are deployment targets.
