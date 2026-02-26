import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable

import boto3
from opensearchpy import AWSV4SignerAuth, OpenSearch, RequestsHttpConnection, helpers


def read_records(path: Path) -> Iterable[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        payload = json.load(f)
        if not isinstance(payload, list):
            raise ValueError("Input JSON must be a list of restaurant objects.")
        return payload


def os_client(endpoint: str, region: str = "us-east-1") -> OpenSearch:
    host = endpoint.replace("https://", "")
    credentials = boto3.Session().get_credentials()
    auth = AWSV4SignerAuth(credentials, region, "es")
    return OpenSearch(
        hosts=[{"host": host, "port": 443}],
        http_auth=auth,
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
        timeout=60,
    )


def create_index_if_missing(client: OpenSearch, index: str) -> None:
    if client.indices.exists(index=index):
        return
    client.indices.create(
        index=index,
        body={
            "settings": {"index": {"number_of_shards": 1, "number_of_replicas": 0}},
            "mappings": {
                "properties": {
                    "RestaurantID": {"type": "keyword"},
                    "Cuisine": {"type": "keyword"},
                }
            },
        },
    )


def build_actions(records: Iterable[Dict[str, Any]], index: str):
    for r in records:
        business_id = r.get("BusinessID")
        cuisine = r.get("Cuisine")
        if not business_id or not cuisine:
            continue
        yield {
            "_index": index,
            "_id": business_id,
            "_source": {"RestaurantID": business_id, "Cuisine": str(cuisine).title()},
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Load RestaurantID/Cuisine into OpenSearch.")
    parser.add_argument("--endpoint", required=True, help="OpenSearch HTTPS endpoint")
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--index", default="restaurants")
    parser.add_argument("--input", required=True, help="Path to all_restaurants.json")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")

    records = read_records(input_path)
    client = os_client(args.endpoint, args.region)
    create_index_if_missing(client, args.index)
    ok, failed = helpers.bulk(client, build_actions(records, args.index), raise_on_error=False)
    print(f"Indexed {ok} records, failed={len(failed)}")


if __name__ == "__main__":
    main()
