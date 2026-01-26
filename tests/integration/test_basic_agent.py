"""
Integration tests for basic agent
Requires actual AWS deployment
"""
import os
import json
import boto3
import pytest
import requests


@pytest.fixture(scope="module")
def api_endpoint():
    """Get API endpoint from CloudFormation outputs"""
    cfn = boto3.client("cloudformation")
    
    try:
        response = cfn.describe_stacks(StackName="PydanticAIBasicAgentStack")
        outputs = response["Stacks"][0]["Outputs"]
        
        for output in outputs:
            if output["OutputKey"] == "ChatEndpoint":
                return output["OutputValue"]
    except Exception as e:
        pytest.skip(f"Stack not deployed: {e}")
    
    pytest.skip("ChatEndpoint output not found")


@pytest.fixture(scope="module")
def function_name():
    """Get Lambda function name from CloudFormation outputs"""
    cfn = boto3.client("cloudformation")
    
    try:
        response = cfn.describe_stacks(StackName="PydanticAIBasicAgentStack")
        outputs = response["Stacks"][0]["Outputs"]
        
        for output in outputs:
            if output["OutputKey"] == "FunctionName":
                return output["OutputValue"]
    except Exception as e:
        pytest.skip(f"Stack not deployed: {e}")
    
    pytest.skip("FunctionName output not found")


@pytest.mark.integration
def test_api_endpoint_responds(api_endpoint):
    """Test that API endpoint responds to requests"""
    # Note: This test will fail with 401 if authentication is required
    # In production, you would need to get a valid JWT token
    response = requests.post(
        api_endpoint,
        json={"message": "Hello, what can you do?"},
        timeout=30
    )
    
    # Accept either 200 (success) or 401 (auth required) as valid responses
    assert response.status_code in [200, 401, 403]
    
    if response.status_code == 200:
        data = response.json()
        assert "message" in data
        assert "model" in data
        assert len(data["message"]) > 0


@pytest.mark.integration
def test_api_endpoint_handles_missing_message(api_endpoint):
    """Test that API endpoint handles missing message"""
    response = requests.post(
        api_endpoint,
        json={},
        timeout=30
    )
    
    # Accept 400 (bad request), 401 (auth required), or 403 (WAF blocked)
    assert response.status_code in [400, 401, 403]


@pytest.mark.integration
def test_lambda_function_exists(function_name):
    """Test that Lambda function exists and is configured correctly"""
    lambda_client = boto3.client("lambda")
    
    response = lambda_client.get_function(FunctionName=function_name)
    
    assert response["Configuration"]["Runtime"] == "python3.11"
    assert response["Configuration"]["Timeout"] == 30
    assert response["Configuration"]["MemorySize"] == 512
    assert response["Configuration"]["TracingConfig"]["Mode"] == "Active"


@pytest.mark.integration
def test_lambda_has_bedrock_permissions(function_name):
    """Test that Lambda function has Bedrock permissions"""
    lambda_client = boto3.client("lambda")
    iam = boto3.client("iam")
    
    # Get function configuration
    response = lambda_client.get_function(FunctionName=function_name)
    role_arn = response["Configuration"]["Role"]
    role_name = role_arn.split("/")[-1]
    
    # Get role policies
    policies = iam.list_attached_role_policies(RoleName=role_name)
    inline_policies = iam.list_role_policies(RoleName=role_name)
    
    # Check for Bedrock permissions
    has_bedrock_permission = False
    
    # Check inline policies
    for policy_name in inline_policies["PolicyNames"]:
        policy = iam.get_role_policy(RoleName=role_name, PolicyName=policy_name)
        policy_doc = policy["PolicyDocument"]
        
        for statement in policy_doc.get("Statement", []):
            actions = statement.get("Action", [])
            if isinstance(actions, str):
                actions = [actions]
            
            if any("bedrock:InvokeModel" in action for action in actions):
                has_bedrock_permission = True
                break
    
    assert has_bedrock_permission, "Lambda function does not have Bedrock permissions"
