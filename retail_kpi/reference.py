"""Independent clean CSV oracle. Refunds use their own local event date."""
import csv
from decimal import Decimal as D


def calculate(root, start, end, cutoff):
    def rows(name):
        with (root / (name + ".csv")).open(newline="") as stream:
            return list(csv.DictReader(stream))

    lo, hi = start.isoformat(), end.isoformat()
    rates = {(r["currency"], r["business_date"]): D(r["usd_per_unit"])
             for r in rows("exchange_rates")}
    costs = rows("product_costs")
    orders = {r["order_id"]: r for r in rows("orders") if r["status"] == "completed"}
    gross = subtotal = cost = refunds = restored = cohort_refunds = D(0)
    units = returned = 0
    cohort, lines = set(), {}
    for row in rows("order_lines"):
        order = orders.get(row["order_id"])
        if not order:
            continue
        day, currency = order["business_date"], order["currency"]
        fx = rates[currency, day]
        latest = max((c for c in costs if c["product_id"] == row["product_id"]
                      and c["currency"] == currency and c["effective_on"] <= day),
                     key=lambda c: c["effective_on"])
        unit = D(latest["unit_cost"]) * fx
        selected = lo <= day <= hi
        lines[row["line_id"]] = selected, unit
        if selected:
            qty = int(row["quantity"])
            amount = qty * D(row["unit_price"]) * fx
            gross += amount
            subtotal += amount - D(row["discount"]) * fx
            cost += qty * unit
            units += qty
            cohort.add(row["order_id"])
    for row in rows("refunds"):
        if row["status"] != "settled" or row["line_id"] not in lines:
            continue
        selected, unit = lines[row["line_id"]]
        day = row["refunded_at"][:10]
        amount = D(row["amount"]) * rates[row["currency"], day]
        qty = int(row["quantity"])
        if lo <= day <= hi:
            refunds += amount
            if row["sellable"].lower() == "true":
                restored += qty * unit
        if selected and day <= cutoff.isoformat():
            returned += qty
            cohort_refunds += amount
    net = subtotal - refunds
    profit = net - cost + restored
    return dict(gross_revenue=gross, net_revenue=net, gross_profit=profit,
                gross_margin=profit / net if net else None,
                average_order_value=(subtotal - cohort_refunds) / len(cohort) if cohort else None,
                return_rate=D(returned) / units if units else None)
