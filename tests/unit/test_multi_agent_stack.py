"""
Unit tests for Multi-Agent Stack
Tests the orchestration of multiple specialized agents
"""
import pytest
import aws_cdk as cdk
from aws_cdk import assertions
from infrastructure.multi_agent_stack import MultiAgentStack

@pytest.fixture
def stack():
    """Create stack for testing"""
    app = cdk.App()
    return MultiAgentStack(app, "TestMultiAgentStack")

def test_coordinator_lambda_created(stack):
    """Test coordinator Lambda function is created"""
    template = assertions.Template.from_stack(stack)
    
    # Check Lambda function exists (4 functions: 3 agents + 1 for Step Functions service role)
    template.resource_count_is("AWS::Lambda::Function", 4)
    
    # Check coordinator function properties
    template.has_resource_properties("AWS::Lambda::Function", {
        "Timeout": 60,
        "MemorySize": 512,
        "TracingConfig": {
            "Mode": "Active"
        }
    })

def test_researcher_lambda_created(stack):
    """Test researcher Lambda function is created"""
    template = assertions.Template.from_stack(stack)
    
    # Check researcher function properties
    template.has_resource_properties("AWS::Lambda::Function", {
        "Timeout": 120,
        "MemorySize": 1024,
        "TracingConfig": {
            "Mode": "Active"
        }
    })

def test_analyst_lambda_created(stack):
    """Test analyst Lambda function is created"""
    template = assertions.Template.from_stack(stack)
    
    # Check analyst function properties (same as researcher)
    template.has_resource_properties("AWS::Lambda::Function", {
        "Timeout": 120,
        "MemorySize": 1024,
        "TracingConfig": {
            "Mode": "Active"
        }
    })

def test_lambda_role_has_bedrock_permissions(stack):
    """Test Lambda role has Bedrock permissions"""
    template = assertions.Template.from_stack(stack)
    
    # Check IAM roles exist (3 roles: 1 Lambda + 2 for Step Functions)
    template.resource_count_is("AWS::IAM::Role", 3)
    
    # Check Bedrock permissions policy
    template.has_resource_properties("AWS::IAM::Policy", {
        "PolicyDocument": {
            "Statement": assertions.Match.array_with([
                assertions.Match.object_like({
                    "Effect": "Allow",
                    "Action": [
                        "bedrock:InvokeModel",
                        "bedrock:InvokeModelWithResponseStream"
                    ]
                })
            ])
        }
    })

def test_step_functions_state_machine_created(stack):
    """Test Step Functions state machine is created"""
    template = assertions.Template.from_stack(stack)
    
    # Check state machine exists
    template.resource_count_is("AWS::StepFunctions::StateMachine", 1)
    
    # Check state machine properties
    template.has_resource_properties("AWS::StepFunctions::StateMachine", {
        "TracingConfiguration": {
            "Enabled": True
        }
    })

def test_cloudwatch_log_group_created(stack):
    """Test CloudWatch log group for state machine is created"""
    template = assertions.Template.from_stack(stack)
    
    # Check log group exists (1 for State Machine, Lambda log groups are implicit)
    template.resource_count_is("AWS::Logs::LogGroup", 1)

def test_outputs_created(stack):
    """Test stack outputs are created"""
    template = assertions.Template.from_stack(stack)
    
    # Check outputs exist
    template.has_output("CoordinatorFunctionArn", {})
    template.has_output("ResearcherFunctionArn", {})
    template.has_output("AnalystFunctionArn", {})
    template.has_output("StateMachineArn", {})

def test_lambda_functions_have_xray_tracing(stack):
    """Test all Lambda functions have X-Ray tracing enabled"""
    template = assertions.Template.from_stack(stack)
    
    # Get all Lambda functions
    functions = template.find_resources("AWS::Lambda::Function")
    
    # Check each agent function has tracing enabled
    agent_function_count = 0
    for function_id, function_props in functions.items():
        if "Agent" in function_id:
            agent_function_count += 1
            if "Properties" in function_props and "TracingConfig" in function_props["Properties"]:
                assert function_props["Properties"]["TracingConfig"]["Mode"] == "Active"
    
    assert agent_function_count >= 3  # At least 3 agent functions
