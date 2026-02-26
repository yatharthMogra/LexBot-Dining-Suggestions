# Dining Concierge (CC Spring 2026 - Assignment 1)

This repository implements the serverless Dining Concierge chatbot for the assignment:
- Frontend hosted on S3
- API Gateway + Lambda chat API (LF0)
- Amazon Lex bot + Lambda code hook (LF1)
- SQS queue for decoupled suggestions requests
- OpenSearch + DynamoDB for restaurant retrieval
- Scheduled queue worker Lambda (LF2) + SES email delivery

The Yelp dataset is reused from:
- https://github.com/yatharthMogra/Yelp-NYC-DataExtraction

## Repository structure

- `frontend/` - static web chat client
- `lambdas/lf0_chat_proxy.py` - API Lambda; boilerplate + Lex runtime integration
- `lambdas/lf1_lex_hook.py` - Lex code hook; intent handling, slot validation, SQS push
- `lambdas/lf2_queue_worker.py` - scheduled worker; SQS poll, OpenSearch lookup, DynamoDB fetch, SES send
- `scripts/fetch_yelp_dataset.py` - download `all_restaurants.json`
- `scripts/bootstrap_dynamodb.py` - create/seed `yelp-restaurants`
- `scripts/load_to_opensearch.py` - create/load `restaurants` index (`RestaurantID`, `Cuisine`)
- `scripts/deploy_stack.sh` - SAM stack deploy wrapper
- `scripts/deploy_frontend.sh` - S3 frontend deploy
- `scripts/smoke_tests.py` - local smoke tests
- `infra/swagger.yaml` - API contract (assignment-compatible)
- `infra/template.yaml` - AWS SAM stack
- `infra/lex_v2_setup.md` - Lex bot setup checklist

## 1) Prerequisites

- AWS CLI configured with credentials
- AWS SAM CLI installed
- Python 3.10+ recommended
- Verified SES sender and recipient emails (if SES sandbox is active)

Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Copy config template:

```bash
cp .env.example .env
```

## 2) Deploy infra stack

Deploy stack resources (API, Lambdas, SQS, DynamoDB, EventBridge):

```bash
./scripts/deploy_stack.sh <stack-name> <region> <lex-bot-id> <lex-bot-alias-id> <ses-source-email> <opensearch-endpoint>
```

Example:

```bash
./scripts/deploy_stack.sh dining-concierge us-east-1 ABC123DEF TSTALIAS verified@yourdomain.com https://your-domain.us-east-1.es.amazonaws.com
```

## 3) Lex setup

Follow `infra/lex_v2_setup.md`:
- Create intents: `GreetingIntent`, `ThankYouIntent`, `DiningSuggestionsIntent`
- Configure required slots:
  - `Location`, `Cuisine`, `DiningDate`, `DiningTime`, `NumberOfPeople`, `Email`
- Attach `lf1-lex-hook` for dialog + fulfillment code hooks
- Build/test bot, then use bot id + alias id in LF0 env vars

## 4) Load Yelp data

Fetch dataset:

```bash
python3 scripts/fetch_yelp_dataset.py --output data/all_restaurants.json
```

Load DynamoDB:

```bash
python3 scripts/bootstrap_dynamodb.py --region us-east-1 --table yelp-restaurants --input data/all_restaurants.json
```

Load OpenSearch minimal index docs:

```bash
python3 scripts/load_to_opensearch.py --endpoint https://<your-opensearch-endpoint> --index restaurants --input data/all_restaurants.json
```

## 5) Deploy frontend to S3

Update `frontend/config.js` with your API URL:

```js
window.APP_CONFIG = {
  apiUrl: "https://<api-id>.execute-api.<region>.amazonaws.com/v1/chatbot",
};
```

Then deploy:

```bash
./scripts/deploy_frontend.sh <s3-website-bucket> <region>
```

## 6) End-to-end flow

1. User sends message from frontend.
2. API Gateway invokes LF0.
3. LF0 forwards text to Lex (`recognize_text`) and returns Lex response.
4. LF1 validates slots and, when complete, sends request to SQS Q1.
5. EventBridge invokes LF2 every minute.
6. LF2 polls SQS, fetches random cuisine matches from OpenSearch, enriches via DynamoDB, emails suggestions through SES.

## 7) Local validation completed in this repo

Run smoke tests:

```bash
python3 scripts/smoke_tests.py
```

Current result:
- `Smoke tests passed: 4/4`

Also validated:
- Python syntax compile for all Lambda + script modules
- Dataset download and schema check (`1549` records)
- OpenSearch/DynamoDB loader CLIs parse correctly

## 8) Submission checklist

- [ ] API Gateway endpoint deployed and CORS enabled
- [ ] LF0, LF1, LF2 Lambdas configured with correct env vars
- [ ] Lex intents trained and tested
- [ ] `yelp-restaurants` populated
- [ ] OpenSearch `restaurants` index populated (`RestaurantID`, `Cuisine`)
- [ ] EventBridge schedule active at 1 minute
- [ ] SES sender/recipient verified and email sent successfully
- [ ] Frontend hosted in S3 and successfully chats with API
- [ ] Screenshots/log evidence captured for submission demo
