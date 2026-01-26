"""
Multi-Agent Stack - Orchestrated Agent System
Coordinates multiple specialized agents using AWS Step Functions
"""
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
    aws_logs as logs,
    aws_apigateway as apigw,
    aws_wafv2 as wafv2,
)
from constructs import Construct
import os

class MultiAgentStack(Stack):
    """Stack for multi-agent orchestration"""
    
    def __init__(self, scope: Construct, construct_id: str, user_pool=None, web_acl_arn=None, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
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
        
        # Create IAM role for Lambda functions
        lambda_role = iam.Role(
            self, "MultiAgentLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
                iam.ManagedPolicy.from_aws_managed_policy_name("AWSXRayDaemonWriteAccess")
            ]
        )
        
        # Add Bedrock permissions
        lambda_role.add_to_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "bedrock:InvokeModel",
                "bedrock:InvokeModelWithResponseStream"
            ],
            resources=["*"]
        ))
        
        # Coordinator Agent Lambda
        coordinator_function = lambda_.Function(
            self, "CoordinatorAgent",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset("lambda/coordinator_agent", exclude=["Dockerfile", "requirements.txt"]),
            layers=[dependencies_layer],
            timeout=Duration.seconds(60),
            memory_size=512,
            role=lambda_role,
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="Coordinator agent for task routing"
        )
        
        # Researcher Agent Lambda
        researcher_function = lambda_.Function(
            self, "ResearcherAgent",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset("lambda/researcher_agent", exclude=["Dockerfile", "requirements.txt"]),
            layers=[dependencies_layer],
            timeout=Duration.seconds(120),
            memory_size=1024,
            role=lambda_role,
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="Researcher agent for information retrieval"
        )
        
        # Analyst Agent Lambda
        analyst_function = lambda_.Function(
            self, "AnalystAgent",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset("lambda/analyst_agent", exclude=["Dockerfile", "requirements.txt"]),
            layers=[dependencies_layer],
            timeout=Duration.seconds(120),
            memory_size=1024,
            role=lambda_role,
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="Analyst agent for data analysis"
        )
        
        # Step Functions tasks
        coordinator_task = tasks.LambdaInvoke(
            self, "CoordinatorTask",
            lambda_function=coordinator_function,
            payload=sfn.TaskInput.from_object({
                "body": sfn.JsonPath.string_at("$")
            }),
            result_path="$.coordinatorResult"
        )
        
        # Sequential flow tasks
        researcher_task_seq = tasks.LambdaInvoke(
            self, "ResearcherTaskSeq",
            lambda_function=researcher_function,
            payload=sfn.TaskInput.from_object({
                "body": {
                    "task": sfn.JsonPath.string_at("$.task"),
                    "context": sfn.JsonPath.string_at("$.coordinatorResult.Payload.routing")
                }
            }),
            result_path="$.researcherResult"
        )
        
        analyst_task_seq = tasks.LambdaInvoke(
            self, "AnalystTaskSeq",
            lambda_function=analyst_function,
            payload=sfn.TaskInput.from_object({
                "body": {
                    "task": sfn.JsonPath.string_at("$.task"),
                    "data": sfn.JsonPath.string_at("$.researcherResult.Payload.findings")
                }
            }),
            result_path="$.analystResult"
        )
        
        # Parallel flow tasks (separate instances)
        researcher_task_par = tasks.LambdaInvoke(
            self, "ResearcherTaskPar",
            lambda_function=researcher_function,
            payload=sfn.TaskInput.from_object({
                "body": {
                    "task": sfn.JsonPath.string_at("$.task"),
                    "context": sfn.JsonPath.string_at("$.coordinatorResult.Payload.routing")
                }
            })
        )
        
        analyst_task_par = tasks.LambdaInvoke(
            self, "AnalystTaskPar",
            lambda_function=analyst_function,
            payload=sfn.TaskInput.from_object({
                "body": {
                    "task": sfn.JsonPath.string_at("$.task"),
                    "data": {}
                }
            })
        )
        
        # Parallel execution for independent agents
        parallel_execution = sfn.Parallel(
            self, "ParallelAgentExecution",
            result_path="$.parallelResults"
        )
        parallel_execution.branch(researcher_task_par)
        parallel_execution.branch(analyst_task_par)
        
        # Choice state for execution mode
        execution_mode_choice = sfn.Choice(self, "ExecutionModeChoice")
        
        # Sequential: Researcher -> Analyst
        sequential_flow = researcher_task_seq.next(analyst_task_seq)
        
        # Define workflow
        definition = coordinator_task.next(
            execution_mode_choice
                .when(
                    sfn.Condition.string_equals("$.coordinatorResult.Payload.routing.execution_mode", "parallel"),
                    parallel_execution
                )
                .when(
                    sfn.Condition.string_equals("$.coordinatorResult.Payload.routing.execution_mode", "sequential"),
                    sequential_flow
                )
                .otherwise(sequential_flow)  # Default to sequential
        )
        
        # Create state machine
        log_group = logs.LogGroup(
            self, "MultiAgentWorkflowLogs",
            retention=logs.RetentionDays.ONE_WEEK
        )
        
        state_machine = sfn.StateMachine(
            self, "MultiAgentWorkflow",
            definition=definition,
            timeout=Duration.minutes(5),
            tracing_enabled=True,
            logs=sfn.LogOptions(
                destination=log_group,
                level=sfn.LogLevel.ALL
            )
        )
        
        # Outputs
        CfnOutput(self, "CoordinatorFunctionArn",
            value=coordinator_function.function_arn,
            description="Coordinator agent Lambda ARN"
        )
        
        CfnOutput(self, "ResearcherFunctionArn",
            value=researcher_function.function_arn,
            description="Researcher agent Lambda ARN"
        )
        
        CfnOutput(self, "AnalystFunctionArn",
            value=analyst_function.function_arn,
            description="Analyst agent Lambda ARN"
        )
        
        CfnOutput(self, "StateMachineArn",
            value=state_machine.state_machine_arn,
            description="Multi-agent workflow state machine ARN"
        )
        
        # Create API Lambda function
        api_lambda_path = os.path.join(
            os.path.dirname(__file__), "..", "lambda", "multi_agent_api"
        )
        
        api_function = lambda_.Function(
            self, "MultiAgentAPIFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset(api_lambda_path, exclude=["Dockerfile", "requirements.txt"]),
            layers=[dependencies_layer],
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "STATE_MACHINE_ARN": state_machine.state_machine_arn,
            },
            tracing=lambda_.Tracing.ACTIVE,
            log_retention=logs.RetentionDays.ONE_WEEK,
            description="API handler for multi-agent workflow"
        )
        
        # Grant API Lambda permission to start Step Functions execution
        state_machine.grant_start_execution(api_function)
        
        # Create REST API Gateway
        api = apigw.RestApi(
            self, "MultiAgentAPI",
            rest_api_name="PydanticAI-MultiAgent",
            description="REST API for multi-agent orchestration",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                tracing_enabled=True,
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
            ),
        )
        
        # Create Cognito authorizer if user_pool provided
        authorizer = None
        if user_pool:
            authorizer = apigw.CognitoUserPoolsAuthorizer(
                self, "MultiAgentAuthorizer",
                cognito_user_pools=[user_pool],
                authorizer_name="CognitoAuthorizer",
            )
        
        # Create /multi-agent resource
        multi_agent_resource = api.root.add_resource("multi-agent")
        
        # Add POST method with Lambda integration
        integration = apigw.LambdaIntegration(
            api_function,
            proxy=True,
            integration_responses=[
                apigw.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'"
                    }
                )
            ]
        )
        
        multi_agent_resource.add_method(
            "POST", 
            integration,
            authorization_type=apigw.AuthorizationType.COGNITO if authorizer else apigw.AuthorizationType.NONE,
            authorizer=authorizer,
            method_responses=[
                apigw.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True
                    }
                )
            ]
        )
        
        # Associate WAF with API Gateway if provided
        if web_acl_arn:
            waf_association = wafv2.CfnWebACLAssociation(
                self, "MultiAgentAPIWAFAssociation",
                resource_arn=f"arn:aws:apigateway:{self.region}::/restapis/{api.rest_api_id}/stages/prod",
                web_acl_arn=web_acl_arn,
            )
            # Add explicit dependency on deployment stage
            waf_association.node.add_dependency(api.deployment_stage)
        
        # Additional outputs
        CfnOutput(self, "MultiAgentAPIUrl",
            value=api.url,
            description="Multi-agent API endpoint URL",
            export_name="PydanticAI-MultiAgentAPIUrl"
        )
        
        CfnOutput(self, "MultiAgentAPIId",
            value=api.rest_api_id,
            description="Multi-agent API Gateway ID"
        )
        
        CfnOutput(self, "APIFunctionArn",
            value=api_function.function_arn,
            description="Multi-agent API Lambda ARN"
        )
        
        # Store references
        self.coordinator_function = coordinator_function
        self.researcher_function = researcher_function
        self.analyst_function = analyst_function
        self.state_machine = state_machine
        self.api = api
        self.api_function = api_function
