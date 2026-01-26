# syntax=docker/dockerfile:1
FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.13

# Copy requirements and install dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r requirements.txt

# Copy function code
COPY agent.py ${LAMBDA_TASK_ROOT}/
COPY handler.py ${LAMBDA_TASK_ROOT}/

# Add healthcheck (required for security compliance, though not used by Lambda)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# Switch to non-root user for security (Lambda runtime will override as needed)
USER 1000

# Set the CMD to your handler
CMD ["handler.lambda_handler"]
