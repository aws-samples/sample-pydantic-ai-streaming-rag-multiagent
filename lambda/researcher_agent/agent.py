"""
Researcher Agent - Retrieves information and gathers data
"""
import os
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.bedrock import BedrockConverseModel

class ResearchFinding(BaseModel):
    """Single research finding"""
    topic: str = Field(description="Topic or subject of the finding")
    information: str = Field(description="Detailed information found")
    source: str = Field(description="Source or context of information")
    confidence: str = Field(description="Confidence level: high, medium, low")

class ResearchFindings(BaseModel):
    """Collection of research findings"""
    findings: list[ResearchFinding] = Field(description="List of research findings")
    summary: str = Field(description="Summary of all findings")
    
def create_researcher_agent() -> Agent[None, ResearchFindings]:
    """
    Create researcher agent that retrieves information
    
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
        result_type=ResearchFindings,
        system_prompt="""You are a researcher agent specialized in information retrieval and data gathering.

Your responsibilities:
- Search for relevant information on given topics
- Gather data from available sources
- Organize findings in a structured format
- Assess confidence level of each finding
- Provide comprehensive summaries

Guidelines:
- Be thorough and systematic in your research
- Cite sources when possible
- Indicate confidence levels honestly
- Organize information logically
- Provide actionable insights

For this demonstration, use your knowledge base to provide relevant information.
In a real-world deployment, you would integrate with RAG, vector search, and external APIs."""
    )
    
    return agent
