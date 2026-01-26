#!/bin/bash
# Create test user in Cognito User Pool

set -e

# Get User Pool ID from CloudFormation
USER_POOL_ID=$(aws cloudformation describe-stacks \
  --stack-name PydanticAISecurityStack \
  --query 'Stacks[0].Outputs[?OutputKey==`UserPoolId`].OutputValue' \
  --output text)

USER_POOL_CLIENT_ID=$(aws cloudformation describe-stacks \
  --stack-name PydanticAISecurityStack \
  --query 'Stacks[0].Outputs[?OutputKey==`UserPoolClientId`].OutputValue' \
  --output text)

# Prompt for user details
echo "=========================================="
echo "Creating Test User in Cognito"
echo "=========================================="
echo ""
echo "User Pool ID: $USER_POOL_ID"
echo "Client ID: $USER_POOL_CLIENT_ID"
echo ""
read -p "Enter email for test user (e.g., test@example.com): " TEST_USER_EMAIL
read -sp "Enter temporary password (e.g., TempPass123!): " TEMP_PASSWORD
echo ""
read -sp "Enter permanent password (e.g., TestPass123!): " PERMANENT_PASSWORD
echo ""
echo ""

echo "=========================================="
echo "Creating user with provided credentials..."
echo "=========================================="
echo ""

# Create user
echo "Step 1: Creating user..."
aws cognito-idp admin-create-user \
  --user-pool-id "$USER_POOL_ID" \
  --username "$TEST_USER_EMAIL" \
  --user-attributes Name=email,Value="$TEST_USER_EMAIL" Name=email_verified,Value=true \
  --temporary-password "$TEMP_PASSWORD" \
  --message-action SUPPRESS 2>&1 || echo "User may already exist"

echo ""
echo "Step 2: Setting permanent password..."
# Set permanent password
aws cognito-idp admin-set-user-password \
  --user-pool-id "$USER_POOL_ID" \
  --username "$TEST_USER_EMAIL" \
  --password "$PERMANENT_PASSWORD" \
  --permanent

echo ""
echo "=========================================="
echo "✅ Test User Created Successfully!"
echo "=========================================="
echo ""
echo "User created with email: $TEST_USER_EMAIL"
echo ""
echo "User Pool Details:"
echo "  User Pool ID: $USER_POOL_ID"
echo "  Client ID: $USER_POOL_CLIENT_ID"
echo ""
echo "Use these credentials for testing!"
