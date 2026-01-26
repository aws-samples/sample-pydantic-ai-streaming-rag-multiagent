"""
Basic Agent Stack - Lambda function with Pydantic AI and Bedrock
Provides simple Q&A agent with Cognito authentication and WAF protection
"""
from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    aws_wafv2 as wafv2,
    aws_logs as logs,
    aws_iam as iam,
    CfnOutput,
)
from constructs import Construct
import os


class BasicAgentStack(Stack):
    """
    Stack for basic Pydantic AI agent with Bedrock integration
    """

    def __init__(self, scope: Construct, construct_id: str, lambda_role, user_pool=None, web_acl_arn=None, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Get the Lambda code path
        lambda_code_path = os.path.join(
            os.path.dirname(__file__), "..", "lambda", "basic_agent"
        )

        # Reference the Lambda layer
        pydantic_ai_layer = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "PydanticAILayer",
            layer_version_arn=f"arn:aws:lambda:{self.region}:{self.account}:layer:pydantic-ai-dependencies:1"
        )

        # Create Lambda function with layer
        self.agent_function = lambda_.Function(
            self,
            "BasicAgentFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(lambda_code_path),
            layers=[pydantic_ai_layer],
            timeout=Duration.seconds(30),
            memory_size=512,
            role=lambda_role,
            environment={
                "LOG_LEVEL": "INFO",
            },
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="Basic Pydantic AI agent with Bedrock",
            architecture=lambda_.Architecture.X86_64,
        )

        # Create API Gateway REST API
        api = apigw.RestApi(
            self,
            "BasicAgentApi",
            rest_api_name="PydanticAI-BasicAgent",
            description="API for basic Pydantic AI agent",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                throttling_rate_limit=10,
                throttling_burst_limit=20,
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "Authorization"],
            ),
        )

        # Add Cognito authorizer if user pool provided
        authorizer = None
        if user_pool:
            authorizer = apigw.CognitoUserPoolsAuthorizer(
                self,
                "CognitoAuthorizer",
                cognito_user_pools=[user_pool],
            )

        # Add Lambda integration
        agent_integration = apigw.LambdaIntegration(
            self.agent_function,
            proxy=True,
            integration_responses=[
                apigw.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'"
                    },
                )
            ],
        )

        # Add /chat resource and POST method
        chat_resource = api.root.add_resource("chat")
        chat_method = chat_resource.add_method(
            "POST",
            agent_integration,
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO if authorizer else apigw.AuthorizationType.NONE,
            method_responses=[
                apigw.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True
                    },
                )
            ],
        )

        # Grant API Gateway permission to invoke Lambda
        self.agent_function.grant_invoke(
            iam.ServicePrincipal("apigateway.amazonaws.com")
        )

        # Outputs
        CfnOutput(
            self,
            "ApiEndpoint",
            value=api.url,
            description="API Gateway endpoint URL",
            export_name="PydanticAI-BasicAgent-ApiUrl",
        )

        CfnOutput(
            self,
            "ChatEndpoint",
            value=f"{api.url}chat",
            description="Chat endpoint URL",
        )

        CfnOutput(
            self,
            "FunctionName",
            value=self.agent_function.function_name,
            description="Lambda function name",
        )

        CfnOutput(
            self,
            "FunctionArn",
            value=self.agent_function.function_arn,
            description="Lambda function ARN",
        )

        # Store API reference for WAF association
        self.api = api

        # Associate WAF Web ACL with API Gateway if provided
        if web_acl_arn:
            waf_association = wafv2.CfnWebACLAssociation(
                self,
                "ApiGatewayWAFAssociation",
                resource_arn=f"arn:aws:apigateway:{self.region}::/restapis/{api.rest_api_id}/stages/{api.deployment_stage.stage_name}",
                web_acl_arn=web_acl_arn,
            )
            # Add explicit dependency on deployment stage
            waf_association.node.add_dependency(api.deployment_stage)

            CfnOutput(
                self,
                "WAFProtection",
                value="Enabled",
                description="WAF protection status",
            )
