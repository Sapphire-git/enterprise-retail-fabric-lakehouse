# Retail analytics engineering handoff

## Five-minute presentation

1. **Business problem** (45 seconds). Finance needs daily profit across three markets. A return can arrive weeks after the sale. Ask which date should change the dashboard.
2. **Design** (60 seconds). Show the [pipeline](docs/fabric-deployment.md). Trace one order from its checksum through a versioned customer record to a sales line. Explain why refunds have their own fact.
3. **Live demonstration** (90 seconds). Open the [standalone notebook](notebooks/retail_fabric_walkthrough.ipynb), leave USE_SPARK false and run all cells. Point out the January 18 customer revision. January 17 contributes $19.80 in revenue and $6.60 profit. February 2 contributes −$10.80 and −$4.20. Together they produce $9.00 revenue, $2.40 profit and a 26.67% margin.
4. **Evidence** (60 seconds). Run the tests in the README. In the cutoff test, a $20 sale belongs to day one. A $10 refund on day two leaves day-one revenue unchanged while reducing that order cohort’s AOV to $10. Change the cutoff back to day one and the return rate becomes zero.
5. **Release decision** (45 seconds). Show [validation scope](PROJECT_STATUS.md). Explain which checks still need distributed execution and a workspace.

## Reading sequence

Use notebooks 01–03 for data and rejection rules, 04–06 for version history and fact grain, 07–08 for reconciliation and replay, 09 for operations and 10 for integration. The standalone notebook uses a tiny teaching dataset. The seeded 100-order CSV test separately expects USD 37,956.2365 net and 32,950.5915 profit from January 10 through February 8, 2025, with a February 10 cohort cutoff.

## Interview practice

Answer each question with a design choice, its failure mode and a test. Use the linked source material to check your reasoning.

### Intake

1. How do you detect changed bytes?
2. Why retain raw data?
3. What identifies a replay?
4. How do you prove no rows disappeared?
5. When should a batch fail?

Review [Bronze checks](tests/test_bronze.py).

### Silver

6. Why keep arrival and event times?
7. How would you break timestamp ties?
8. What makes a MERGE repeatable?
9. How should new columns enter?
10. When should you quarantine a row?

Review [Silver implementation](retail_spark/silver.py).

### Modeling

11. What is the sales grain?
12. Why separate refunds?
13. How does a late segment affect history?
14. Why use half-open intervals?
15. Which keys identify repeat buyers?

Review [Gold joins](retail_spark/gold.py).

### Finance

16. Why can a day have negative revenue?
17. Which FX rate applies to refunds?
18. Why restore only sellable cost?
19. How does AOV differ from daily revenue?
20. What should zero denominators return?

Review [Financial tests](tests/test_reconciliation.py).

### Performance

21. What causes small files?
22. How would you measure skew?
23. When would you broadcast FX?
24. How would you detect join inflation?
25. What evidence supports partitioning?

Review [Performance notebook](notebooks/08_performance_and_reconciliation.ipynb).

### Operations

26. What happens after a failed comparison?
27. How would you replay a corrected batch?
28. How do you test RLS?
29. What should an alert contain?
30. What evidence is needed before go-live?

Review [Recovery procedure](docs/fabric-deployment.md).
