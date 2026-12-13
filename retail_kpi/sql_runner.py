"""Parameterized DuckDB query, also executable on SQLite test facts."""


def query(db, start, end, cutoff):
    cursor = db.execute("""
    WITH selected AS (
      SELECT * FROM fact_sales WHERE business_date BETWEEN ? AND ?
    ), sales AS (
      SELECT COALESCE(SUM(gross_usd),0) gross_revenue,
             COALESCE(SUM(gross_usd-discount_usd),0) subtotal,
             COALESCE(SUM(sold_cost_usd),0) cost,
             COUNT(DISTINCT order_id) n, SUM(quantity) units FROM selected
    ), events AS (
      SELECT COALESCE(SUM(refund_usd),0) refunds,
             COALESCE(SUM(restored_cost_usd),0) restored
      FROM fact_returns WHERE business_date BETWEEN ? AND ?
    ), cohort AS (
      SELECT COALESCE(SUM(r.refund_usd),0) amount, COALESCE(SUM(r.quantity),0) returned
      FROM fact_returns r JOIN selected s ON s.line_id=r.line_id WHERE r.business_date<=?
    ), totals AS (
      SELECT gross_revenue, subtotal-refunds net_revenue,
             subtotal-refunds-cost+restored gross_profit,
             1.0*(subtotal-amount)/NULLIF(n,0) average_order_value,
             1.0*returned/NULLIF(units,0) return_rate
      FROM sales CROSS JOIN events CROSS JOIN cohort
    )
    SELECT *, 1.0*gross_profit/NULLIF(net_revenue,0) gross_margin FROM totals
    """, [start, end, start, end, cutoff])
    return dict(zip([col[0] for col in cursor.description], cursor.fetchone()))
