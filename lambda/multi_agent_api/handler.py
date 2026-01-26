"""
Multi-Agent API Handler
Receives HTTP requests and triggers Step Functions workflow
"""
import json
import os
import boto3
from datetime import datetime

# Initialize clients
sfn_client = boto3.client('stepfunctions')

# Environment variables
STATE_MACHINE_ARN = os.environ.get('STATE_MACHINE_ARN')


def lambda_handler(event, context):
    """
    API Gateway handler for multi-agent requests
    
    Args:
        event: API Gateway event
        context: Lambda context
        
    Returns:
        API Gateway response
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        task = body.get('message') or body.get('task')
        
        if not task:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Missing required field: message or task'
                })
            }
        
        # Get user info from authorizer context
        authorizer_context = event.get('requestContext', {}).get('authorizer', {})
        user_id = authorizer_context.get('claims', {}).get('sub', 'unknown')
        
        # Prepare Step Functions input
        execution_input = {
            'task': task,
            'user_id': user_id,
            'session_id': f"session-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Start Step Functions execution
        execution_name = f"multi-agent-{datetime.utcnow().strftime('%Y%m%d-%H%M%S-%f')}"
        
        response = sfn_client.start_execution(
            stateMachineArn=STATE_MACHINE_ARN,
            name=execution_name,
            input=json.dumps(execution_input)
        )
        
        # Return execution details
        return {
            'statusCode': 202,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'message': 'Multi-agent workflow started',
                'executionArn': response['executionArn'],
                'executionName': execution_name,
                'startDate': response['startDate'].isoformat(),
                'status': 'RUNNING',
                'task': task
            })
        }
        
    except json.JSONDecodeError:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Invalid JSON in request body'
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal server error',
                'details': str(e)
            })
        }
