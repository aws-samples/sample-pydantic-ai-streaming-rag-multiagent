# Test Fixtures

This folder contains sample response data from the multi-agent system for testing and reference purposes.

## Files

### Multi-Agent System Responses

These files contain actual responses from the deployed multi-agent system on AWS:

- **coordinator_response.json** - Coordinator agent output
  - Routes tasks to appropriate specialist agents
  - Determines execution mode (sequential vs parallel)
  - Provides reasoning for agent selection

- **researcher_response.json** - Researcher agent output
  - Gathers information on specified topics
  - Provides findings with confidence levels
  - Includes sources and summary

- **analyst_response.json** - Analyst agent output
  - Analyzes research findings
  - Provides insights and patterns
  - Includes recommendations and conclusions

## Usage

These fixtures can be used for:
- Unit testing agent response parsing
- Integration testing workflow validation
- Documentation and examples
- Debugging and development

## Example: Coordinator Response

```json
{
  "routing": {
    "agents": ["researcher", "analyst"],
    "reasoning": "Task requires both research and analysis...",
    "execution_mode": "sequential"
  }
}
```

## Example: Researcher Response

```json
{
  "findings": [
    {
      "topic": "Large Language Models",
      "information": "Recent developments...",
      "confidence": "high"
    }
  ]
}
```

## Example: Analyst Response

```json
{
  "insights": [
    {
      "category": "trend",
      "description": "Analysis of findings...",
      "significance": "Impact assessment..."
    }
  ],
  "recommendations": ["Action items..."]
}
```

## Test Query

The responses were generated from the query:
> "What are the latest trends in AI?"

This demonstrates the multi-agent system's ability to:
1. Route complex queries to appropriate agents
2. Gather comprehensive research
3. Provide analytical insights
4. Generate actionable recommendations
