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

# Cached JWKS client, created on first use and reused across warm invocations
_jwks_client: Optional[PyJWKClient] = None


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


def _get_jwks_client() -> PyJWKClient:
    """Return a cached JWKS client for the configured Cognito user pool."""
    global _jwks_client
    if _jwks_client is None:
        jwks_url = f"https://cognito-idp.{AWS_REGION}.amazonaws.com/{USER_POOL_ID}/.well-known/jwks.json"
        _jwks_client = PyJWKClient(jwks_url)
    return _jwks_client


def validate_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Validate a JWT issued by the configured Cognito user pool.

    Verifies the RS256 signature against the pool's JWKS, the expiry, the issuer,
    and that the token is a Cognito access or ID token. Fails closed: any problem
    returns None.

    Args:
        token: JWT token string

    Returns:
        Decoded token claims if valid, None otherwise
    """
    if not USER_POOL_ID or not token:
        return None

    try:
        signing_key = _get_jwks_client().get_signing_key_from_jwt(token)

        # Decode and verify token. Cognito access tokens carry no "aud" claim,
        # so audience is not checked here; the issuer and token_use are.
        decoded = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=_expected_issuer(),
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_iss": True,
                "verify_aud": False,
                "require": ["exp", "iss", "sub"],
            },
        )

        if decoded.get("token_use") not in ("access", "id"):
            logger.warning("Token rejected: unexpected token_use")
            return None

        logger.info(f"Token validated for user: {decoded.get('sub')}")
        return decoded

    except Exception as e:
        logger.warning(f"Token validation failed: {type(e).__name__}")
        return None


def _expected_issuer() -> str:
    """Issuer URL that tokens from the configured user pool must carry."""
    return f"https://cognito-idp.{AWS_REGION}.amazonaws.com/{USER_POOL_ID}"


def handle_connect(connection_id: str, event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle new WebSocket connection. Rejects any request without a valid token."""
    if not USER_POOL_ID:
        # Fail closed: never allow connections when authentication is not configured.
        logger.error(f"Connection {connection_id} rejected: USER_POOL_ID is not configured")
        return {"statusCode": 500, "body": "Server misconfigured"}

    query_params = event.get("queryStringParameters") or {}
    token = query_params.get("token", "")

    if not token:
        logger.warning(f"Connection {connection_id} rejected: No token provided")
        return {"statusCode": 401, "body": "Unauthorized: Token required"}

    claims = validate_token(token)
    if not claims:
        logger.warning(f"Connection {connection_id} rejected: Invalid token")
        return {"statusCode": 401, "body": "Unauthorized: Invalid token"}

    try:
        connections_table.put_item(
            Item={
                "connectionId": connection_id,
                "timestamp": event.get("requestContext", {}).get("requestTimeEpoch", 0),
                "userId": claims["sub"],
                "username": claims.get("cognito:username") or claims.get("username") or claims["sub"],
            }
        )
        logger.info(f"Connection {connection_id} stored for user {claims['sub']}")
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
