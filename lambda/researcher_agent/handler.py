"""
Lambda handler for Researcher Agent
Retrieves information and gathers data
"""
import json
import os
import logging
from typing import Dict, Any
from agent import create_researcher_agent

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for researcher agent
    
    Args:
        event: Lambda event with research task
        context: Lambda context
        
    Returns:
        Research findings
    """
    try:
        # Parse request
        body = json.loads(event.get("body", "{}")) if isinstance(event.get("body"), str) else event.get("body", {})
        task = body.get("task", "")
        context_data = body.get("context", {})
        
        if not task:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Task is required"})
            }
        
        logger.info(f"Researcher processing task: {task[:100]}...")
        
        # Create researcher agent
        agent = create_researcher_agent()
        
        # Run agent
        result = agent.run_sync(task)
        
        # Extract research findings
        findings = result.data
        
        logger.info(f"Research complete: {len(findings.findings)} findings")
        
        return {
            "agent": "researcher",
            "findings": findings.model_dump()
        }
        
    except Exception as e:
        logger.error(f"Error in researcher agent: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
