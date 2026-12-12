"""Write a new fixture batch without modifying existing output."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from .generator import generate


def write_batch(output: Path, seed: int, orders: int, anomalies: bool):
    contract_path = Path(__file__).resolve().parents[1] / "contracts" / "retail-v1.json"
    sources = json.loads(contract_path.read_text(encoding="utf-8"))["sources"]
    data, scenarios = generate(seed, orders, anomalies)
    evolved = [row for row in data["products"] if "brand" in row]
    data["products"] = [row for row in data["products"] if "brand" not in row]
    if evolved:
        data["products_v2"] = evolved

    output.mkdir(parents=True, exist_ok=False)
    manifest = {"seed": seed, "orders": orders, "anomalies": anomalies, "files": {}}
    for source, rows in data.items():
        base = "products" if source == "products_v2" else source
        columns = [col["name"] for col in sources[base]["columns"]]
        version = 1
        if source == "products_v2":
            evolution = json.loads(contract_path.with_name("products-v2.json").read_text(encoding="utf-8"))
            columns = [col["name"] for col in evolution["sources"]["products"]["columns"]]
            version = evolution["schema_version"]
        file = output / f"{source}.csv"
        with file.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        manifest["files"][file.name] = {
            "source": base,
            "version": version,
            "rows": len(rows),
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        }
    manifest["scenarios"] = [
        {"case": case, "source": source, "key": key} for case, source, key in scenarios
    ]
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--orders", type=int, default=100)
    parser.add_argument("--anomalies", action="store_true")
    args = parser.parse_args()
    try:
        write_batch(args.output, args.seed, args.orders, args.anomalies)
    except (ValueError, FileExistsError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
