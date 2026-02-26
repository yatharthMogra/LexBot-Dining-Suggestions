import json
import os
import sys

PROJECT_ROOT = "/Users/yatharth/code/yelp-cc-a1"
sys.path.append(f"{PROJECT_ROOT}/lambdas")

import lf0_chat_proxy  # noqa: E402
import lf1_lex_hook  # noqa: E402
import lf2_queue_worker  # noqa: E402


def test_lf0_boilerplate() -> None:
    os.environ["ENABLE_LEX"] = "false"
    event = {
        "body": json.dumps(
            {
                "sessionId": "local-session-1",
                "messages": [{"unstructured": {"text": "hello"}}],
            }
        )
    }
    response = lf0_chat_proxy.handler(event, None)
    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert "under development" in body["messages"][0]["unstructured"]["text"]


def test_lf1_greeting() -> None:
    event = {
        "sessionId": "lex-local-1",
        "sessionState": {"intent": {"name": "GreetingIntent", "slots": {}}, "sessionAttributes": {}},
    }
    response = lf1_lex_hook.handler(event, None)
    assert "Hi there" in response["messages"][0]["content"]


def test_lf1_location_validation() -> None:
    event = {
        "sessionId": "lex-local-2",
        "sessionState": {
            "intent": {
                "name": "DiningSuggestionsIntent",
                "slots": {"Location": {"value": {"interpretedValue": "New Delhi"}}},
            },
            "sessionAttributes": {},
        },
    }
    response = lf1_lex_hook.handler(event, None)
    assert "Manhattan" in response["messages"][0]["content"]


def test_lf2_email_formatting() -> None:
    text = lf2_queue_worker._compose_email(
        {
            "cuisine": "Japanese",
            "numberOfPeople": "2",
            "diningDate": "today",
            "diningTime": "7 pm",
        },
        [
            {"Name": "Sushi Nakazawa", "Address": "23 Commerce St"},
            {"Name": "Jin Ramen", "Address": "3183 Broadway"},
            {"Name": "Nikko", "Address": "1280 Amsterdam Ave"},
        ],
    )
    assert "Japanese restaurant suggestions for 2 people" in text
    assert "Sushi Nakazawa" in text


if __name__ == "__main__":
    tests = [
        test_lf0_boilerplate,
        test_lf1_greeting,
        test_lf1_location_validation,
        test_lf2_email_formatting,
    ]
    passed = 0
    for test in tests:
        test()
        passed += 1
    print(f"Smoke tests passed: {passed}/{len(tests)}")
