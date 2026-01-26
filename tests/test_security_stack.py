"""
Unit tests for Security Stack
Tests Cognito authentication, WAF protection, and KMS encryption
"""
import aws_cdk as cdk
from aws_cdk import assertions
from infrastructure.security_stack import SecurityStack


def test_cognito_user_pool_created():
    """Test that Cognito User Pool is created"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check User Pool exists
    template.resource_count_is("AWS::Cognito::UserPool", 1)
    
    # Check User Pool configuration
    template.has_resource_properties("AWS::Cognito::UserPool", {
        "UserPoolName": "pydantic-ai-user-pool",
        "AutoVerifiedAttributes": ["email"],
        "UsernameAttributes": ["email"],
    })


def test_cognito_user_pool_client_created():
    """Test that Cognito User Pool Client is created"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check User Pool Client exists
    template.resource_count_is("AWS::Cognito::UserPoolClient", 1)
    
    # Check client configuration
    template.has_resource_properties("AWS::Cognito::UserPoolClient", {
        "ClientName": "pydantic-ai-client",
        "GenerateSecret": False,
    })


def test_password_policy():
    """Test password policy configuration"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check password policy
    template.has_resource_properties("AWS::Cognito::UserPool", {
        "Policies": {
            "PasswordPolicy": {
                "MinimumLength": 8,
                "RequireLowercase": True,
                "RequireUppercase": True,
                "RequireNumbers": True,
                "RequireSymbols": False,
            }
        }
    })


def test_stack_outputs():
    """Test that required outputs are created"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check Cognito outputs exist
    template.has_output("UserPoolId", {})
    template.has_output("UserPoolArn", {})
    template.has_output("UserPoolClientId", {})
    
    # Check WAF outputs exist
    template.has_output("WebACLId", {})
    template.has_output("WebACLArn", {})


def test_self_signup_enabled():
    """Test that self sign-up is enabled"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check self sign-up is enabled
    template.has_resource_properties("AWS::Cognito::UserPool", {
        "AdminCreateUserConfig": {
            "AllowAdminCreateUserOnly": False
        }
    })


def test_waf_web_acl_created():
    """Test that WAF Web ACL is created"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check Web ACL exists
    template.resource_count_is("AWS::WAFv2::WebACL", 1)
    
    # Check Web ACL configuration
    template.has_resource_properties("AWS::WAFv2::WebACL", {
        "Scope": "REGIONAL",
        "Name": "pydantic-ai-web-acl",
    })


def test_waf_managed_rules():
    """Test that WAF has AWS Managed Rules configured"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check for managed rule groups
    template.has_resource_properties("AWS::WAFv2::WebACL", {
        "Rules": assertions.Match.array_with([
            assertions.Match.object_like({
                "Name": "AWSManagedRulesCommonRuleSet",
                "Priority": 1,
            }),
            assertions.Match.object_like({
                "Name": "AWSManagedRulesKnownBadInputsRuleSet",
                "Priority": 2,
            }),
        ])
    })


def test_waf_rate_limiting():
    """Test that WAF has rate limiting configured"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check for rate limit rule
    template.has_resource_properties("AWS::WAFv2::WebACL", {
        "Rules": assertions.Match.array_with([
            assertions.Match.object_like({
                "Name": "RateLimitRule",
                "Priority": 3,
            })
        ])
    })


def test_kms_key_created():
    """Test that KMS key is created"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check KMS key exists
    template.resource_count_is("AWS::KMS::Key", 1)
    
    # Check key rotation is enabled
    template.has_resource_properties("AWS::KMS::Key", {
        "EnableKeyRotation": True,
    })


def test_kms_key_alias():
    """Test that KMS key has an alias"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check alias exists
    template.resource_count_is("AWS::KMS::Alias", 1)


def test_kms_outputs():
    """Test that KMS outputs are created"""
    app = cdk.App()
    stack = SecurityStack(app, "TestSecurityStack")
    template = assertions.Template.from_stack(stack)
    
    # Check KMS outputs exist
    template.has_output("KMSKeyId", {})
    template.has_output("KMSKeyArn", {})
