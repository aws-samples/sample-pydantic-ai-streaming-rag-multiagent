"""
Security Stack - Cognito Authentication + WAF + KMS Encryption
Provides authentication, web application firewall, and encryption at rest
"""
from aws_cdk import (
    Stack,
    RemovalPolicy,
    CfnOutput,
    Duration,
)
from aws_cdk import (
    aws_cognito as cognito,
    aws_wafv2 as wafv2,
    aws_kms as kms,
    aws_iam as iam,
)
from constructs import Construct


class SecurityStack(Stack):
    """
    Security Stack - Cognito User Pool + WAF + KMS Encryption
    
    Provides authentication, web application firewall protection,
    and encryption at rest for data stores.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Cognito User Pool - Basic email/password authentication
        self.user_pool = cognito.UserPool(
            self,
            "PydanticAIUserPool",
            user_pool_name="pydantic-ai-user-pool",
            # Sign-in with email
            sign_in_aliases=cognito.SignInAliases(
                email=True,
                username=False,
            ),
            # Self sign-up enabled for testing
            self_sign_up_enabled=True,
            # Basic password policy
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=False,  # Keep it simple
            ),
            # Email verification
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            # Standard attributes
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(
                    required=True,
                    mutable=True,
                ),
            ),
            # Account recovery
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            # Removal policy for dev/test
            removal_policy=RemovalPolicy.DESTROY,
        )

        # User Pool Client - For API authentication
        self.user_pool_client = self.user_pool.add_client(
            "PydanticAIUserPoolClient",
            user_pool_client_name="pydantic-ai-client",
            # Auth flows
            auth_flows=cognito.AuthFlow(
                user_password=True,  # Username/password auth
                user_srp=True,  # Secure Remote Password
            ),
            # Token validity
            access_token_validity=Duration.hours(1),
            id_token_validity=Duration.hours(1),
            refresh_token_validity=Duration.days(30),
            # Prevent client secret (for public clients)
            generate_secret=False,
        )

        # Outputs for testing
        CfnOutput(
            self,
            "UserPoolId",
            value=self.user_pool.user_pool_id,
            description="Cognito User Pool ID",
            export_name="PydanticAI-UserPoolId",
        )

        CfnOutput(
            self,
            "UserPoolArn",
            value=self.user_pool.user_pool_arn,
            description="Cognito User Pool ARN",
            export_name="PydanticAI-UserPoolArn",
        )

        CfnOutput(
            self,
            "UserPoolClientId",
            value=self.user_pool_client.user_pool_client_id,
            description="Cognito User Pool Client ID",
            export_name="PydanticAI-UserPoolClientId",
        )

        # ===================================================================
        # WAF Web ACL
        # ===================================================================

        # Create WAF Web ACL with AWS Managed Rules
        self.web_acl = wafv2.CfnWebACL(
            self,
            "PydanticAIWebACL",
            scope="REGIONAL",  # For API Gateway (use CLOUDFRONT for CloudFront)
            default_action=wafv2.CfnWebACL.DefaultActionProperty(
                allow={}  # Allow by default, block specific patterns
            ),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True,
                metric_name="PydanticAI-WAF",
                sampled_requests_enabled=True,
            ),
            name="pydantic-ai-web-acl",
            description="WAF for Pydantic AI API Gateway - Basic protection",
            rules=[
                # Rule 1: AWS Managed Rules - Core Rule Set
                wafv2.CfnWebACL.RuleProperty(
                    name="AWSManagedRulesCommonRuleSet",
                    priority=1,
                    statement=wafv2.CfnWebACL.StatementProperty(
                        managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                            vendor_name="AWS",
                            name="AWSManagedRulesCommonRuleSet",
                        )
                    ),
                    override_action=wafv2.CfnWebACL.OverrideActionProperty(
                        none={}  # Use rule group's actions
                    ),
                    visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                        cloud_watch_metrics_enabled=True,
                        metric_name="AWSManagedRulesCommonRuleSet",
                        sampled_requests_enabled=True,
                    ),
                ),
                # Rule 2: AWS Managed Rules - Known Bad Inputs
                wafv2.CfnWebACL.RuleProperty(
                    name="AWSManagedRulesKnownBadInputsRuleSet",
                    priority=2,
                    statement=wafv2.CfnWebACL.StatementProperty(
                        managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                            vendor_name="AWS",
                            name="AWSManagedRulesKnownBadInputsRuleSet",
                        )
                    ),
                    override_action=wafv2.CfnWebACL.OverrideActionProperty(
                        none={}
                    ),
                    visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                        cloud_watch_metrics_enabled=True,
                        metric_name="AWSManagedRulesKnownBadInputsRuleSet",
                        sampled_requests_enabled=True,
                    ),
                ),
                # Rule 3: Rate Limiting - 100 requests per 5 minutes per IP
                wafv2.CfnWebACL.RuleProperty(
                    name="RateLimitRule",
                    priority=3,
                    statement=wafv2.CfnWebACL.StatementProperty(
                        rate_based_statement=wafv2.CfnWebACL.RateBasedStatementProperty(
                            limit=100,  # 100 requests
                            aggregate_key_type="IP",  # Per IP address
                        )
                    ),
                    action=wafv2.CfnWebACL.RuleActionProperty(
                        block={}  # Block when rate exceeded
                    ),
                    visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                        cloud_watch_metrics_enabled=True,
                        metric_name="RateLimitRule",
                        sampled_requests_enabled=True,
                    ),
                ),
            ],
        )

        # Outputs for WAF
        CfnOutput(
            self,
            "WebACLId",
            value=self.web_acl.attr_id,
            description="WAF Web ACL ID",
            export_name="PydanticAI-WebACLId",
        )

        CfnOutput(
            self,
            "WebACLArn",
            value=self.web_acl.attr_arn,
            description="WAF Web ACL ARN",
            export_name="PydanticAI-WebACLArn",
        )

        # ===================================================================
        # KMS Encryption Key
        # ===================================================================

        # Create KMS key for encrypting data at rest
        self.kms_key = kms.Key(
            self,
            "PydanticAIEncryptionKey",
            description="KMS key for Pydantic AI data encryption at rest",
            enable_key_rotation=True,  # Automatic key rotation
            removal_policy=RemovalPolicy.DESTROY,  # For dev/test
            alias="pydantic-ai-encryption-key",
        )

        # Grant Lambda execution role access to use the key
        # This will be used by DynamoDB and OpenSearch
        self.kms_key.grant_encrypt_decrypt(
            iam.ServicePrincipal("lambda.amazonaws.com")
        )
        self.kms_key.grant_encrypt_decrypt(
            iam.ServicePrincipal("dynamodb.amazonaws.com")
        )
        self.kms_key.grant_encrypt_decrypt(
            iam.ServicePrincipal("es.amazonaws.com")
        )

        # Outputs for KMS
        CfnOutput(
            self,
            "KMSKeyId",
            value=self.kms_key.key_id,
            description="KMS Key ID for data encryption",
            export_name="PydanticAI-KMSKeyId",
        )

        CfnOutput(
            self,
            "KMSKeyArn",
            value=self.kms_key.key_arn,
            description="KMS Key ARN for data encryption",
            export_name="PydanticAI-KMSKeyArn",
        )
