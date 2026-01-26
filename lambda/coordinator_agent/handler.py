"""
Lambda handler for Coordinator Agent
Routes tasks to specialized agents based on task type
"""
import json
import os
import logging
from typing import Dict, Any, List
from agent import create_coordinator_agent

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for coordinator agent
    
    Args:
        event: Lambda event with task and context
        context: Lambda context
        
    Returns:
        Response with routing decision and agent assignments
    """
    try:
        # Parse request
        body = json.loads(event.get("body", "{}")) if isinstance(event.get("body"), str) else event.get("body", {})
        task = body.get("task", "")
        user_id = body.get("user_id", "anonymous")
        session_id = body.get("session_id", "default")
        
        if not task:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Task is required"})
            }
        
        logger.info(f"Coordinator processing task: {task[:100]}...")
        
        # Create coordinator agent
        agent = create_coordinator_agent()
        
        # Run agent to determine routing
        result = agent.run_sync(task)
        
        # Extract routing decision
        routing_decision = result.data
        
        logger.info(f"Routing decision: {routing_decision}")
        
        return {
            "routing": routing_decision.model_dump(),
            "user_id": user_id,
            "session_id": session_id
        }
        
    except Exception as e:
        logger.error(f"Error in coordinator agent: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
