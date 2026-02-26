import argparse
from pathlib import Path

import requests


DEFAULT_URL = "https://raw.githubusercontent.com/yatharthMogra/Yelp-NYC-DataExtraction/dev/data/all_restaurants.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Yelp all_restaurants.json dataset.")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output", default="data/all_restaurants.json")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    resp = requests.get(args.url, timeout=60)
    resp.raise_for_status()
    output.write_bytes(resp.content)
    print(f"Downloaded dataset to {output}")


if __name__ == "__main__":
    main()
