import json
import os
import re
from typing import Any, Dict, Optional

import boto3


AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL", "")
ALLOWED_LOCATIONS = {
    "manhattan",
    "midtown",
    "midtown manhattan",
    "upper east side",
    "lower manhattan",
    "east village",
}
sqs = boto3.client("sqs", region_name=AWS_REGION)


def _get_slot_value(event: Dict[str, Any], slot_name: str) -> Optional[str]:
    slots = (
        event.get("sessionState", {})
        .get("intent", {})
        .get("slots", {})
    )
    slot = slots.get(slot_name)
    if not slot:
        return None
    value = slot.get("value", {}).get("interpretedValue")
    return value.strip() if value else None


def _plain_message(text: str) -> list:
    return [{"contentType": "PlainText", "content": text}]


def _response(
    event: Dict[str, Any],
    dialog_action: Dict[str, str],
    intent_state: str,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    intent = event["sessionState"]["intent"]
    intent["state"] = intent_state
    payload = {
        "sessionState": {
            "dialogAction": dialog_action,
            "intent": intent,
            "sessionAttributes": event.get("sessionState", {}).get(
                "sessionAttributes", {}
            ),
        }
    }
    if message:
        payload["messages"] = _plain_message(message)
    return payload


def _elicit_slot(event: Dict[str, Any], slot_name: str, message: str) -> Dict[str, Any]:
    return _response(
        event,
        {"type": "ElicitSlot", "slotToElicit": slot_name},
        "InProgress",
        message=message,
    )


def _close(event: Dict[str, Any], message: str) -> Dict[str, Any]:
    return _response(event, {"type": "Close"}, "Fulfilled", message=message)


def _is_valid_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email or ""))


def _normalize(s: Optional[str]) -> str:
    return (s or "").strip().lower()


def _is_valid_location(location: Optional[str]) -> bool:
    normalized = _normalize(location)
    if not normalized:
        return False
    if normalized in ALLOWED_LOCATIONS:
        return True

    # Accept common Manhattan-area variants returned by Lex.
    location_aliases = (
        "manhattan",
        "midtown",
        "upper east side",
        "ues",
        "lower manhattan",
        "east village",
    )
    return any(alias in normalized for alias in location_aliases)


def _enqueue_request(event: Dict[str, Any]) -> None:
    if not SQS_QUEUE_URL:
        raise ValueError("SQS_QUEUE_URL is not configured.")

    payload = {
        "location": _get_slot_value(event, "Location"),
        "cuisine": _get_slot_value(event, "Cuisine"),
        "diningDate": _get_slot_value(event, "DiningDate"),
        "diningTime": _get_slot_value(event, "DiningTime"),
        "numberOfPeople": _get_slot_value(event, "NumberOfPeople"),
        "email": _get_slot_value(event, "Email"),
        "requestId": event.get("sessionId"),
    }
    sqs.send_message(QueueUrl=SQS_QUEUE_URL, MessageBody=json.dumps(payload))


def _handle_greeting_intent(event: Dict[str, Any]) -> Dict[str, Any]:
    return _close(event, "Hi there, how can I help?")


def _handle_thank_you_intent(event: Dict[str, Any]) -> Dict[str, Any]:
    return _close(event, "You're welcome.")


def _handle_dining_suggestions_intent(event: Dict[str, Any]) -> Dict[str, Any]:
    location = _get_slot_value(event, "Location")
    cuisine = _get_slot_value(event, "Cuisine")
    dining_date = _get_slot_value(event, "DiningDate")
    dining_time = _get_slot_value(event, "DiningTime")
    party_size = _get_slot_value(event, "NumberOfPeople")
    email = _get_slot_value(event, "Email")

    if location and not _is_valid_location(location):
        return _elicit_slot(
            event,
            "Location",
            "Sorry, I can only handle Manhattan areas right now. Please enter a Manhattan location.",
        )
    if email and not _is_valid_email(email):
        return _elicit_slot(event, "Email", "That email looks invalid. Please provide a valid email.")
    if party_size:
        try:
            if int(party_size) <= 0:
                return _elicit_slot(event, "NumberOfPeople", "Please provide a valid party size.")
        except ValueError:
            return _elicit_slot(event, "NumberOfPeople", "Please provide a numeric party size.")

    required = {
        "Location": location,
        "Cuisine": cuisine,
        "DiningDate": dining_date,
        "DiningTime": dining_time,
        "NumberOfPeople": party_size,
        "Email": email,
    }
    for slot_name, value in required.items():
        if not value:
            prompts = {
                "Location": "What Manhattan area are you looking to dine in?",
                "Cuisine": "What cuisine would you like?",
                "DiningDate": "What date are you planning to dine?",
                "DiningTime": "What time should I look for?",
                "NumberOfPeople": "How many people are in your party?",
                "Email": "What email should I send your suggestions to?",
            }
            return _elicit_slot(event, slot_name, prompts[slot_name])

    _enqueue_request(event)
    return _close(
        event,
        "You're all set. I will send restaurant suggestions to your email shortly.",
    )


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    intent_name = event.get("sessionState", {}).get("intent", {}).get("name")
    if intent_name == "GreetingIntent":
        return _handle_greeting_intent(event)
    if intent_name == "ThankYouIntent":
        return _handle_thank_you_intent(event)
    if intent_name == "DiningSuggestionsIntent":
        return _handle_dining_suggestions_intent(event)
    return _close(event, "Sorry, I can only help with dining suggestions right now.")
