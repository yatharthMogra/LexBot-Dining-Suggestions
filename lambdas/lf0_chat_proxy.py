import json
import os
from typing import Any, Dict

import boto3

from common import extract_latest_user_text, format_bot_response, parse_json_body


AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
LEX_BOT_ID = os.getenv("LEX_BOT_ID", "")
LEX_BOT_ALIAS_ID = os.getenv("LEX_BOT_ALIAS_ID", "")
LEX_LOCALE_ID = os.getenv("LEX_LOCALE_ID", "en_US")
ENABLE_LEX = os.getenv("ENABLE_LEX", "false").lower() == "true"

lex_client = boto3.client("lexv2-runtime", region_name=AWS_REGION)


def _cors_headers() -> Dict[str, str]:
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
        "Access-Control-Allow-Methods": "OPTIONS,POST",
    }


def _http_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json", **_cors_headers()},
        "body": json.dumps(body),
    }


def _boilerplate_response() -> Dict[str, Any]:
    return format_bot_response("I'm still under development. Please come back later.")


def _lex_response(session_id: str, text: str) -> Dict[str, Any]:
    if not all([LEX_BOT_ID, LEX_BOT_ALIAS_ID, LEX_LOCALE_ID]):
        return _boilerplate_response()

    lex_resp = lex_client.recognize_text(
        botId=LEX_BOT_ID,
        botAliasId=LEX_BOT_ALIAS_ID,
        localeId=LEX_LOCALE_ID,
        sessionId=session_id,
        text=text,
    )

    messages = lex_resp.get("messages") or []
    lex_text = (
        messages[0].get("content")
        if messages
        else "Sorry, I could not understand that. Please try again."
    )
    return format_bot_response(lex_text)


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    http_method = event.get("httpMethod") or event.get("requestContext", {}).get(
        "http", {}
    ).get("method")
    if http_method == "OPTIONS":
        return _http_response(200, {"ok": True})

    try:
        request_body = parse_json_body(event)
        text = extract_latest_user_text(request_body)
        session_id = request_body.get("sessionId", "default-session")

        if not text:
            return _http_response(400, {"message": "Missing text in request payload."})

        body = _lex_response(session_id, text) if ENABLE_LEX else _boilerplate_response()
        return _http_response(200, body)
    except Exception as exc:  # pragma: no cover
        return _http_response(500, {"message": f"Internal error: {exc}"})
