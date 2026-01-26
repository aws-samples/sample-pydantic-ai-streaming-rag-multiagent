#!/usr/bin/env python3
"""
CDK App Entry Point for Advanced Pydantic AI Pattern
"""
import os
import aws_cdk as cdk
from infrastructure.base_stack import BaseStack
from infrastructure.security_stack import SecurityStack
from infrastructure.basic_agent_stack import BasicAgentStack
from infrastructure.websocket_stack import WebSocketStack
from infrastructure.multi_agent_stack import MultiAgentStack

# Get environment variables
AWS_ACCOUNT = os.environ.get("CDK_DEFAULT_ACCOUNT")
AWS_REGION = os.environ.get("CDK_DEFAULT_REGION", "us-east-1")

app = cdk.App()

# Base Stack - Foundation infrastructure
base_stack = BaseStack(
    app,
    "PydanticAIBaseStack",
    env=cdk.Environment(account=AWS_ACCOUNT, region=AWS_REGION),
    description="Base infrastructure for Advanced Pydantic AI Pattern"
)

# Security Stack - Authentication, WAF, and encryption
security_stack = SecurityStack(
    app,
    "PydanticAISecurityStack",
    env=cdk.Environment(account=AWS_ACCOUNT, region=AWS_REGION),
    description="Security infrastructure - Cognito, WAF, and KMS encryption"
)

# Basic Agent Stack - Simple Q&A agent
basic_agent_stack = BasicAgentStack(
    app,
    "PydanticAIBasicAgentStack",
    lambda_role=base_stack.lambda_execution_role,
    user_pool=security_stack.user_pool,
    web_acl_arn=security_stack.web_acl.attr_arn,
    env=cdk.Environment(account=AWS_ACCOUNT, region=AWS_REGION),
    description="Basic Pydantic AI agent with Bedrock"
)
basic_agent_stack.add_dependency(base_stack)
basic_agent_stack.add_dependency(security_stack)

# WebSocket Stack - Streaming responses
websocket_stack = WebSocketStack(
    app,
    "PydanticAIWebSocketStack",
    kms_key=security_stack.kms_key,
    user_pool=security_stack.user_pool,
    web_acl_arn=security_stack.web_acl.attr_arn,
    env=cdk.Environment(account=AWS_ACCOUNT, region=AWS_REGION),
    description="WebSocket API for streaming responses"
)
websocket_stack.add_dependency(security_stack)

# Multi-Agent Stack - Orchestrated agents
multi_agent_stack = MultiAgentStack(
    app,
    "PydanticAIMultiAgentStack",
    user_pool=security_stack.user_pool,
    web_acl_arn=security_stack.web_acl.attr_arn,
    env=cdk.Environment(account=AWS_ACCOUNT, region=AWS_REGION),
    description="Multi-agent orchestration with Step Functions"
)
multi_agent_stack.add_dependency(security_stack)

# Add tags to all resources
cdk.Tags.of(app).add("Project", "PydanticAI-Advanced")
cdk.Tags.of(app).add("Pattern", "APG-Advanced-Pydantic-AI")
cdk.Tags.of(app).add("ManagedBy", "CDK")

app.synth()
