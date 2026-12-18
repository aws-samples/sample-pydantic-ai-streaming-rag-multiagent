"""
Unit tests for WebSocket Stack
"""
import aws_cdk as cdk
from aws_cdk import aws_iam as iam, Stack
from aws_cdk.assertions import Template, Match
from infrastructure.websocket_stack import WebSocketStack


def test_websocket_stack_creates_dynamodb_table():
    """Test that WebSocket stack creates DynamoDB table"""
    app = cdk.App()
    stack = WebSocketStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert DynamoDB table is created
    template.has_resource_properties(
        "AWS::DynamoDB::Table",
        {
            "BillingMode": "PAY_PER_REQUEST",
            "KeySchema": Match.array_with([
                Match.object_like({
                    "AttributeName": "connectionId",
                    "KeyType": "HASH"
                })
            ])
        }
    )


def test_websocket_stack_creates_lambda_functions():
    """Test that WebSocket stack creates Lambda functions"""
    app = cdk.App()
    stack = WebSocketStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert Lambda functions exist with correct properties
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Timeout": 30,
            "MemorySize": 256,
            "TracingConfig": {
                "Mode": "Active"
            }
        }
    )
    
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Timeout": 300,
            "MemorySize": 512,
            "TracingConfig": {
                "Mode": "Active"
            }
        }
    )


def test_websocket_stack_creates_websocket_api():
    """Test that WebSocket stack creates WebSocket API"""
    app = cdk.App()
    stack = WebSocketStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert WebSocket API is created
    template.has_resource_properties(
        "AWS::ApiGatewayV2::Api",
        {
            "Name": "PydanticAI-Streaming",
            "ProtocolType": "WEBSOCKET"
        }
    )


def test_websocket_stack_has_routes():
    """Test that WebSocket stack has required routes"""
    app = cdk.App()
    stack = WebSocketStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert routes exist
    template.has_resource_properties(
        "AWS::ApiGatewayV2::Route",
        {
            "RouteKey": "$connect"
        }
    )
    
    template.has_resource_properties(
        "AWS::ApiGatewayV2::Route",
        {
            "RouteKey": "$disconnect"
        }
    )
    
    template.has_resource_properties(
        "AWS::ApiGatewayV2::Route",
        {
            "RouteKey": "$default"
        }
    )


def test_websocket_stack_has_outputs():
    """Test that WebSocket stack creates required outputs"""
    app = cdk.App()
    stack = WebSocketStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert outputs exist
    outputs = template.find_outputs("*")
    assert "WebSocketUrl" in outputs
    assert "WebSocketApiId" in outputs
    assert "ConnectionsTableName" in outputs
    assert "StreamingAgentFunctionName" in outputs


def test_streaming_agent_can_verify_connections():
    """The streaming agent gets the connections table name and read access"""
    app = cdk.App()
    stack = WebSocketStack(app, "TestStack")
    template = Template.from_stack(stack)

    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Timeout": 300,
            "Environment": {
                "Variables": Match.object_like({
                    "CONNECTIONS_TABLE_NAME": Match.any_value()
                })
            },
        },
    )

    template.has_resource_properties(
        "AWS::IAM::Policy",
        {
            "PolicyDocument": {
                "Statement": Match.array_with([
                    Match.object_like({
                        "Action": Match.array_with(["dynamodb:GetItem"]),
                        "Effect": "Allow",
                    })
                ])
            }
        },
    )
