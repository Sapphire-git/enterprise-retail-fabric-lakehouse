"""Build Gold Delta tables from Silver current/history views using Spark SQL."""
from pathlib import Path
from pyspark.sql import functions as F

HISTORY = """
WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER(PARTITION BY {key}, updated_at ORDER BY arrived_at DESC, revision_id) AS n
  FROM {source}_history
), revisions AS (
  SELECT *, SHA2(CONCAT_WS('|', {key}, CAST(updated_at AS STRING)),256) AS sk,
         updated_at AS valid_from,
         LEAD(updated_at) OVER(PARTITION BY {key} ORDER BY updated_at) AS valid_to
  FROM ranked WHERE n=1
)
SELECT sk,{key},{attributes},valid_from,valid_to,valid_to IS NULL AS is_current
FROM revisions
"""
DIMENSIONS = {
"DimCustomer": ("customers","customer_id","country,currency,segment"),
"DimProduct": ("products","product_id","category_id,name,brand")
}

SALES = """
WITH costs AS (
 SELECT l.line_id, c.unit_cost,
 ROW_NUMBER() OVER(PARTITION BY l.line_id ORDER BY c.effective_on DESC) AS r
 FROM order_lines l JOIN orders o ON l.order_id=o.order_id
 JOIN product_costs c ON l.product_id=c.product_id AND o.currency=c.currency AND c.effective_on<=o.business_date
)
SELECT l.line_id,o.order_id,dc.sk AS customer_sk,dp.sk AS product_sk,
 o.store_id,o.channel_id,o.currency,o.business_date,l.quantity,l.unit_price,l.discount,
 fx.usd_per_unit, c.unit_cost,
 CAST(l.quantity*l.unit_price*fx.usd_per_unit AS DECIMAL(28,8)) AS gross_usd,
 CAST(l.discount*fx.usd_per_unit AS DECIMAL(28,8)) AS discount_usd,
 CAST(l.quantity*c.unit_cost*fx.usd_per_unit AS DECIMAL(28,8)) AS sold_cost_usd
FROM order_lines l JOIN orders o ON l.order_id=o.order_id AND o.status='completed'
LEFT JOIN DimCustomer dc ON o.customer_id=dc.customer_id AND o.ordered_at>=dc.valid_from
 AND (dc.valid_to IS NULL OR o.ordered_at<dc.valid_to)
LEFT JOIN DimProduct dp ON l.product_id=dp.product_id AND o.ordered_at>=dp.valid_from
 AND (dp.valid_to IS NULL OR o.ordered_at<dp.valid_to)
LEFT JOIN exchange_rates fx ON o.business_date=fx.business_date AND o.currency=fx.currency
LEFT JOIN costs c ON l.line_id=c.line_id AND c.r=1
"""
RETURNS = """
SELECT r.refund_id,f.line_id,f.order_id,f.customer_sk,f.product_sk,f.store_id,f.channel_id,
 r.currency, r.refund_date AS business_date, f.business_date AS sale_date, r.quantity,
 CAST(r.amount*fx.usd_per_unit AS DECIMAL(28,8)) AS refund_usd,
 CAST(CASE WHEN r.sellable THEN r.quantity*f.unit_cost*f.usd_per_unit ELSE 0 END AS DECIMAL(28,8)) AS restored_cost_usd
FROM refunds r JOIN FactSales f ON r.line_id=f.line_id AND r.status='settled'
LEFT JOIN exchange_rates fx ON fx.business_date=r.refund_date AND fx.currency=r.currency
"""
INVENTORY = """
WITH choices AS (
 SELECT i.*, w.country, s.currency, c.unit_cost,
 ROW_NUMBER() OVER(PARTITION BY i.business_date,i.warehouse_id,i.product_id ORDER BY c.effective_on DESC) AS r
 FROM inventory_snapshots i JOIN warehouses w ON i.warehouse_id=w.warehouse_id
 LEFT JOIN (SELECT DISTINCT country,currency FROM stores) s ON s.country=w.country
 LEFT JOIN product_costs c ON i.product_id=c.product_id AND s.currency=c.currency AND c.effective_on<=i.business_date
)
SELECT i.business_date,i.warehouse_id,i.product_id,i.available_quantity,dp.sk AS product_sk,
 i.country,i.currency,CAST(i.available_quantity*i.unit_cost*f.usd_per_unit AS DECIMAL(28,8)) AS inventory_value_usd
FROM choices i LEFT JOIN DimProduct dp ON i.product_id=dp.product_id
 AND dp.valid_from<CAST(DATE_ADD(i.business_date,1) AS TIMESTAMP)
 AND (dp.valid_to IS NULL OR dp.valid_to>=CAST(DATE_ADD(i.business_date,1) AS TIMESTAMP))
LEFT JOIN exchange_rates f ON i.business_date=f.business_date AND i.currency=f.currency WHERE i.r=1
"""

def build_gold(spark, root):
    root=Path(root)
    def publish(name,frame,keys,required=()):
        if frame.groupBy(*keys).count().where("count>1").limit(1).count():
            raise ValueError(f"Duplicate Gold grain: {name}")
        for c in (*keys,*required):
            if frame.where(F.col(c).isNull()).limit(1).count():
                raise ValueError(f"Unresolved Gold field: {name}.{c}")
        frame.write.format("delta").mode("overwrite").save(str(root/name))
        spark.read.format("delta").load(str(root/name)).createOrReplaceTempView(name)
    for name,(source,key,attrs) in DIMENSIONS.items():
        publish(name,spark.sql(HISTORY.format(key=key,source=source,attributes=attrs)),["sk"])
    for name,source,key in [("DimStore","stores","store_id"),("DimSalesChannel","channels","channel_id")]:
        publish(name,spark.table(source),[key])
    publish("DimCurrency",spark.table("exchange_rates").select("currency").distinct(),["currency"])
    publish("DimDate",spark.sql("SELECT EXPLODE(SEQUENCE(MIN(business_date),MAX(business_date),INTERVAL 1 DAY)) AS business_date FROM exchange_rates"),["business_date"])
    publish("FactSales",spark.sql(SALES),["line_id"],["customer_sk","product_sk","gross_usd","discount_usd","sold_cost_usd"])
    publish("FactReturns",spark.sql(RETURNS),["refund_id"],["refund_usd","restored_cost_usd"])
    publish("FactInventorySnapshot",spark.sql(INVENTORY),["business_date","warehouse_id","product_id"],["product_sk","inventory_value_usd"])
    # Cross-fact checks: refund quantities cannot exceed sold quantity.
    if spark.sql("""SELECT s.line_id FROM FactSales s JOIN FactReturns r ON s.line_id=r.line_id
                    GROUP BY s.line_id,s.quantity HAVING SUM(r.quantity)>s.quantity""").limit(1).count():
        raise ValueError("Refunded units exceed sold units")
