"""Build clean retail sources or an identifiable quality scenario."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from random import Random


MARKETS = [
    ("US", "USD", "America/New_York", -5, "1.00"),
    ("GB", "GBP", "Europe/London", 0, "1.27"),
    ("FR", "EUR", "Europe/Paris", 1, "1.09"),
]


def generate(seed: int, order_count: int, anomalies: bool = False):
    if order_count < 1:
        raise ValueError("order_count must be at least 1")

    rng = Random(seed)
    first_day = datetime(2025, 1, 10, 10, tzinfo=timezone.utc)
    initial = first_day.isoformat()
    data = {
        "categories": [{"category_id": "CAT1", "name": "Home"},
                       {"category_id": "CAT2", "name": "Electronics"}],
        "products": [],
        "customers": [],
        "channels": [{"channel_id": "WEB", "name": "Web"},
                     {"channel_id": "STORE", "name": "Store"}],
        "stores": [],
        "warehouses": [],
        "suppliers": [],
        "promotions": [{
            "promotion_id": "PROMO1", "name": "January offer",
            "starts_on": "2025-01-10", "ends_on": "2025-02-10",
        }],
        "exchange_rates": [],
        "product_costs": [],
        "orders": [],
        "order_lines": [],
        "payments": [],
        "refunds": [],
        "inventory_snapshots": [],
    }
    for country, currency, zone, _, _ in MARKETS:
        data["stores"].append(dict(store_id=f"S-{country}", country=country,
                                   currency=currency, timezone=zone))
        data["warehouses"].append(dict(warehouse_id=f"W-{country}", country=country,
                                       timezone=zone))
        data["suppliers"].append(dict(supplier_id=f"SUP-{country}", country=country,
                                      name=f"Synthetic supplier {country}"))
        for number in range(1, 5):
            data["customers"].append(dict(customer_id=f"C-{country}-{number}",
                                          country=country, currency=currency, segment="Standard",
                                          updated_at=initial, arrived_at=initial))

    for number in range(1, 5):
        product = f"P{number}"
        data["products"].append(dict(product_id=product, category_id=f"CAT{1 + number % 2}",
                                     name=f"Synthetic item {number}",
                                     updated_at=initial, arrived_at=initial))
        for _, currency, _, _, rate in MARKETS:
            cost = (Decimal(5 + number) / Decimal(rate)).quantize(Decimal("0.01"))
            data["product_costs"].append(dict(product_id=product, effective_on="2025-01-10",
                                              currency=currency, unit_cost=str(cost)))

    for offset in range(32):
        day = (first_day + timedelta(days=offset)).date().isoformat()
        for country, currency, _, _, rate in MARKETS:
            data["exchange_rates"].append(dict(business_date=day, currency=currency,
                                              usd_per_unit=rate))
            for product in data["products"]:
                data["inventory_snapshots"].append(
                    dict(business_date=day, warehouse_id=f"W-{country}",
                         product_id=product["product_id"], available_quantity=rng.randrange(25))
                )

    for index in range(order_count):
        country, currency, _, utc_offset, _ = MARKETS[index % len(MARKETS)]
        order_time = (first_day + timedelta(days=index % 30, minutes=rng.randrange(480)))
        local_time = order_time.astimezone(timezone(timedelta(hours=utc_offset)))
        key = f"O{index + 1:06}"
        data["orders"].append(dict(
            order_id=key, customer_id=f"C-{country}-{rng.randint(1, 4)}", store_id=f"S-{country}",
            channel_id=rng.choice(["WEB", "STORE"]), currency=currency,
            ordered_at=local_time.isoformat(), business_date=local_time.date().isoformat(),
            status="completed", updated_at=order_time.isoformat(), arrived_at=order_time.isoformat(),
        ))
        amount = Decimal(0)
        for line_index, product in enumerate(rng.sample(data["products"], rng.randint(1, 3)), 1):
            line_key = f"{key}-{line_index}"
            quantity = rng.randint(2, 5)
            price = Decimal(rng.randrange(1200, 8500)).scaleb(-2)
            discount = Decimal("2.00") if index % 3 == 0 else Decimal("0.00")
            data["order_lines"].append(dict(
                line_id=line_key, order_id=key, product_id=product["product_id"],
                promotion_id="PROMO1" if discount else "", quantity=quantity,
                unit_price=str(price), discount=str(discount),
            ))
            amount += quantity * price - discount
            if index % 5 == 0 and line_index == 1:
                refund = ((quantity * price - discount) / quantity).quantize(Decimal("0.01"))
                data["refunds"].append(dict(
                    refund_id=f"R-{line_key}", line_id=line_key, currency=currency, quantity=1,
                    amount=str(refund), status="settled", sellable="true",
                    refunded_at=(local_time + timedelta(days=1)).isoformat(),
                ))
        data["payments"].append(dict(
            payment_id=f"PAY-{key}", order_id=key, currency=currency,
            amount=str(amount), status="settled", paid_at=local_time.isoformat(),
        ))

    if not anomalies:
        return data, []
    return data, inject_scenarios(data)


def inject_scenarios(data):
    """Append replayable source defects and authoritative revisions."""
    order = data["orders"][0]
    line = data["order_lines"][0]
    product = data["products"][0]
    customer = data["customers"][0]
    data["orders"].append(order.copy())
    data["orders"].append(dict(order, status="void",
                               updated_at="2025-02-01T12:00:00+00:00",
                               arrived_at="2025-02-03T12:00:00+00:00"))
    data["orders"].append(dict(order, order_id="O-LATE",
                               arrived_at="2025-03-01T12:00:00+00:00"))
    data["orders"].append(dict(order, order_id="O-MISSING", currency=""))
    data["order_lines"].append(dict(line, line_id="L-INVALID", quantity=-1))
    data["products"].append(dict(product, product_id="P-EVOLVED", brand="Synthetic Brand"))
    data["products"].append(dict(product, name="Revised synthetic item",
                                 updated_at="2025-01-20T12:00:00+00:00",
                                 arrived_at="2025-01-21T12:00:00+00:00"))
    data["customers"].append(dict(customer, segment="Loyal",
                                  updated_at="2025-01-18T12:00:00+00:00",
                                  arrived_at="2025-01-19T12:00:00+00:00"))
    return [
        ("duplicate", "orders", order["order_id"]),
        ("historical_correction", "orders", order["order_id"]),
        ("late_arrival", "orders", "O-LATE"),
        ("missing_value", "orders", "O-MISSING"),
        ("invalid_quantity", "order_lines", "L-INVALID"),
        ("schema_evolution", "products_v2", "P-EVOLVED"),
        ("changing_product", "products", product["product_id"]),
        ("changing_customer", "customers", customer["customer_id"]),
    ]
