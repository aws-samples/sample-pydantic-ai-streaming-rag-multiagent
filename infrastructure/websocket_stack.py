"""
WebSocket Stack - Streaming responses via WebSocket API
Provides real-time streaming of AI responses using WebSocket connections
"""
from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_apigatewayv2 as apigwv2,
    aws_dynamodb as dynamodb,
    aws_logs as logs,
    aws_iam as iam,
    aws_wafv2 as wafv2,
    CfnOutput,
    RemovalPolicy,
)
from aws_cdk.aws_apigatewayv2_integrations import WebSocketLambdaIntegration
from constructs import Construct
import os


class WebSocketStack(Stack):
    """
    Stack for WebSocket API with streaming agent
    """

    def __init__(
        self, scope: Construct, construct_id: str, lambda_role=None, kms_key=None, 
        user_pool=None, web_acl_arn=None, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create Lambda role if not provided
        if lambda_role is None:
            lambda_role = iam.Role(
                self,
                "LambdaExecutionRole",
                assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
                managed_policies=[
                    iam.ManagedPolicy.from_aws_managed_policy_name(
                        "service-role/AWSLambdaBasicExecutionRole"
                    ),
                    iam.ManagedPolicy.from_aws_managed_policy_name(
                        "AWSXRayDaemonWriteAccess"
                    ),
                ],
            )
            
            # Add Bedrock permissions
            lambda_role.add_to_policy(
                iam.PolicyStatement(
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "bedrock:InvokeModel",
                        "bedrock:InvokeModelWithResponseStream",
                    ],
                    resources=[
                        "arn:aws:bedrock:*::foundation-model/*",
                        f"arn:aws:bedrock:*:{self.account}:inference-profile/*",
                    ],
                )
            )

        # DynamoDB table for connection tracking
        self.connections_table = dynamodb.Table(
            self,
            "ConnectionsTable",
            partition_key=dynamodb.Attribute(
                name="connectionId", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
            # Enable KMS encryption if key provided
            encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED if kms_key else dynamodb.TableEncryption.AWS_MANAGED,
            encryption_key=kms_key if kms_key else None,
        )

        # WebSocket connection manager Lambda
        # Lambda layer with dependencies
        lambda_layer_path = os.path.join(
            os.path.dirname(__file__), "..", "lambda-layer"
        )
        
        dependencies_layer = lambda_.LayerVersion(
            self,
            "DependenciesLayer",
            code=lambda_.Code.from_asset(lambda_layer_path),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_11],
            description="Pydantic AI dependencies",
        )

        # Connection manager Lambda
        websocket_manager_path = os.path.join(
            os.path.dirname(__file__), "..", "lambda", "websocket_manager"
        )
        
        self.connection_manager = lambda_.Function(
            self,
            "ConnectionManager",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(websocket_manager_path, exclude=["Dockerfile", "requirements.txt"]),
            layers=[dependencies_layer],
            timeout=Duration.seconds(30),
            memory_size=256,
            role=lambda_role,
            environment={
                "CONNECTIONS_TABLE_NAME": self.connections_table.table_name,
                "LOG_LEVEL": "INFO",
            },
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="WebSocket connection manager",
        )

        # Grant DynamoDB permissions
        self.connections_table.grant_read_write_data(self.connection_manager)

        # Token validation is handled inside the Connection Manager Lambda on the
        # $connect route, and the streaming agent only serves connections it stored.
        # Pass user_pool_id to connection manager for token validation
        if user_pool:
            self.connection_manager.add_environment(
                "USER_POOL_ID", user_pool.user_pool_id
            )

        # Streaming agent Lambda
        streaming_agent_path = os.path.join(
            os.path.dirname(__file__), "..", "lambda", "streaming_agent"
        )
        
        self.streaming_agent = lambda_.Function(
            self,
            "StreamingAgent",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(streaming_agent_path, exclude=["Dockerfile", "requirements.txt"]),
            layers=[dependencies_layer],
            timeout=Duration.minutes(5),
            memory_size=512,
            role=lambda_role,
            environment={
                "LOG_LEVEL": "INFO",
                "CONNECTIONS_TABLE_NAME": self.connections_table.table_name,
            },
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="Streaming Pydantic AI agent",
        )

        # The streaming agent checks that each connection passed $connect authentication
        self.connections_table.grant_read_data(self.streaming_agent)

        # Create WebSocket API
        self.websocket_api = apigwv2.WebSocketApi(
            self,
            "StreamingWebSocketApi",
            api_name="PydanticAI-Streaming",
            description="WebSocket API for streaming Pydantic AI responses",
            connect_route_options=apigwv2.WebSocketRouteOptions(
                integration=WebSocketLambdaIntegration(
                    "ConnectIntegration", self.connection_manager
                )
            ),
            disconnect_route_options=apigwv2.WebSocketRouteOptions(
                integration=WebSocketLambdaIntegration(
                    "DisconnectIntegration", self.connection_manager
                )
            ),
            default_route_options=apigwv2.WebSocketRouteOptions(
                integration=WebSocketLambdaIntegration(
                    "DefaultIntegration", self.streaming_agent
                )
            ),
        )

        # Create stage
        self.websocket_stage = apigwv2.WebSocketStage(
            self,
            "ProductionStage",
            web_socket_api=self.websocket_api,
            stage_name="prod",
            auto_deploy=True,
        )
        
        # Associate WAF with WebSocket API (if provided)
        # Note: AWS WAF does not support WebSocket APIs (API Gateway v2)
        # WAF can only be associated with REST APIs (API Gateway v1)
        # Reference: https://www.repost.aws/questions/QUCno9tSuKQf6oiJYOdDhHKQ
        # WebSocket security is handled through:
        # 1. Token validation in Connection Manager Lambda
        # 2. TLS encryption for all connections
        # 3. Cognito authentication
        if web_acl_arn:
            # Log warning but don't fail deployment
            print(f"WARNING: WAF association skipped - AWS WAF does not support WebSocket APIs")
            print(f"WebSocket security is provided through Cognito authentication and TLS encryption")

        # Grant API Gateway Management API permissions to streaming agent
        self.streaming_agent.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["execute-api:ManageConnections"],
                resources=[
                    f"arn:aws:execute-api:{self.region}:{self.account}:{self.websocket_api.api_id}/*"
                ],
            )
        )

        # Outputs
        CfnOutput(
            self,
            "WebSocketUrl",
            value=self.websocket_stage.url,
            description="WebSocket API URL",
            export_name="PydanticAI-WebSocketUrl",
        )

        CfnOutput(
            self,
            "WebSocketApiId",
            value=self.websocket_api.api_id,
            description="WebSocket API ID",
        )

        CfnOutput(
            self,
            "ConnectionsTableName",
            value=self.connections_table.table_name,
            description="DynamoDB connections table name",
        )

        CfnOutput(
            self,
            "StreamingAgentFunctionName",
            value=self.streaming_agent.function_name,
            description="Streaming agent Lambda function name",
        )
