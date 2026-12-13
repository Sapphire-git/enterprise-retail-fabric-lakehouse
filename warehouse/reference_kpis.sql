-- DuckDB. Create fact_sales, fact_returns, fact_inventory views from exported Parquet.
-- Edit parameters for the selected window and reporting cutoff.
CREATE OR REPLACE TEMP TABLE parameters AS SELECT DATE '2025-01-10' AS start_date,
 DATE '2025-02-09' AS end_date, DATE '2025-02-10' AS cutoff;
WITH sales AS (
 SELECT SUM(gross_usd) gross, SUM(discount_usd) discounts, SUM(sold_cost_usd) cost
 FROM fact_sales,parameters WHERE business_date BETWEEN start_date AND end_date
), refunds AS (
 SELECT SUM(refund_usd) refund, SUM(restored_cost_usd) restored FROM fact_returns,parameters
 WHERE business_date BETWEEN start_date AND end_date
)
SELECT gross AS gross_revenue, gross-discounts-COALESCE(refund,0) AS net_revenue,
 gross-discounts-COALESCE(refund,0)-cost+COALESCE(restored,0) AS gross_profit,
 (gross-discounts-COALESCE(refund,0)-cost+COALESCE(restored,0)) /
 NULLIF(gross-discounts-COALESCE(refund,0),0) AS gross_margin
FROM sales,refunds;

WITH cohort AS (
 SELECT * FROM fact_sales,parameters WHERE business_date BETWEEN start_date AND end_date
), sales AS (
 SELECT SUM(gross_usd-discount_usd) subtotal,SUM(quantity) units,COUNT(DISTINCT order_id) orders FROM cohort
), refunds AS (
 SELECT SUM(r.refund_usd) amount,SUM(r.quantity) units FROM fact_returns r JOIN cohort c USING(line_id)
 WHERE r.business_date <= c.cutoff
)
SELECT (subtotal-COALESCE(amount,0))/NULLIF(orders,0) AS average_order_value,
 COALESCE(refunds.units,0)/NULLIF(sales.units,0) AS return_rate FROM sales,refunds;

WITH customer_orders AS (
 SELECT customer_sk,COUNT(DISTINCT order_id) orders FROM fact_sales,parameters
 WHERE business_date BETWEEN start_date AND end_date GROUP BY customer_sk
)
-- For true repeat customers, group by natural customer_id from DimCustomer instead of revision key.
SELECT COUNT(*) FILTER(WHERE orders>=2)/NULLIF(COUNT(*),0) AS repeat_purchase_rate_by_revision FROM customer_orders;

WITH inv AS (
 SELECT business_date,SUM(inventory_value_usd) AS value_at_cost,
 COUNT(*) AS observed,SUM(CASE WHEN available_quantity=0 THEN 1 ELSE 0 END) AS stockouts
 FROM fact_inventory,parameters WHERE business_date BETWEEN start_date AND end_date GROUP BY business_date
)
SELECT AVG(value_at_cost) AS avg_daily_inventory, SUM(stockouts)/NULLIF(SUM(observed),0) AS observed_stockout_rate,
 SUM(observed) AS observed_snapshots FROM inv;
-- Assortment expectation, retention and prior/YoY comparisons require the date and natural-key dimensions.
