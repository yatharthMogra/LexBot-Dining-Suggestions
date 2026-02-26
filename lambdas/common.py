import json
from datetime import datetime, timezone
from typing import Any, Dict, List


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_json_body(event: Dict[str, Any]) -> Dict[str, Any]:
    body = event.get("body", event)
    if isinstance(body, str):
        return json.loads(body)
    return body if isinstance(body, dict) else {}


def extract_latest_user_text(request_body: Dict[str, Any]) -> str:
    messages: List[Dict[str, Any]] = request_body.get("messages", [])
    if not messages:
        return ""
    unstructured = messages[-1].get("unstructured", {})
    return unstructured.get("text", "").strip()


def format_bot_response(text: str) -> Dict[str, Any]:
    return {
        "messages": [
            {
                "type": "unstructured",
                "unstructured": {
                    "id": "bot-msg-1",
                    "text": text,
                    "timestamp": utc_now_iso(),
                },
            }
        ]
    }
