#!/bin/bash
# Test Basic Q&A API

set -e

# Get API endpoint
API_ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name PydanticAIBasicAgentStack \
  --query 'Stacks[0].Outputs[?OutputKey==`ChatEndpoint`].OutputValue' \
  --output text)

# Get JWT token
echo "Getting JWT token..."
JWT_TOKEN=$(./scripts/get_token.sh 2>/dev/null | grep "eyJ" | head -1)

if [ -z "$JWT_TOKEN" ]; then
  echo "Failed to get JWT token"
  exit 1
fi

echo "Testing Basic Q&A API..."
echo "Endpoint: $API_ENDPOINT"
echo ""

# Test the API
curl -X POST "$API_ENDPOINT" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is AWS Lambda in one sentence?"}' \
  -w "\n\nHTTP Status: %{http_code}\n"

echo ""
