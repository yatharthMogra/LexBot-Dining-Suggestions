#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <s3-bucket-name> [region]"
  exit 1
fi

BUCKET="$1"
REGION="${2:-us-east-1}"

aws s3 sync ./frontend "s3://${BUCKET}" --delete --region "${REGION}"
aws s3 website "s3://${BUCKET}" --index-document index.html --error-document index.html --region "${REGION}"

echo "Frontend deployed to s3://${BUCKET}"
