"""
Patient self-service endpoint handler.
Allows authenticated patients to retrieve their own medical record.
"""
import json
import logging
from lib.auth import get_user_sub
from lib.db import get_patient_record
from lib.models import PatientRecord, ErrorResponse

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """
    Lambda handler for GET /patient/me endpoint.
    
    Returns the authenticated patient's medical record.
    Authorization: Patient can only access their own record (verified by JWT sub).
    
    Args:
        event: API Gateway HTTP API event (with JWT authorizer context)
        context: Lambda context object
        
    Returns:
        API Gateway response with patient record or error
    """
    try:
        # Extract user's sub from JWT token
        user_sub = get_user_sub(event)
        logger.info(f"Patient record requested by user: {user_sub}")
        
        # Retrieve patient record from DynamoDB
        # The patient_id in DynamoDB matches the Cognito sub
        record = get_patient_record(user_sub)
        
        if not record:
            # Patient authenticated but no record found
            logger.warning(f"No medical record found for patient: {user_sub}")
            error = ErrorResponse(
                error="NotFound",
                message="No medical record found for your account. Please contact support.",
                status_code=404
            )
            return {
                "statusCode": 404,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"
                },
                "body": error.model_dump_json()
            }
        
        # Validate record with Pydantic model
        try:
            patient_record = PatientRecord(**record)
        except Exception as validation_error:
            logger.error(f"Record validation failed: {str(validation_error)}")
            # Still return the record but log the issue
            patient_record = record
        
        # Return patient record
        logger.info(f"Successfully retrieved record for patient: {user_sub}")
        
        # If it's a Pydantic model, use model_dump(), otherwise json.dumps
        if isinstance(patient_record, PatientRecord):
            body = patient_record.model_dump_json()
        else:
            body = json.dumps(record)
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": body
        }
    
    except ValueError as e:
        # Authentication/authorization error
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
        logger.error(f"Unexpected error in patient_me handler: {str(e)}", exc_info=True)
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

