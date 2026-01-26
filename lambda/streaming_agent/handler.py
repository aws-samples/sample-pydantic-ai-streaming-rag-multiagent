"""
Streaming agent Lambda handler
Streams tokens from Bedrock to WebSocket clients
"""
import json
import logging
import os
import boto3
from typing import Any, Dict, AsyncIterator
from agent import stream_agent_response

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# API Gateway Management API client
apigw_management = None


def get_apigw_client(domain_name: str, stage: str):
    """Get API Gateway Management API client"""
    global apigw_management
    if apigw_management is None:
        endpoint_url = f"https://{domain_name}/{stage}"
        apigw_management = boto3.client(
            "apigatewaymanagementapi",
            endpoint_url=endpoint_url
        )
    return apigw_management


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Streaming agent Lambda handler
    
    Args:
        event: API Gateway WebSocket event
        context: Lambda context
        
    Returns:
        API Gateway response
    """
    try:
        # Get connection info
        connection_id = event.get("requestContext", {}).get("connectionId")
        domain_name = event.get("requestContext", {}).get("domainName")
        stage = event.get("requestContext", {}).get("stage")
        
        # Parse message
        body = json.loads(event.get("body", "{}"))
        user_message = body.get("message", "")
        
        if not user_message:
            send_to_connection(
                connection_id, 
                domain_name, 
                stage,
                {"error": "Missing 'message' field"}
            )
            return {"statusCode": 400, "body": "Missing message"}
        
        logger.info(f"Streaming response for: {user_message}")
        
        # Stream response
        try:
            for token in stream_agent_response(user_message):
                send_to_connection(
                    connection_id,
                    domain_name,
                    stage,
                    {"token": token, "done": False}
                )
            
            # Send completion message
            send_to_connection(
                connection_id,
                domain_name,
                stage,
                {"token": "", "done": True}
            )
            
        except Exception as e:
            logger.error(f"Error streaming: {str(e)}", exc_info=True)
            send_to_connection(
                connection_id,
                domain_name,
                stage,
                {"error": str(e), "done": True}
            )
        
        return {"statusCode": 200, "body": "Streaming complete"}
        
    except Exception as e:
        logger.error(f"Error in handler: {str(e)}", exc_info=True)
        return {"statusCode": 500, "body": f"Error: {str(e)}"}


def send_to_connection(
    connection_id: str,
    domain_name: str,
    stage: str,
    data: Dict[str, Any]
) -> None:
    """Send data to WebSocket connection"""
    try:
        client = get_apigw_client(domain_name, stage)
        client.post_to_connection(
            ConnectionId=connection_id,
            Data=json.dumps(data).encode("utf-8")
        )
    except client.exceptions.GoneException:
        logger.warning(f"Connection {connection_id} is gone")
    except Exception as e:
        logger.error(f"Error sending to connection: {str(e)}")
        raise
