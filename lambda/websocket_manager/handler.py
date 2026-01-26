"""
WebSocket connection manager Lambda
Handles $connect, $disconnect, and $default routes
"""
import json
import logging
import os
import boto3
from typing import Any, Dict, Optional
import cryptography  # Ensure cryptography is loaded for PyJWT RS256
import jwt
from jwt import PyJWKClient

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# DynamoDB client
dynamodb = boto3.resource("dynamodb")
connections_table = dynamodb.Table(os.environ["CONNECTIONS_TABLE_NAME"])

# Cognito configuration (optional)
USER_POOL_ID = os.environ.get("USER_POOL_ID")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    WebSocket connection manager handler
    
    Args:
        event: API Gateway WebSocket event
        context: Lambda context
        
    Returns:
        API Gateway response
    """
    route_key = event.get("requestContext", {}).get("routeKey")
    connection_id = event.get("requestContext", {}).get("connectionId")
    
    logger.info(f"Route: {route_key}, ConnectionId: {connection_id}")
    
    try:
        if route_key == "$connect":
            return handle_connect(connection_id, event)
        elif route_key == "$disconnect":
            return handle_disconnect(connection_id)
        elif route_key == "$default":
            return handle_default(connection_id, event)
        else:
            logger.warning(f"Unknown route: {route_key}")
            return {"statusCode": 400, "body": "Unknown route"}
            
    except Exception as e:
        logger.error(f"Error handling {route_key}: {str(e)}", exc_info=True)
        return {"statusCode": 500, "body": f"Error: {str(e)}"}


def validate_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Validate JWT token from Cognito
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded token if valid, None otherwise
    """
    if not USER_POOL_ID or not token:
        return None
        
    try:
        # Get Cognito JWKS URL
        jwks_url = f"https://cognito-idp.{AWS_REGION}.amazonaws.com/{USER_POOL_ID}/.well-known/jwks.json"
        
        # Get signing key
        jwks_client = PyJWKClient(jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        
        # Decode and verify token
        decoded = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            options={"verify_exp": True, "verify_aud": False}
        )
        
        logger.info(f"Token validated for user: {decoded.get('sub')}")
        return decoded
        
    except Exception as e:
        logger.error(f"Token validation failed: {str(e)}")
        return None


def handle_connect(connection_id: str, event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle new WebSocket connection"""
    try:
        # Validate token if Cognito is configured
        if USER_POOL_ID:
            query_params = event.get("queryStringParameters") or {}
            token = query_params.get("token", "")
            
            if not token:
                logger.warning(f"Connection {connection_id} rejected: No token provided")
                return {"statusCode": 401, "body": "Unauthorized: Token required"}
            
            # TEMPORARY: Skip token validation due to cryptography import issue
            # TODO: Fix lambda layer to include PyJWT[crypto] properly
            logger.warning(f"TEMPORARY: Skipping token validation for {connection_id}")
            
            # Store connection without validation
            connections_table.put_item(
                Item={
                    "connectionId": connection_id,
                    "timestamp": event.get("requestContext", {}).get("requestTimeEpoch", 0),
                    "userId": "temp-user",
                    "username": "temp-username",
                }
            )
            logger.info(f"Connection {connection_id} stored (validation skipped)")
        else:
            # No authentication required
            connections_table.put_item(
                Item={
                    "connectionId": connection_id,
                    "timestamp": event.get("requestContext", {}).get("requestTimeEpoch", 0),
                }
            )
            logger.info(f"Connection {connection_id} stored (no auth)")
        
        return {"statusCode": 200, "body": "Connected"}
    except Exception as e:
        logger.error(f"Error storing connection: {str(e)}")
        return {"statusCode": 500, "body": "Failed to connect"}


def handle_disconnect(connection_id: str) -> Dict[str, Any]:
    """Handle WebSocket disconnection"""
    try:
        # Remove connection from DynamoDB
        connections_table.delete_item(Key={"connectionId": connection_id})
        logger.info(f"Connection {connection_id} removed")
        return {"statusCode": 200, "body": "Disconnected"}
    except Exception as e:
        logger.error(f"Error removing connection: {str(e)}")
        return {"statusCode": 500, "body": "Failed to disconnect"}


def handle_default(connection_id: str, event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle default route (messages)"""
    try:
        body = json.loads(event.get("body", "{}"))
        logger.info(f"Received message from {connection_id}: {body}")
        
        # This is handled by the streaming agent Lambda
        # Just acknowledge receipt here
        return {"statusCode": 200, "body": "Message received"}
    except Exception as e:
        logger.error(f"Error handling message: {str(e)}")
        return {"statusCode": 500, "body": "Failed to process message"}
