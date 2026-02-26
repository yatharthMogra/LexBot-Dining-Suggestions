import argparse
import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Iterable

import boto3


def _to_decimal(value: Any) -> Any:
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, list):
        return [_to_decimal(v) for v in value]
    if isinstance(value, dict):
        return {k: _to_decimal(v) for k, v in value.items()}
    return value


def create_table_if_missing(region: str, table_name: str) -> None:
    ddb = boto3.client("dynamodb", region_name=region)
    existing = ddb.list_tables().get("TableNames", [])
    if table_name in existing:
        return
    ddb.create_table(
        TableName=table_name,
        KeySchema=[{"AttributeName": "BusinessID", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "BusinessID", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    waiter = ddb.get_waiter("table_exists")
    waiter.wait(TableName=table_name)


def load_records(path: Path) -> Iterable[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        records = json.load(f)
        if not isinstance(records, list):
            raise ValueError("Input JSON must be an array of restaurant records.")
        return records


def seed_table(region: str, table_name: str, records: Iterable[Dict[str, Any]]) -> int:
    ddb = boto3.resource("dynamodb", region_name=region)
    table = ddb.Table(table_name)
    inserted = 0
    with table.batch_writer(overwrite_by_pkeys=["BusinessID"]) as batch:
        for record in records:
            if "BusinessID" not in record:
                continue
            batch.put_item(Item=_to_decimal(record))
            inserted += 1
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description="Create and seed yelp-restaurants DynamoDB table.")
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--table", default="yelp-restaurants")
    parser.add_argument("--input", required=True, help="Path to all_restaurants.json")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")

    create_table_if_missing(args.region, args.table)
    records = load_records(input_path)
    count = seed_table(args.region, args.table, records)
    print(f"Inserted/updated {count} records into {args.table}.")


if __name__ == "__main__":
    main()
