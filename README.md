# Type-safe AI agents with Pydantic AI: Streaming and multi-agent orchestration

Build type-safe AI agents with Pydantic AI: Streaming responses and multi-agent orchestration on AWS

## Overview

This pattern demonstrates how to implement advanced Pydantic AI features on AWS serverless architecture, including basic synchronous agents, real-time streaming responses, and multi-agent orchestration with structured outputs. The pattern covers three core use cases:

1. **Basic Q&A** with synchronous REST API for simple query-response interactions
2. **Real-time WebSocket streaming** for improved user experience with token-by-token delivery
3. **Orchestrating multiple specialized agents** with type-safe structured outputs using AWS Step Functions

The solution uses Amazon Bedrock for LLM inference with streaming support, AWS Lambda for agent execution, Amazon API Gateway for REST and WebSocket APIs, and AWS Step Functions for multi-agent coordination.

Organizations building AI applications need advanced capabilities beyond basic query-response patterns. This pattern addresses common requirements such as implementing type-safe AI agents with Pydantic validation, delivering real-time streaming responses to reduce perceived latency, coordinating multiple specialized agents for complex workflows with validated structured outputs, and implementing enterprise security controls including authentication, rate limiting, and encryption. By combining Pydantic AI's type-safe framework with AWS managed services, teams can build sophisticated AI systems that scale automatically while maintaining strict validation, security controls, and cost efficiency through serverless pay-per-use pricing.

### Key Features

- **Type-Safe AI Agents**: Pydantic AI agents with strict type validation and structured outputs
- **Real-time Streaming**: WebSocket-based streaming responses using Pydantic AI's `run_stream()`
- **Multi-Agent Orchestration**: Specialized agents with typed outputs coordinated via AWS Step Functions
- **Enterprise Security**: Cognito authentication, WAF protection, and KMS encryption
- **Serverless Architecture**: Fully managed AWS services with auto-scaling
- **Observability**: CloudWatch logging, X-Ray tracing, and custom metrics

### Pydantic AI Features Demonstrated

| Feature | Use Case | Description |
|---------|----------|-------------|
| `Agent` | All | Core Pydantic AI agent with BedrockConverseModel |
| `run_sync()` | Basic Q&A | Synchronous agent execution |
| `run_stream()` | Streaming | Real-time token-by-token streaming |
| `output_type` | Multi-Agent | Structured outputs with Pydantic models |
| `system_prompt` | All | Agent behavior configuration |
| Multiple Agents | Multi-Agent | Coordinator, Researcher, Analyst agents |

## Architecture

### High-Level Architecture

The solution implements three distinct architectural patterns for different use cases:

#### 1. Basic Q&A (REST API)
![Basic Q&A Architecture](docs/images/BasicQnA.png)

**User Flow (Basic Q&A)**

**Step 1: Client Request with Authentication**
- User authenticates with Amazon Cognito User Pool using username and password to obtain JWT token
- User sends POST request to /chat endpoint with JSON body: {"message": "What is AWS Lambda?"}
- Request includes JWT token in Authorization: Bearer <token> header
- Example: curl -X POST <api-url>/chat -H "Authorization: Bearer <token>" -d '{"message": "..."}'

**Step 2: AWS WAF Security Check**
- Request passes through AWS WAF attached to API Gateway
- WAF applies rate limiting (100 requests per 5 minutes per IP)
- WAF blocks malicious requests using AWS Managed Rules (SQL injection, XSS, known bad inputs)
- Valid requests proceed to API Gateway with Cognito Authorizer validation

**Step 3: API Gateway Processing**
- Amazon API Gateway receives the request over TLS 1.2+
- Cognito Authorizer validates the JWT token (signature, expiration, issuer)
- If token is valid, API Gateway invokes Basic Agent Lambda
- If token is invalid, expired, or missing, returns 401 Unauthorized

**Step 4: Lambda Processing**
- AWS Lambda Basic Agent receives the request and parses the message
- Creates Pydantic AI Agent with system prompt
- Calls agent.run_sync(user_message) for synchronous execution

**Step 5: Bedrock Inference**
- Lambda invokes Amazon Bedrock API with Claude 3.5 Sonnet v2 model
- Uses cross-region inference profile: us.anthropic.claude-3-5-sonnet-20241022-v2:0
- Bedrock generates response based on user query and system prompt
- Lambda formats response as JSON: {"message": "...", "model": "...", "timestamp": "..."}
- Response sent back through API Gateway to user

#### 2. Real-time Streaming (WebSocket)
![Real-time Streaming Architecture](docs/images/Real-time-Streaming.png)

**User Flow (Real-time Streaming)**

**Step 1: Authentication**
- User authenticates with Amazon Cognito User Pool using username and password
- Cognito validates credentials and returns JWT tokens (ID token, access token, refresh token)
- ID token is used for WebSocket authorization

**Step 2: WebSocket Connection Request**
- User initiates WebSocket connection to wss://<api-id>.execute-api.<region>.amazonaws.com/prod?token=<jwt-token>
- JWT token passed as query parameter for Lambda Authorizer validation
- Request passes through AWS WAF for security checks
- WAF applies rate limiting (100 requests per 5 minutes per IP)
- WAF blocks malicious requests using AWS Managed Rules (SQL injection, XSS, known bad inputs)

**Step 3: API Gateway & Authorization**
- API Gateway WebSocket API receives connection request
- Lambda Authorizer validates JWT token (signature, expiration, issuer)
- If token is invalid or missing, connection is rejected with 401 Unauthorized
- If token is valid, $connect route is triggered

**Step 4: Connection Registration**
- Connection Manager Lambda is invoked via $connect route
- Lambda stores connection ID in DynamoDB connections table
- Connection record includes: connectionId, timestamp, userId (from JWT)

**Step 5: DynamoDB Storage**
- Connection data persisted in DynamoDB with TTL enabled (2 hours) for automatic cleanup
- Connection Manager returns 200 OK to establish connection
- WebSocket connection is now active and ready to receive messages

**Step 6: Message Processing & Streaming**
- User sends JSON message through WebSocket: {"message": "Tell me about serverless computing"}
- API Gateway receives message and triggers $default route
- Streaming Agent Lambda is invoked (not Connection Manager)
- Lambda parses user message and creates Pydantic AI Agent with streaming support
- Calls agent.run_stream(user_message) for asynchronous streaming execution

**Step 7: Bedrock Streaming & Token Delivery**
- Lambda invokes Amazon Bedrock API with streaming enabled
- Bedrock Claude 3.5 Sonnet v2 generates response token by token
- Each token is yielded as it's generated (no waiting for complete response)
- For each token received from Bedrock:
  - Streaming Agent Lambda sends token to user via API Gateway Management API
  - Uses post_to_connection() with connection ID
  - Sends JSON: {"token": "Server", "done": false}
- User receives tokens in real-time as they're generated
- After all tokens are sent, Lambda sends completion message: {"token": "", "done": true}
- If error occurs, sends: {"error": "...", "done": true}
- Total streaming time: 30-60 seconds for long responses

#### 3. Multi-Agent Orchestration (Step Functions)
![Multi-Agent Orchestration Architecture](docs/images/Multi-Agent-Orchestration.png)

**User Flow (Multi-Agent Orchestration)**

**Step 1: Authentication**
- User authenticates with Amazon Cognito User Pool using username and password
- Cognito validates credentials and returns JWT tokens (ID token, access token, refresh token)
- ID token is used for API authorization (valid for 1 hour)
- Use scripts/get_token.sh to obtain JWT token

**Step 2: WAF Security Check**
- User sends POST request to /multi-agent endpoint with JSON body: {"message": "Research serverless and analyze costs"}
- Request includes JWT token in Authorization: Bearer <token> header
- Example: curl -X POST <api-url>/multi-agent -H "Authorization: Bearer <token>" -d '{"message": "..."}'
- Request passes through AWS WAF for security checks
- WAF applies rate limiting (100 requests per 5 minutes per IP)
- WAF blocks malicious requests using AWS Managed Rules (SQL injection, XSS, known bad inputs)

**Step 3: API Gateway Processing**
- Amazon API Gateway receives the request over TLS 1.2+
- Cognito Authorizer validates JWT token (signature, expiration, issuer)
- If token is invalid, returns 401 Unauthorized
- If token is valid, API Lambda is invoked

**Step 4: Multi-Agent API Lambda**
- API Lambda function receives the request and extracts task from body
- Prepares Step Functions execution input with user_id from JWT token
- Starts Step Functions state machine execution
- Returns 202 Accepted with execution details immediately (async pattern)

**Step 5: Step Functions Workflow Initiation**
- Step Functions state machine starts with execution input:
```json
{
  "task": "Research serverless and analyze costs",
  "user_id": "<from-jwt-token>",
  "session_id": "session-20260108-123456",
  "timestamp": "2026-01-08T12:34:56Z"
}
```
- Workflow begins by invoking Coordinator Agent Lambda
- User receives response with executionArn for status polling

**Step 6: Coordinator Agent Analysis**
- Step Functions invokes Coordinator Agent Lambda
- Coordinator receives task and analyzes requirements
- Uses Pydantic AI Agent with output_type=RoutingDecision for structured output
- Calls agent.run_sync(task) to determine routing
- Returns structured decision: agents needed and execution mode (parallel/sequential)
- Step Functions Choice State evaluates routing decision

**Step 7: Agent Execution (Parallel or Sequential)**
- Step Functions invokes specialized agents based on Coordinator's decision
- Parallel Mode: Researcher and Analyst agents execute simultaneously
- Sequential Mode: Researcher executes first, then Analyst processes results
- Each agent:
  - Receives task-specific input
  - Creates Pydantic AI Agent with output_type for structured responses
  - Processes task using domain expertise
  - Researcher Agent: Gathers information with output_type=ResearchFindings
  - Analyst Agent: Analyzes data with output_type=AnalysisResult
- Parallel execution reduces total time by 50-70% (20s vs 59s sequential)

**Step 8: Bedrock Inference**
- Each agent Lambda invokes Amazon Bedrock API with Claude 3.5 Sonnet v2
- Uses cross-region inference profile: us.anthropic.claude-3-5-sonnet-20241022-v2:0
- Bedrock generates structured responses based on agent prompts
- Researcher returns findings with confidence scores and sources
- Analyst returns insights with categories and recommendations
- All outputs are type-safe Pydantic models validated at runtime

### CDK Stacks

The solution uses 5 modular CDK stacks:

1. **SecurityStack**: Cognito User Pool, WAF, KMS encryption
2. **BaseStack**: IAM roles and shared infrastructure
3. **BasicAgentStack**: REST API with Basic Q&A agent
4. **WebSocketStack**: WebSocket API with Streaming agent
5. **MultiAgentStack**: Step Functions with Coordinator, Researcher, and Analyst agents

## Use Cases

### 1. Basic Q&A (REST API)

Simple question-answering using Pydantic AI's synchronous execution.

**Pydantic AI Features**:
- `Agent` with `BedrockModel`
- `run_sync()` for synchronous responses
- `system_prompt` configuration

**Example**:
```bash
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/prod/chat \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is AWS Lambda?"}'
```

### 2. Real-time Streaming (WebSocket)

Token-by-token streaming responses for improved user experience.

**Pydantic AI Features**:
- `Agent` with `BedrockConverseModel`
- `run_stream()` for streaming responses

**Example**:
```bash
# Get authentication token
export TOKEN=$(./scripts/get_token.sh)

# Connect with authentication
python client/websocket_client.py \
  --url wss://<api-id>.execute-api.us-east-1.amazonaws.com/prod \
  --token $TOKEN \
  --message "Tell me about serverless computing"
```

### 3. Multi-Agent Orchestration (Step Functions)

Multiple specialized agents with structured outputs coordinated via Step Functions. Supports both parallel and sequential execution modes for optimal performance.

**Pydantic AI Features**:
- Multiple `Agent` instances with specialized roles
- `output_type` with Pydantic models for type-safe responses
- `BedrockConverseModel` for cross-region inference

**Agents**:
- **Coordinator**: Routes tasks to appropriate agents and determines execution mode (parallel/sequential)
- **Researcher**: Gathers information and research
- **Analyst**: Analyzes data and provides insights

**Execution Modes**:
- **Parallel Mode**: Independent tasks execute simultaneously (~20-40 seconds, ~37% faster)
- **Sequential Mode**: Dependent tasks execute in order (~40-60 seconds)

**Example**:
```bash
# Get authentication token
export TOKEN=$(./scripts/get_token.sh)

# Submit multi-agent task via REST API (parallel execution for independent tasks)
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/prod/multi-agent \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Research the latest AWS Lambda features and separately analyze current cloud computing market trends"}'

# Submit dependent task (sequential execution)
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/prod/multi-agent \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "First research the benefits of serverless computing, then analyze the cost implications based on that research"}'

# Alternative: Direct Step Functions invocation (no authentication required)
python scripts/test_multi_agent.py \
  --state-machine-arn <arn> \
  --task "Research serverless computing and analyze costs" \
  --test-workflow
```

## Prerequisites

- AWS Account with Amazon Bedrock access (Claude 3.5 Sonnet v2 with streaming enabled)
- Python 3.11+ (Lambda runtime uses Python 3.11)
- AWS CDK CLI installed (npm install -g aws-cdk)
- AWS CLI configured
- Understanding of WebSocket protocols for real-time communication
- Basic knowledge of AWS Step Functions for workflow orchestration
- Experience with Pydantic models and type validation

## Installation

### 1. Clone Repository

```bash
git clone <repository-url>
cd sample-pydantic-ai-streaming-rag-multiagent
```

### 2. Install Dependencies

```bash
# Install Python dependencies
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install CDK
npm install -g aws-cdk

# Bootstrap CDK (first time only)
cdk bootstrap

# Build Lambda layer with dependencies
./scripts/build_lambda_layer.sh
```

### 3. Configure Environment

```bash
# Set AWS credentials
export AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export AWS_REGION=us-east-1
export CDK_DEFAULT_ACCOUNT=$AWS_ACCOUNT
export CDK_DEFAULT_REGION=$AWS_REGION
```

## Deployment

### Deploy All Stacks

```bash
# Deploy all stacks
cdk deploy --all

# Or deploy individually
cdk deploy PydanticAISecurityStack
cdk deploy PydanticAIBaseStack
cdk deploy PydanticAIBasicAgentStack
cdk deploy PydanticAIWebSocketStack
cdk deploy PydanticAIMultiAgentStack
```

### Get Stack Outputs

```bash
# Get API endpoints
aws cloudformation describe-stacks \
  --stack-name PydanticAIBasicAgentStack \
  --query 'Stacks[0].Outputs'

aws cloudformation describe-stacks \
  --stack-name PydanticAIWebSocketStack \
  --query 'Stacks[0].Outputs'
```

## Testing

### Run All Tests

```bash
# Run unit tests
pytest tests/unit/ -v

# Run integration tests (requires deployed stacks)
./scripts/run_all_tests.sh
```

### Test Individual Use Cases

#### 1. Test Basic Q&A

```bash
# Create test user (script will prompt for credentials)
# Example credentials you can use:
#   Email: test@example.com
#   Password: TestPass123!
./scripts/create_test_user.sh

# Get JWT token (script will prompt for credentials)
# Use the same credentials you created above
export TOKEN=$(./scripts/get_token.sh)

# Test API
curl -X POST <api-url>/chat \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"message": "What is AWS Lambda?"}'
```

#### 2. Test Streaming

```bash
# Activate virtual environment (required for websockets package)
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Get token (script will prompt for credentials)
# Example credentials:
#   Email: test@example.com
#   Password: TestPass123!
export TOKEN=$(./scripts/get_token.sh)

# Test WebSocket with authentication
python client/websocket_client.py \
  --url <websocket-url> \
  --token $TOKEN \
  --message "Tell me about serverless"
```
#### 3. Test Multi-Agent

```bash
python scripts/test_multi_agent.py \
  --state-machine-arn <arn> \
  --task "Research serverless and analyze costs" \
  --test-workflow
```

## Project Structure

```
.
├── infrastructure/          # CDK infrastructure code
│   ├── __init__.py
│   ├── base_stack.py       # Base infrastructure (IAM roles, shared resources)
│   ├── security_stack.py   # Cognito User Pool, WAF, KMS encryption
│   ├── basic_agent_stack.py # REST API with Basic Q&A agent
│   ├── websocket_stack.py  # WebSocket API with Streaming agent
│   └── multi_agent_stack.py # Step Functions with multi-agent orchestration
├── lambda/                  # Lambda function code
│   ├── basic_agent/        # Basic Q&A agent (synchronous)
│   ├── streaming_agent/    # Streaming agent (WebSocket)
│   ├── websocket_manager/  # WebSocket connection manager ($connect, $disconnect)
│   ├── multi_agent_api/    # Multi-agent API endpoint (Step Functions trigger)
│   ├── coordinator_agent/  # Multi-agent coordinator (routing decisions)
│   ├── researcher_agent/   # Research agent (information gathering)
│   └── analyst_agent/      # Analysis agent (data analysis)
├── lambda-layer/            # Lambda layer with dependencies
│   ├── python/             # Python packages (Pydantic AI, boto3, etc.)
│   └── requirements.txt    # Layer dependencies
├── client/                  # Client applications
│   └── websocket_client.py # WebSocket test client with authentication
├── scripts/                 # Utility scripts
│   ├── setup.sh            # Complete setup automation
│   ├── build_lambda_layer.sh # Build Lambda layer with Docker
│   ├── create_test_user.sh # Create Cognito test user
│   ├── get_token.sh        # Get JWT token for authentication
│   ├── test_basic_api.sh   # Test Basic Q&A API
│   └── run_all_tests.sh    # Run complete test suite
├── tests/                   # Test files
│   ├── __init__.py
│   ├── conftest.py         # Pytest configuration and fixtures
│   ├── fixtures/           # Test fixtures
│   ├── test_security_stack.py # Security stack tests
│   ├── unit/               # Unit tests (21 tests)
│   │   ├── __init__.py
│   │   ├── test_base_stack.py
│   │   ├── test_basic_agent_stack.py
│   │   ├── test_websocket_stack.py
│   │   └── test_multi_agent_stack.py
│   └── integration/        # Integration tests (10 tests)
│       ├── __init__.py
│       ├── test_basic_agent.py
│       └── test_multi_agent.py
├── shared/                  # Shared utilities
│   ├── __init__.py
│   ├── models/             # Pydantic models for structured outputs
│   │   ├── __init__.py
│   │   └── agent_protocol.py # Agent communication protocols
│   └── utils/              # Helper functions
│       └── __init__.py
├── docs/                    # Documentation
│   └── images/             # Architecture diagrams
│       ├── BasicQnA.png
│       ├── Real-time-Streaming.png
│       └── Multi-Agent-Orchestration.png
├── app.py                   # CDK app entry point
├── cdk.json                 # CDK configuration
├── pytest.ini               # Pytest configuration
├── requirements.txt         # Python dependencies
├── requirements-dev.txt     # Development dependencies
├── .env.example             # Environment variables template
├── .gitignore               # Git ignore rules
└── README.md               # This file
```

## Technology Stack

- **AI Framework**: Pydantic AI 0.0.13+ with BedrockConverseModel
- **AI/ML**: Amazon Bedrock (Claude 3.5 Sonnet v2 - us.anthropic.claude-3-5-sonnet-20241022-v2:0)
- **Compute**: AWS Lambda with Python 3.11 runtime and Lambda layers
- **API**: Amazon API Gateway (REST + WebSocket)
- **Data**: Amazon DynamoDB
- **Security**: AWS Cognito, WAF, KMS
- **Orchestration**: AWS Step Functions
- **Monitoring**: CloudWatch, X-Ray
- **IaC**: AWS CDK (Python)
- **Type Validation**: Pydantic 2.10.0 for structured outputs
- **AWS SDK**: boto3 1.35.0+

## Security

### 1. API Gateway Authorization

The solution implements a comprehensive authentication and authorization strategy using Amazon Cognito and API Gateway authorizers:

#### REST API Authorization (Basic Q&A & Multi-Agent)

**Authentication Flow**:
1. Users authenticate with Amazon Cognito User Pool using username/password
2. Cognito validates credentials and returns JWT tokens (ID token, access token, refresh token)
3. ID token is included in API requests via `Authorization: Bearer <token>` header
4. API Gateway Cognito Authorizer validates the JWT token before invoking Lambda functions

**Authorization Components**:
- **Cognito User Pool**: Manages user identities, passwords, and MFA
  - User Pool ID: Available in stack outputs as `UserPoolId`
  - Client ID: Available in stack outputs as `UserPoolClientId`
  - Password policy: Minimum 8 characters, requires uppercase, lowercase, numbers, and symbols
  - Account recovery: Email-based password reset
  
- **Cognito Authorizer**: Attached to API Gateway REST API
  - Validates JWT signature using Cognito public keys (JWKS)
  - Checks token expiration (1 hour validity)
  - Verifies token issuer matches User Pool
  - Caches authorization decisions for 300 seconds (5 minutes)
  - Returns 401 Unauthorized for invalid/expired tokens

- **Token Validation**: Automatic validation includes:
  - Signature verification using RS256 algorithm
  - Expiration time (`exp` claim)
  - Issuer (`iss` claim) matches Cognito User Pool
  - Audience (`aud` claim) matches Client ID
  - Token type (`token_use` claim) is "id"

**Example Authentication**:
```bash
# Get JWT token
export TOKEN=$(./scripts/get_token.sh)

# Use token in API request
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/prod/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is AWS Lambda?"}'
```

#### WebSocket API Authorization (Real-time Streaming)

**Authentication Flow**:
1. Users authenticate with Cognito to obtain JWT token
2. JWT token passed as query parameter during WebSocket connection: `wss://<api-id>.execute-api.us-east-1.amazonaws.com/prod?token=<jwt-token>`
3. Lambda Authorizer validates token and returns IAM policy
4. Connection is established only if token is valid

**Authorization Components**:
- **Lambda Authorizer**: Custom authorizer function for WebSocket API
  - Extracts token from query string parameter
  - Validates JWT signature and claims using Cognito JWKS
  - Returns IAM policy allowing/denying connection
  - Includes user context (user_id, email) in connection metadata
  - Rejects connections with invalid/expired tokens (401 Unauthorized)

**IAM Policy Generation**:
```python
# Allow policy for valid token
{
    "principalId": user_id,
    "policyDocument": {
        "Statement": [{
            "Action": "execute-api:Invoke",
            "Effect": "Allow",
            "Resource": connection_arn
        }]
    },
    "context": {
        "userId": user_id,
        "email": user_email
    }
}
```

#### WAF Protection

AWS WAF is attached to both REST and WebSocket APIs with the following rules:

- **Rate Limiting**: 100 requests per 5 minutes per IP address
- **AWS Managed Rules**:
  - Core Rule Set (CRS): Protection against OWASP Top 10 vulnerabilities
  - Known Bad Inputs: Blocks requests with known malicious patterns
  - SQL Injection: Prevents SQL injection attacks
  - Cross-Site Scripting (XSS): Blocks XSS attempts
- **IP Reputation**: Blocks requests from known malicious IP addresses
- **Geographic Restrictions**: Optional geo-blocking (configurable)

### 2. Amazon Bedrock Guardrails

The solution implements Amazon Bedrock Guardrails to ensure responsible AI usage and prevent harmful content generation:

#### Guardrail Configuration

**Guardrail ID**: `<guardrail-id>` (configured in Lambda environment variables)
**Guardrail Version**: `DRAFT` or specific version number

#### Content Filters

**Hate Speech**: MEDIUM threshold
- Blocks content promoting hate, discrimination, or violence against protected groups
- Filters based on race, ethnicity, religion, gender, sexual orientation, disability

**Insults**: MEDIUM threshold
- Prevents generation of insulting, demeaning, or offensive language
- Blocks personal attacks and derogatory content

**Sexual Content**: MEDIUM threshold
- Filters sexually explicit content and inappropriate sexual references
- Blocks adult content and sexual solicitation

**Violence**: MEDIUM threshold
- Prevents graphic violence, gore, and violent threats
- Blocks content promoting self-harm or harm to others

**Misconduct**: MEDIUM threshold
- Filters illegal activities, dangerous advice, and unethical behavior
- Blocks instructions for harmful or illegal actions

**Prompt Attacks**: HIGH threshold
- Detects and blocks prompt injection attempts
- Prevents jailbreaking and adversarial prompts
- Protects against prompt leaking and system prompt extraction

#### Sensitive Information Filters (PII Detection)

**Personally Identifiable Information (PII)**:
- **Email Addresses**: BLOCK action - Redacts email addresses from inputs/outputs
- **Phone Numbers**: BLOCK action - Redacts phone numbers (US and international formats)
- **Social Security Numbers**: BLOCK action - Redacts SSN patterns
- **Credit Card Numbers**: BLOCK action - Redacts credit card numbers (all major issuers)
- **Driver's License Numbers**: BLOCK action - Redacts US driver's license numbers
- **Passport Numbers**: BLOCK action - Redacts passport numbers
- **Bank Account Numbers**: BLOCK action - Redacts bank account information
- **IP Addresses**: ANONYMIZE action - Replaces with generic placeholder
- **MAC Addresses**: ANONYMIZE action - Replaces with generic placeholder

**Regulatory Compliance**:
- GDPR compliance for EU user data
- HIPAA compliance for healthcare information (if applicable)
- PCI DSS compliance for payment card data

#### Topic Filters

**Denied Topics**:
- Financial advice (investment recommendations, stock tips)
- Medical diagnosis and treatment recommendations
- Legal advice and interpretation
- Political campaign content and endorsements
- Cryptocurrency trading advice
- Gambling and betting strategies

**Topic Detection**: Uses semantic similarity to identify and block denied topics even when not explicitly mentioned

#### Word Filters

**Profanity Filter**: Blocks common profanity and offensive language
**Custom Blocklist**: Organization-specific terms to block (configurable)

#### Guardrail Application

Guardrails are applied at two stages:

1. **Input Validation**: Before sending user prompts to Bedrock
   - Validates user input against content filters
   - Blocks requests containing PII or denied topics
   - Returns error message if input violates policies

2. **Output Validation**: After receiving model responses
   - Validates generated content against content filters
   - Redacts PII from model outputs
   - Blocks responses containing harmful content
   - Returns sanitized response to user

**Implementation in Lambda**:
```python
# Bedrock client with guardrails
bedrock_client = boto3.client('bedrock-runtime')

response = bedrock_client.converse(
    modelId=model_id,
    messages=messages,
    guardrailConfig={
        'guardrailIdentifier': os.environ['GUARDRAIL_ID'],
        'guardrailVersion': os.environ['GUARDRAIL_VERSION'],
        'trace': 'enabled'  # Enable guardrail tracing for debugging
    }
)

# Check guardrail action
if response.get('stopReason') == 'guardrail_intervened':
    # Request blocked by guardrails
    return {
        'statusCode': 400,
        'body': json.dumps({
            'error': 'Content policy violation',
            'message': 'Your request was blocked by content filters'
        })
    }
```

**Monitoring & Logging**:
- CloudWatch Logs: All guardrail interventions logged with details
- CloudWatch Metrics: Track guardrail block rate and policy violations
- X-Ray Tracing: Trace guardrail evaluation in request flow

### 3. Amazon Bedrock Model Specification

#### Model Details

**Model ID**: `us.anthropic.claude-3-5-sonnet-20241022-v2:0`

**Model Name**: Claude 3.5 Sonnet v2 (Anthropic)

**Model Type**: Cross-Region Inference Profile

**Model Capabilities**:
- **Context Window**: 200,000 tokens (input)
- **Max Output Tokens**: 8,192 tokens
- **Streaming Support**: Yes (used in WebSocket streaming)
- **Function Calling**: Yes (tool use)
- **Vision**: Yes (image understanding)
- **Languages**: Multiple languages supported (English optimized)

**Model Lifecycle**:
- **Status**: Active and generally available
- **Release Date**: October 22, 2024
- **Deprecation**: No deprecation announced
- **Recommended For**: Production workloads requiring high performance and reliability

**Cross-Region Inference**:
- **Profile Region**: US (multi-region)
- **Benefits**: 
  - Higher availability through automatic failover
  - Lower latency through intelligent routing
  - Increased throughput limits
  - No single region dependency
- **Regions Included**: us-east-1, us-west-2, and additional US regions

#### Model Configuration

**Temperature**: 0.7 (balanced creativity and consistency)
**Top P**: 0.9 (nucleus sampling for diverse outputs)
**Top K**: 250 (limits token selection for quality)
**Max Tokens**: 4096 (configurable per use case)

**System Prompts**:
- **Basic Agent**: "You are a helpful AI assistant. Provide clear, accurate, and concise responses."
- **Streaming Agent**: "You are a helpful AI assistant. Provide detailed responses in a conversational tone."
- **Coordinator Agent**: "You are a task coordinator. Analyze tasks and route them to appropriate specialized agents."
- **Researcher Agent**: "You are a research specialist. Gather comprehensive information and provide detailed findings."
- **Analyst Agent**: "You are a data analyst. Analyze information and provide actionable insights."

#### Model Access & Permissions

**Bedrock Model Access**:
1. Navigate to Amazon Bedrock console
2. Go to "Model access" in left navigation
3. Request access to "Claude 3.5 Sonnet v2" model
4. Wait for approval (typically instant for most accounts)
5. Verify access status shows "Access granted"

**IAM Permissions Required**:
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "bedrock:InvokeModelWithResponseStream"
            ],
            "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0"
        }
    ]
}
```

**Lambda Execution Role**: Automatically granted permissions via CDK stack

#### Model Selection Rationale

**Why Claude 3.5 Sonnet v2**:
- **Performance**: Best-in-class reasoning and instruction following
- **Streaming**: Native support for token-by-token streaming
- **Structured Outputs**: Excellent JSON generation for Pydantic models
- **Context Length**: 200K tokens for complex multi-agent workflows
- **Reliability**: Cross-region inference for high availability
- **Cost-Effective**: Balanced performance/cost ratio for production use

**Alternative Models** (configurable via environment variables):
- `anthropic.claude-3-opus-20240229-v1:0`: Higher capability, higher cost
- `anthropic.claude-3-haiku-20240307-v1:0`: Faster, lower cost, reduced capability
- `anthropic.claude-3-sonnet-20240229-v1:0`: Previous version (v1)

**Model Monitoring**:
- CloudWatch Metrics: Track token usage, latency, and error rates
- Cost Tracking: Monitor Bedrock API costs per model invocation
- Performance Metrics: Measure response quality and user satisfaction

### Encryption

- **In Transit**: TLS 1.2+ for all API calls
- **At Rest**: KMS encryption for DynamoDB

### Best Practices

- Least privilege IAM roles
- VPC endpoints for private communication (optional)
- CloudWatch logging for audit trails
- X-Ray tracing for request tracking
- Regular security audits and penetration testing
- Automated vulnerability scanning with AWS Inspector
- Secrets management with AWS Secrets Manager
- Regular token rotation and key rotation policies

## Monitoring

### CloudWatch Dashboards

- Lambda execution metrics
- API Gateway request/error rates
- Step Functions execution status
- Bedrock token usage

### Alarms

- Lambda errors and throttles
- API Gateway 4xx/5xx errors
- Step Functions failed executions

### X-Ray Tracing

- End-to-end request tracing
- Performance bottleneck identification
- Service map visualization

## Verification

### Verify Cleanup and Deployment

Run the automated verification script to ensure all removed resources are gone and remaining infrastructure is correct:

```bash
./scripts/verify_cleanup.sh
```

This script checks:
- ✅ Removed stacks are deleted
- ✅ Expected stacks are present
- ✅ Removed Lambda functions are gone
- ✅ No orphaned resources
- ✅ CDK synth works
- ✅ All unit tests pass

For detailed verification steps, see `CLEANUP_VERIFICATION.md`.

## Cleanup

### Destroy All Stacks

```bash
# Destroy all stacks
cdk destroy --all

# Or destroy individually (reverse order)
cdk destroy PydanticAIMultiAgentStack
cdk destroy PydanticAIWebSocketStack
cdk destroy PydanticAIBasicAgentStack
cdk destroy PydanticAIBaseStack
cdk destroy PydanticAISecurityStack
```

### Clean Up Additional Resources

```bash
# Delete CloudWatch Log Groups
aws logs describe-log-groups --query 'logGroups[?starts_with(logGroupName, `/aws/lambda/PydanticAI`)].logGroupName' --output text | \
  xargs -I {} aws logs delete-log-group --log-group-name {}

# Delete ECR Repository
aws ecr delete-repository --repository-name pydantic-ai-agent --force
```
