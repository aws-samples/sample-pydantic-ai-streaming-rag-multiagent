"""
Coordinator Agent - Routes tasks to specialized agents
"""
import os
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.bedrock import BedrockConverseModel

class RoutingDecision(BaseModel):
    """Routing decision for task execution"""
    agents: list[str] = Field(description="List of agents to invoke (researcher, analyst, or both)")
    reasoning: str = Field(description="Explanation of routing decision")
    execution_mode: str = Field(description="sequential or parallel")
    
def create_coordinator_agent() -> Agent[None, RoutingDecision]:
    """
    Create coordinator agent that routes tasks to specialized agents
    
    Returns:
        Configured Pydantic AI agent
    """
    # Initialize Bedrock model (using cross-region inference profile)
    # The inference profile provides better availability and throughput
    # Region is automatically detected from AWS_REGION environment variable
    model = BedrockConverseModel(
        model_name="us.anthropic.claude-3-5-sonnet-20241022-v2:0"
    )
    
    # Create agent with system prompt
    agent = Agent(
        model=model,
        result_type=RoutingDecision,
        system_prompt="""You are a coordinator agent that routes tasks to specialized agents.

Available agents:
- researcher: Retrieves information, searches documents, gathers data
- analyst: Analyzes data, performs calculations, draws conclusions

Your job is to:
1. Analyze the incoming task
2. Determine which agent(s) should handle it
3. Decide if agents should run sequentially or in parallel
4. Provide clear reasoning for your decision

Guidelines:
- Use researcher for information retrieval, search, and data gathering
- Use analyst for data analysis, calculations, and insights
- Use both if task requires both research and analysis
- Use parallel execution when agents don't depend on each other
- Use sequential execution when analyst needs researcher's output

Return a routing decision with agents list, reasoning, and execution mode."""
    )
    
    return agent
