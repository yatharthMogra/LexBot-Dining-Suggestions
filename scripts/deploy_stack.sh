#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 6 ]]; then
  echo "Usage: $0 <stack-name> <region> <lex-bot-id> <lex-bot-alias-id> <ses-source-email> <opensearch-endpoint>"
  exit 1
fi

STACK_NAME="$1"
REGION="$2"
LEX_BOT_ID="$3"
LEX_BOT_ALIAS_ID="$4"
SES_SOURCE_EMAIL="$5"
OPENSEARCH_ENDPOINT="$6"

sam build -t infra/template.yaml
sam deploy \
  --stack-name "${STACK_NAME}" \
  --region "${REGION}" \
  --capabilities CAPABILITY_IAM \
  --resolve-s3 \
  --parameter-overrides \
    StageName=dev \
    LexBotId="${LEX_BOT_ID}" \
    LexBotAliasId="${LEX_BOT_ALIAS_ID}" \
    SesSourceEmail="${SES_SOURCE_EMAIL}" \
    OpenSearchEndpoint="${OPENSEARCH_ENDPOINT}"
