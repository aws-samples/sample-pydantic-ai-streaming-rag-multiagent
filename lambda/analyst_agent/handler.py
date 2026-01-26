"""
Lambda handler for Analyst Agent
Analyzes data and draws conclusions
"""
import json
import os
import logging
from typing import Dict, Any
from agent import create_analyst_agent

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for analyst agent
    
    Args:
        event: Lambda event with analysis task
        context: Lambda context
        
    Returns:
        Analysis results
    """
    try:
        # Parse request
        body = json.loads(event.get("body", "{}")) if isinstance(event.get("body"), str) else event.get("body", {})
        task = body.get("task", "")
        data = body.get("data", {})
        
        if not task:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Task is required"})
            }
        
        logger.info(f"Analyst processing task: {task[:100]}...")
        
        # Create analyst agent
        agent = create_analyst_agent()
        
        # Prepare input with data context
        input_text = f"Task: {task}\n\nData to analyze: {json.dumps(data, indent=2)}"
        
        # Run agent
        result = agent.run_sync(input_text)
        
        # Extract analysis
        analysis = result.data
        
        logger.info(f"Analysis complete: {analysis.conclusion[:100]}...")
        
        return {
            "agent": "analyst",
            "analysis": analysis.model_dump()
        }
        
    except Exception as e:
        logger.error(f"Error in analyst agent: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
