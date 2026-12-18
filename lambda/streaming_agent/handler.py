"""
Streaming agent Lambda handler
Streams tokens from Bedrock to WebSocket clients
"""
import json
import logging
import os
import boto3
from typing import Any, Dict, AsyncIterator, Optional
from agent import stream_agent_response

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# API Gateway Management API client
apigw_management = None

# DynamoDB table written by the $connect route after the JWT is validated
CONNECTIONS_TABLE_NAME = os.environ.get("CONNECTIONS_TABLE_NAME")
_connections_table = None

# Placeholder identity written by earlier versions of $connect that skipped validation
LEGACY_UNVALIDATED_USER_ID = "temp-user"


def _get_connections_table():
    """Return the connections table, created on first use."""
    global _connections_table
    if _connections_table is None:
        _connections_table = boto3.resource("dynamodb").Table(CONNECTIONS_TABLE_NAME)
    return _connections_table


def is_authenticated_connection(connection_id: Optional[str]) -> bool:
    """
    Check that the connection passed authentication on the $connect route.

    The $connect handler stores a connection only after the JWT is validated, and
    records the verified user. A connection with no record, no user, or a legacy
    placeholder user is not trusted. Fails closed on any error.
    """
    if not connection_id or not CONNECTIONS_TABLE_NAME:
        return False
    try:
        response = _get_connections_table().get_item(
            Key={"connectionId": connection_id}, ConsistentRead=True
        )
    except Exception as e:
        logger.error(f"Could not verify connection {connection_id}: {type(e).__name__}")
        return False

    item = response.get("Item")
    if not item:
        return False
    user_id = item.get("userId")
    return bool(user_id) and user_id != LEGACY_UNVALIDATED_USER_ID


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

        # Defense in depth: only serve connections that passed $connect authentication
        if not is_authenticated_connection(connection_id):
            logger.warning(f"Rejected message from unauthenticated connection {connection_id}")
            return {"statusCode": 401, "body": "Unauthorized"}
        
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
