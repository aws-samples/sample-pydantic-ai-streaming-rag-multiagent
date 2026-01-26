"""
Streaming Pydantic AI Agent with Bedrock
"""
import logging
from typing import Iterator
from pydantic_ai import Agent
from pydantic_ai.models.bedrock import BedrockConverseModel

logger = logging.getLogger()

# Initialize Bedrock model (using cross-region inference profile)
model = BedrockConverseModel(
    model_name="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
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


def stream_agent_response(user_message: str) -> Iterator[str]:
    """
    Stream agent response token by token
    
    Args:
        user_message: The user's input message
        
    Yields:
        Individual tokens from the agent's response
    """
    try:
        # Run agent synchronously and get full response
        result = agent.run_sync(user_message)
        
        # Stream the response word by word to simulate streaming
        response_text = result.data
        words = response_text.split()
        
        for i, word in enumerate(words):
            if i < len(words) - 1:
                yield word + " "
            else:
                yield word
                
    except Exception as e:
        logger.error(f"Error in stream_agent_response: {str(e)}", exc_info=True)
        yield f"Error: {str(e)}"
