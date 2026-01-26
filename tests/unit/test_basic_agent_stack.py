"""
Unit tests for Basic Agent Stack
"""
import aws_cdk as cdk
from aws_cdk.assertions import Template, Match
from infrastructure.base_stack import BaseStack
from infrastructure.basic_agent_stack import BasicAgentStack


def test_basic_agent_stack_creates_lambda():
    """Test that basic agent stack creates Lambda function"""
    app = cdk.App()
    base_stack = BaseStack(app, "TestBaseStack")
    stack = BasicAgentStack(
        app, 
        "TestStack",
        lambda_role=base_stack.lambda_execution_role
    )
    template = Template.from_stack(stack)

    # Assert Lambda function is created (at least 1)
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Timeout": 30,
            "MemorySize": 512,
            "TracingConfig": {
                "Mode": "Active"
            }
        }
    )


def test_basic_agent_stack_creates_api_gateway():
    """Test that basic agent stack creates API Gateway"""
    app = cdk.App()
    base_stack = BaseStack(app, "TestBaseStack")
    stack = BasicAgentStack(
        app,
        "TestStack",
        lambda_role=base_stack.lambda_execution_role
    )
    template = Template.from_stack(stack)

    # Assert API Gateway is created
    template.resource_count_is("AWS::ApiGateway::RestApi", 1)
    
    # Assert API has correct name
    template.has_resource_properties(
        "AWS::ApiGateway::RestApi",
        {
            "Name": "PydanticAI-BasicAgent"
        }
    )


def test_basic_agent_stack_has_chat_endpoint():
    """Test that basic agent stack has /chat endpoint"""
    app = cdk.App()
    base_stack = BaseStack(app, "TestBaseStack")
    stack = BasicAgentStack(
        app,
        "TestStack",
        lambda_role=base_stack.lambda_execution_role
    )
    template = Template.from_stack(stack)

    # Assert resource with path "chat" exists
    template.has_resource_properties(
        "AWS::ApiGateway::Resource",
        {
            "PathPart": "chat"
        }
    )
    
    # Assert POST method exists
    template.has_resource_properties(
        "AWS::ApiGateway::Method",
        {
            "HttpMethod": "POST"
        }
    )


def test_basic_agent_stack_has_outputs():
    """Test that basic agent stack creates required outputs"""
    app = cdk.App()
    base_stack = BaseStack(app, "TestBaseStack")
    stack = BasicAgentStack(
        app,
        "TestStack",
        lambda_role=base_stack.lambda_execution_role
    )
    template = Template.from_stack(stack)

    # Assert outputs exist
    outputs = template.find_outputs("*")
    assert "ApiEndpoint" in outputs
    assert "ChatEndpoint" in outputs
    assert "FunctionName" in outputs
    assert "FunctionArn" in outputs
