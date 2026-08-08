#!/usr/bin/env bash
set -euo pipefail

: "${AWS_REGION:?Set AWS_REGION}"
: "${BEDROCK_MODEL_ID:?Set BEDROCK_MODEL_ID to a structured-output capable model}"
: "${CLOUDX_ADMIN_TOKEN:?Set CLOUDX_ADMIN_TOKEN}"

app_name="${CLOUDX_APP_NAME:-cloudx}"
account_id="$(aws sts get-caller-identity --query Account --output text)"
repository="$account_id.dkr.ecr.$AWS_REGION.amazonaws.com/$app_name"
aws ecr describe-repositories --repository-names "$app_name" --region "$AWS_REGION" >/dev/null 2>&1 || \
  aws ecr create-repository --repository-name "$app_name" --region "$AWS_REGION" >/dev/null
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$account_id.dkr.ecr.$AWS_REGION.amazonaws.com"
docker build --platform linux/amd64 -t "$app_name:latest" .
docker tag "$app_name:latest" "$repository:latest"
docker push "$repository:latest"
aws cloudformation deploy --stack-name "$app_name" --template-file infra/aws-apprunner.yml \
  --capabilities CAPABILITY_NAMED_IAM --region "$AWS_REGION" \
  --parameter-overrides AppName="$app_name" ImageIdentifier="$repository:latest" \
  BedrockModelId="$BEDROCK_MODEL_ID" AdminToken="$CLOUDX_ADMIN_TOKEN"
aws cloudformation describe-stacks --stack-name "$app_name" --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`ServiceUrl`].OutputValue' --output text
