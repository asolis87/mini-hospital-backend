"""
Health check endpoint handler.
Public endpoint (no authentication required).
"""
import json
import logging
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """
    Lambda handler for health check endpoint.
    
    Returns service status and timestamp.
    
    Args:
        event: API Gateway HTTP API event
        context: Lambda context object
        
    Returns:
        API Gateway response with 200 status
    """
    logger.info("Health check requested")
    
    response_body = {
        "status": "healthy",
        "service": "Hospital Mini-Backend",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.0"
    }
    
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(response_body)
    }

