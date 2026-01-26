"""
Basic Pydantic AI Agent with Bedrock
Version: 1.0.4
"""
from pydantic_ai import Agent
from pydantic_ai.models.bedrock import BedrockConverseModel
from pydantic_ai.providers.bedrock import BedrockProvider


# Initialize Bedrock provider with region
provider = BedrockProvider(region_name="us-east-1")

# Initialize Bedrock model with cross-region inference profile
# Using us.anthropic.claude-3-5-sonnet-20241022-v2:0 for on-demand access
model = BedrockConverseModel(
    model_name="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
    provider=provider
)

# Create agent with system prompt
agent = Agent(
    model=model,
    system_prompt=(
        "You are a helpful AI assistant powered by Amazon Bedrock and Pydantic AI. "
        "You provide clear, concise, and accurate responses. "
        "You are knowledgeable about AWS services, serverless architecture, and AI/ML topics."
    ),
)


def run_agent(user_message: str) -> str:
    """
    Run the agent with a user message and return the response.
    
    Args:
        user_message: The user's input message
        
    Returns:
        The agent's response as a string
    """
    result = agent.run_sync(user_message)
    return result.data
