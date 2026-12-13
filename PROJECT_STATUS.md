# Final framework handoff · 13 December 2026

The offline demonstration is ready. Production acceptance remains open.

| Evidence | Result |
|---|---|
| Python 3.12.14, isolated working copy | 12 tests passed, including 5 fixture, 5 Bronze and 2 finance tests |
| Notebook checks | All 11 compiled. 01, 02, 03 and 09 ran with local setup replacing Git bootstrap. The standalone SQLite notebook ran with Spark disabled. Optional charts skipped without matplotlib. |
| Six KPI calculations | Gross revenue, net revenue, profit, margin, AOV and return rate have Python and SQL implementations. CSV baseline and SQLite scenario tests passed separately. Full DuckDB versus Spark parity awaits execution. |
| Further analytics | Growth, YoY, turnover, stockout, retention and repeat purchase remain outside the verified six-metric comparison. See the business definitions before use. |
| Environment | Direct Git transport was unavailable. Validation combined a local foundation export with published modules retrieved from GitHub. Java, Spark and DuckDB were unavailable. No Fabric resources were provisioned. |

See the [demo and study guide](PROJECT_LEARNING_GUIDE.md) and [release checks](NEXT_SESSION.md).
