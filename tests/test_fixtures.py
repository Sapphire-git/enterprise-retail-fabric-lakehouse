import csv
from datetime import date, datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from retail_fixture.generator import generate
from retail_fixture.__main__ import write_batch


CONTRACT = json.loads(Path("contracts/retail-v1.json").read_text(encoding="utf-8"))


class FixtureTests(unittest.TestCase):
    def test_clean_sources_follow_contract(self):
        data, scenarios = generate(42, 100)
        self.assertEqual(set(data), set(CONTRACT["sources"]))
        self.assertEqual(scenarios, [])
        for name, spec in CONTRACT["sources"].items():
            keys = set()
            for row in data[name]:
                self.assertEqual(set(row), {column["name"] for column in spec["columns"]})
                key = tuple(row[field] for field in spec["primary_key"])
                self.assertNotIn(key, keys)
                keys.add(key)
                for column in spec["columns"]:
                    value = row[column["name"]]
                    if value == "":
                        self.assertTrue(column["nullable"])
                        continue
                    if column["type"] == "timestamp":
                        self.assertIsNotNone(datetime.fromisoformat(value).utcoffset())
                    elif column["type"] == "date":
                        date.fromisoformat(value)
                    elif column["type"] == "integer":
                        self.assertIsInstance(value, int)
                    elif column["type"] == "decimal":
                        self.assertTrue(Decimal(value).is_finite())
                    elif column["type"] == "boolean":
                        self.assertIn(value, {"true", "false"})
                    if "references" in column:
                        ref = column["references"]
                        self.assertIn(value, {target[ref["column"]] for target in data[ref["source"]]})

    def test_volume_and_seed(self):
        self.assertEqual(len(generate(7, 1)[0]["orders"]), 1)
        self.assertEqual(len(generate(7, 150)[0]["orders"]), 150)
        self.assertNotEqual(generate(7, 5), generate(8, 5))
        with self.assertRaises(ValueError):
            generate(7, 0)

    def test_payments_partial_refunds_and_fx(self):
        data, _ = generate(42, 50)
        totals = {order["order_id"]: Decimal(0) for order in data["orders"]}
        lines = {line["line_id"]: line for line in data["order_lines"]}
        for line in lines.values():
            totals[line["order_id"]] += line["quantity"] * Decimal(line["unit_price"]) - Decimal(line["discount"])
        for payment in data["payments"]:
            self.assertEqual(Decimal(payment["amount"]), totals[payment["order_id"]])
        for refund in data["refunds"]:
            self.assertLess(refund["quantity"], lines[refund["line_id"]]["quantity"])
        rates = {(row["business_date"], row["currency"]) for row in data["exchange_rates"]}
        for order in data["orders"]:
            self.assertIn((order["business_date"], order["currency"]), rates)
            self.assertEqual(datetime.fromisoformat(order["ordered_at"]).date().isoformat(),
                             order["business_date"])

    def test_anomalies_are_real_and_traceable(self):
        data, cases = generate(42, 1, anomalies=True)
        self.assertEqual(len(cases), 8)
        orders = data["orders"]
        self.assertEqual(orders[0], orders[1])
        self.assertEqual(orders[0]["order_id"], orders[2]["order_id"])
        self.assertNotEqual(orders[0]["status"], orders[2]["status"])
        self.assertGreater(orders[3]["arrived_at"], orders[3]["updated_at"])
        self.assertEqual(orders[4]["currency"], "")
        self.assertLess(data["order_lines"][-1]["quantity"], 0)
        self.assertIn("brand", data["products"][-2])
        self.assertNotEqual(data["products"][0]["name"], data["products"][-1]["name"])
        self.assertNotEqual(data["customers"][0]["segment"], data["customers"][-1]["segment"])

    def test_cli_is_reproducible_and_preserves_existing_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = [Path(directory) / name for name in ("first", "second")]
            for path in (first, second):
                subprocess.run(
                    [sys.executable, "-m", "retail_fixture", "--output", str(path),
                     "--seed", "14", "--orders", "9", "--anomalies"], check=True
                )
            manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(set(manifest["files"]), {file.name for file in first.glob("*.csv")})
            for file in first.iterdir():
                self.assertEqual(file.read_bytes(), (second / file.name).read_bytes())
                if file.suffix == ".csv":
                    entry = manifest["files"][file.name]
                    self.assertEqual(entry["sha256"], hashlib.sha256(file.read_bytes()).hexdigest())
                    with file.open(newline="", encoding="utf-8") as stream:
                        self.assertEqual(entry["rows"], sum(1 for _ in csv.DictReader(stream)))
            self.assertEqual(manifest["files"]["products_v2.csv"]["version"], 2)
            with self.assertRaises(FileExistsError):
                write_batch(first, 1, 2, False)
            self.assertEqual((first / "manifest.json").read_bytes(),
                             (second / "manifest.json").read_bytes())
