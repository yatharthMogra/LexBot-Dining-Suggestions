import json
import os
import random
from typing import Any, Dict, List

import boto3
from opensearchpy import AWSV4SignerAuth, OpenSearch, RequestsHttpConnection


AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL", "")
DDB_TABLE_NAME = os.getenv("DDB_TABLE_NAME", "yelp-restaurants")
OPENSEARCH_ENDPOINT = os.getenv("OPENSEARCH_ENDPOINT", "")
OPENSEARCH_INDEX = os.getenv("OPENSEARCH_INDEX", "restaurants")
SES_SOURCE_EMAIL = os.getenv("SES_SOURCE_EMAIL", "")

sqs = boto3.client("sqs", region_name=AWS_REGION)
ses = boto3.client("ses", region_name=AWS_REGION)
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
table = dynamodb.Table(DDB_TABLE_NAME)


def _os_client() -> OpenSearch:
    endpoint = OPENSEARCH_ENDPOINT.replace("https://", "")
    credentials = boto3.Session().get_credentials()
    auth = AWSV4SignerAuth(credentials, AWS_REGION, "es")
    return OpenSearch(
        hosts=[{"host": endpoint, "port": 443}],
        http_auth=auth,
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
        timeout=30,
    )


def _receive_messages(max_messages: int = 5) -> List[Dict[str, Any]]:
    resp = sqs.receive_message(
        QueueUrl=SQS_QUEUE_URL,
        MaxNumberOfMessages=max_messages,
        WaitTimeSeconds=2,
        VisibilityTimeout=60,
    )
    return resp.get("Messages", [])


def _search_restaurant_ids(cuisine: str, limit: int = 20) -> List[str]:
    client = _os_client()
    body = {
        "size": limit,
        "query": {"term": {"Cuisine": cuisine.title()}},
        "_source": ["RestaurantID"],
    }
    resp = client.search(index=OPENSEARCH_INDEX, body=body)
    hits = resp.get("hits", {}).get("hits", [])
    return [h["_source"]["RestaurantID"] for h in hits if h.get("_source", {}).get("RestaurantID")]


def _fetch_restaurants(restaurant_ids: List[str]) -> List[Dict[str, Any]]:
    restaurants: List[Dict[str, Any]] = []
    for rid in restaurant_ids:
        item = table.get_item(Key={"BusinessID": rid}).get("Item")
        if item:
            restaurants.append(item)
    return restaurants


def _compose_email(request_payload: Dict[str, Any], restaurants: List[Dict[str, Any]]) -> str:
    cuisine = request_payload.get("cuisine", "requested")
    people = request_payload.get("numberOfPeople", "your party")
    date = request_payload.get("diningDate", "your date")
    time = request_payload.get("diningTime", "your time")

    lines = [
        f"Hello! Here are my {cuisine} restaurant suggestions for {people} people, for {date} at {time}:",
    ]
    for idx, r in enumerate(restaurants, start=1):
        lines.append(f"{idx}. {r.get('Name', 'Unknown')}, located at {r.get('Address', 'N/A')}")
    lines.append("Enjoy your meal!")
    return "\n".join(lines)


def _send_email(to_email: str, body: str) -> str:
    resp = ses.send_email(
        Source=SES_SOURCE_EMAIL,
        Destination={"ToAddresses": [to_email]},
        Message={
            "Subject": {"Data": "Your Dining Concierge Suggestions"},
            "Body": {"Text": {"Data": body}},
        },
    )
    return resp.get("MessageId", "unknown")


def _delete_message(receipt_handle: str) -> None:
    sqs.delete_message(QueueUrl=SQS_QUEUE_URL, ReceiptHandle=receipt_handle)


def _process_message(message: Dict[str, Any]) -> None:
    payload = json.loads(message["Body"])
    cuisine = (payload.get("cuisine") or "").strip()
    email = (payload.get("email") or "").strip()
    if not cuisine or not email:
        _delete_message(message["ReceiptHandle"])
        return

    ids = _search_restaurant_ids(cuisine)
    if not ids:
        _delete_message(message["ReceiptHandle"])
        return

    sample_ids = random.sample(ids, k=min(3, len(ids)))
    restaurants = _fetch_restaurants(sample_ids)
    if not restaurants:
        _delete_message(message["ReceiptHandle"])
        return

    email_body = _compose_email(payload, restaurants)
    message_id = _send_email(email, email_body)
    print(f"LF2_EMAIL_SENT to={email} message_id={message_id} body=\n{email_body}")
    _delete_message(message["ReceiptHandle"])


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    if not all([SQS_QUEUE_URL, OPENSEARCH_ENDPOINT, DDB_TABLE_NAME, SES_SOURCE_EMAIL]):
        raise ValueError("Missing required environment variables for LF2.")

    processed = 0
    messages = _receive_messages()
    for msg in messages:
        try:
            _process_message(msg)
            processed += 1
        except Exception as exc:
            print(f"LF2_PROCESSING_ERROR error={exc}")
            continue

    return {"processedMessages": processed}
