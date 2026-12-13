import sqlite3
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from retail_fixture.__main__ import write_batch
from retail_kpi.reference import calculate
from retail_kpi.sql_runner import query


class Reconciliation(unittest.TestCase):
    def test_csv_baseline(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "clean"
            write_batch(root, 42, 100, False)
            result = calculate(root, date(2025, 1, 10), date(2025, 2, 8), date(2025, 2, 10))
            self.assertEqual(str(result["net_revenue"]), "37956.2365")
            self.assertEqual(str(result["gross_profit"]), "32950.5915")

    def test_event_and_cohort(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
        CREATE TABLE fact_sales(business_date,line_id,order_id,quantity,gross_usd,discount_usd,sold_cost_usd);
        CREATE TABLE fact_returns(business_date,line_id,quantity,refund_usd,restored_cost_usd);
        INSERT INTO fact_sales VALUES ('2025-01-01',1,1,2,22,2,12);
        INSERT INTO fact_returns VALUES ('2025-01-02',1,1,10,6);
        """)
        first, last = "2025-01-01", "2025-01-02"
        self.assertEqual(query(db, first, first, last), dict(
            gross_revenue=22, net_revenue=20, gross_profit=8, gross_margin=.4,
            average_order_value=10, return_rate=.5))
        self.assertEqual(query(db, first, first, first)["return_rate"], 0)
        self.assertEqual(query(db, first, last, last)["gross_profit"], 4)
        self.assertIsNone(query(db, last, last, last)["average_order_value"])
