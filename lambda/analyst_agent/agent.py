"""
Analyst Agent - Analyzes data and draws conclusions
"""
import os
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.bedrock import BedrockConverseModel

class Insight(BaseModel):
    """Single analytical insight"""
    category: str = Field(description="Category of insight (trend, pattern, anomaly, etc.)")
    description: str = Field(description="Detailed description of the insight")
    significance: str = Field(description="Why this insight matters")
    confidence: str = Field(description="Confidence level: high, medium, low")

class Analysis(BaseModel):
    """Complete analysis results"""
    insights: list[Insight] = Field(description="List of analytical insights")
    conclusion: str = Field(description="Overall conclusion from analysis")
    recommendations: list[str] = Field(description="Actionable recommendations")
    
def create_analyst_agent() -> Agent[None, Analysis]:
    """
    Create analyst agent that analyzes data
    
    Returns:
        Configured Pydantic AI agent
    """
    # Initialize Bedrock model (using cross-region inference profile)
    # Region is automatically detected from AWS_REGION environment variable
    model = BedrockConverseModel(
        model_name="us.anthropic.claude-3-5-sonnet-20241022-v2:0"
    )
    
    # Create agent with system prompt
    agent = Agent(
        model=model,
        result_type=Analysis,
        system_prompt="""You are an analyst agent specialized in data analysis and insight generation.

Your responsibilities:
- Analyze provided data thoroughly
- Identify patterns, trends, and anomalies
- Draw meaningful conclusions
- Provide actionable recommendations
- Assess confidence in your findings

Guidelines:
- Be objective and data-driven
- Look for multiple perspectives
- Consider edge cases and limitations
- Provide clear, actionable insights
- Explain your reasoning
- Prioritize practical recommendations

Analyze the data systematically and provide structured insights."""
    )
    
    return agent
