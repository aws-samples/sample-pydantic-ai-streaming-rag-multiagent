#!/bin/bash
# Get JWT token from Cognito

set -e

# Get User Pool details from CloudFormation
USER_POOL_ID=$(aws cloudformation describe-stacks \
  --stack-name PydanticAISecurityStack \
  --query 'Stacks[0].Outputs[?OutputKey==`UserPoolId`].OutputValue' \
  --output text)

USER_POOL_CLIENT_ID=$(aws cloudformation describe-stacks \
  --stack-name PydanticAISecurityStack \
  --query 'Stacks[0].Outputs[?OutputKey==`UserPoolClientId`].OutputValue' \
  --output text)

# Prompt for credentials
echo "=========================================="
echo "Cognito Authentication"
echo "=========================================="
echo ""
read -p "Enter email (e.g., test@example.com): " TEST_USER_EMAIL
read -sp "Enter password: " PASSWORD
echo ""
echo ""

echo "Getting JWT token..."
echo ""

# Authenticate and get tokens
AUTH_RESPONSE=$(aws cognito-idp initiate-auth \
  --auth-flow USER_PASSWORD_AUTH \
  --client-id "$USER_POOL_CLIENT_ID" \
  --auth-parameters USERNAME="$TEST_USER_EMAIL",PASSWORD="$PASSWORD" \
  --query 'AuthenticationResult.IdToken' \
  --output text)

if [ -z "$AUTH_RESPONSE" ] || [ "$AUTH_RESPONSE" == "None" ]; then
  echo "❌ Failed to get token"
  exit 1
fi

echo "✅ Token obtained successfully!"
echo ""
echo "JWT Token:"
echo "$AUTH_RESPONSE"
echo ""
echo "Export to environment:"
echo "export JWT_TOKEN='$AUTH_RESPONSE'"
