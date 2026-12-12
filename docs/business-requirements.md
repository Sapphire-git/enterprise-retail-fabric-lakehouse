# Retail requirements

The fictional retailer operates stores and warehouses in the US, UK and France, with web and store sales. Finance reconciles recognized sales and refunds in USD. Merchandising tracks margin and stock availability by product and location. Customer analytics measures purchasing cohorts with synthetic customer identifiers.

Recognize completed order lines on their store-local business date. Recognize settled returns on their refund business date. Exclude tax, shipping, voids and test orders. Convert transaction amounts once using the rate effective on the business date. Quarantine missing FX and ambiguous references. Use decimal arithmetic. Apply order-level metrics after deduplicating order IDs. Report undefined ratios as blank.

| KPI | Definition |
|---|---|
| Gross Revenue | Sum quantity × unit price across completed lines before discounts and refunds |
| Net Revenue | Gross Revenue less line discounts and settled merchandise refunds |
| Gross Profit | Net Revenue less recognized cost of units sold plus cost of sellable units returned |
| Gross Margin % | Gross Profit divided by Net Revenue |
| Average Order Value | Net Revenue attributable to the selected completed order cohort divided by distinct completed orders, using refunds through the report cutoff |
| Sales Growth | Net Revenue change divided by prior comparable period Net Revenue |
| Year-over-Year Growth | Same calculation using the dates shifted one calendar year |
| Return Rate | Units refunded through the report cutoff divided by units sold for the selected order cohort |
| Inventory Turnover | Period cost of goods sold divided by mean daily inventory value at cost |
| Stockout Rate | In-assortment daily product-location observations with zero available units divided by all expected observations. Publish snapshot completeness alongside it |
| Customer Retention | Customers purchasing in both the preceding and current equal-length windows divided by preceding-window purchasers |
| Repeat Purchase Rate | Customers with at least two distinct completed orders in the selected window divided by all purchasing customers in that window |

Acceptance requires independent SQL and Python reconciliation for each published KPI, including partial returns, FX, denominator edge cases and late corrections.
