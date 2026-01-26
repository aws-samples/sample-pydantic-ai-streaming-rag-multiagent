"""
Unit tests for Base Stack
"""
import aws_cdk as cdk
from aws_cdk.assertions import Template, Match
from infrastructure.base_stack import BaseStack


def test_base_stack_creates_lambda_role():
    """Test that base stack creates Lambda execution role"""
    app = cdk.App()
    stack = BaseStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert Lambda execution role is created
    template.resource_count_is("AWS::IAM::Role", 1)
    
    # Assert role has correct assume role policy
    template.has_resource_properties(
        "AWS::IAM::Role",
        {
            "AssumeRolePolicyDocument": Match.object_like({
                "Statement": Match.array_with([
                    Match.object_like({
                        "Action": "sts:AssumeRole",
                        "Effect": "Allow",
                        "Principal": {
                            "Service": "lambda.amazonaws.com"
                        }
                    })
                ])
            })
        }
    )


def test_base_stack_has_bedrock_permissions():
    """Test that Lambda role has Bedrock permissions"""
    app = cdk.App()
    stack = BaseStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert IAM policy with Bedrock permissions exists
    template.has_resource_properties(
        "AWS::IAM::Policy",
        {
            "PolicyDocument": Match.object_like({
                "Statement": Match.array_with([
                    Match.object_like({
                        "Action": Match.array_with([
                            "bedrock:InvokeModel",
                            "bedrock:InvokeModelWithResponseStream"
                        ]),
                        "Effect": "Allow"
                    })
                ])
            })
        }
    )


def test_base_stack_has_cloudwatch_permissions():
    """Test that Lambda role has CloudWatch Logs permissions"""
    app = cdk.App()
    stack = BaseStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert IAM policy with CloudWatch permissions exists
    template.has_resource_properties(
        "AWS::IAM::Policy",
        {
            "PolicyDocument": Match.object_like({
                "Statement": Match.array_with([
                    Match.object_like({
                        "Action": Match.array_with([
                            "logs:CreateLogGroup",
                            "logs:CreateLogStream",
                            "logs:PutLogEvents"
                        ]),
                        "Effect": "Allow"
                    })
                ])
            })
        }
    )


def test_base_stack_has_outputs():
    """Test that base stack creates required outputs"""
    app = cdk.App()
    stack = BaseStack(app, "TestStack")
    template = Template.from_stack(stack)

    # Assert outputs exist
    outputs = template.find_outputs("*")
    assert "LambdaExecutionRoleArn" in outputs
    assert "StackName" in outputs
    assert "Region" in outputs
