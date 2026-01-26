"""
Pytest configuration and fixtures
"""
import os
import pytest
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@pytest.fixture(scope="session")
def aws_region():
    """AWS region for testing"""
    return os.getenv("AWS_REGION", "us-east-1")


@pytest.fixture(scope="session")
def aws_account():
    """AWS account ID for testing"""
    return os.getenv("AWS_ACCOUNT_ID", "123456789012")


@pytest.fixture(scope="session")
def bedrock_model_id():
    """Bedrock model ID for testing"""
    return os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")
