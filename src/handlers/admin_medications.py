"""
Admin medication metrics endpoint handler.
Provides histogram of medications across all patients.
"""
import json
import logging
from collections import Counter
from lib.auth import require_admin
from lib.db import scan_all_patients
from lib.models import ErrorResponse

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """
    Lambda handler for GET /admin/metrics/medications endpoint.
    
    Returns histogram of medications with counts.
    
    Authorization: Admin group only
    
    Args:
        event: API Gateway HTTP API event (with JWT authorizer context)
        context: Lambda context object
        
    Returns:
        API Gateway response with medication histogram or error
    """
    try:
        # Verify admin access
        require_admin(event)
        logger.info("Admin medication metrics requested")
        
        # Retrieve all patient records
        patients = scan_all_patients()
        
        # Count medications
        medication_counter = Counter()
        for patient in patients:
            medications = patient.get('medications', [])
            if medications:
                medication_counter.update(medications)
        
        # Convert to sorted dictionary (by count, descending)
        medications_dict = dict(medication_counter.most_common())
        
        # Build response
        metrics = {
            "medications": medications_dict,
            "total_count": sum(medications_dict.values()),
            "unique_medications": len(medications_dict)
        }
        
        logger.info(f"Medication metrics calculated: {len(medications_dict)} unique medications")
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps(metrics)
        }
    
    except PermissionError as e:
        # Not an admin
        logger.warning(f"Access denied: {str(e)}")
        error = ErrorResponse(
            error="Forbidden",
            message=str(e),
            status_code=403
        )
        return {
            "statusCode": 403,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": error.model_dump_json()
        }
    
    except ValueError as e:
        # Authentication error
        logger.error(f"Authorization error: {str(e)}")
        error = ErrorResponse(
            error="Unauthorized",
            message=str(e),
            status_code=401
        )
        return {
            "statusCode": 401,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": error.model_dump_json()
        }
    
    except Exception as e:
        # Unexpected error
        logger.error(f"Unexpected error in admin_medications handler: {str(e)}", exc_info=True)
        error = ErrorResponse(
            error="InternalServerError",
            message="An unexpected error occurred. Please try again later.",
            status_code=500
        )
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": error.model_dump_json()
        }

