"""
Admin overview metrics endpoint handler.
Provides aggregate statistics across all patients.
"""
import json
import logging
from datetime import datetime
from collections import Counter
from lib.auth import require_admin
from lib.db import scan_all_patients
from lib.models import ErrorResponse

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """
    Lambda handler for GET /admin/metrics/overview endpoint.
    
    Returns aggregate statistics:
    - Total patients
    - Average BMI
    - Counts by sex
    - Average age
    - Top 10 diseases
    
    Authorization: Admin group only
    
    Args:
        event: API Gateway HTTP API event (with JWT authorizer context)
        context: Lambda context object
        
    Returns:
        API Gateway response with overview metrics or error
    """
    try:
        # Verify admin access
        require_admin(event)
        logger.info("Admin overview metrics requested")
        
        # Retrieve all patient records
        patients = scan_all_patients()
        
        if not patients:
            logger.warning("No patient records found in database")
            return {
                "statusCode": 200,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"
                },
                "body": json.dumps({
                    "total_patients": 0,
                    "avg_bmi": 0.0,
                    "counts_by_sex": {},
                    "avg_age_years": 0.0,
                    "top_diseases": []
                })
            }
        
        # Calculate metrics
        total_patients = len(patients)
        
        # BMI statistics
        bmi_values = [p['bmi'] for p in patients if 'bmi' in p]
        avg_bmi = sum(bmi_values) / len(bmi_values) if bmi_values else 0.0
        
        # Sex distribution
        sex_counter = Counter(p.get('sex', 'Unknown') for p in patients)
        counts_by_sex = dict(sex_counter)
        
        # Age statistics
        ages = []
        for patient in patients:
            try:
                dob = patient.get('date_of_birth')
                if dob:
                    birth_date = datetime.strptime(dob, '%Y-%m-%d').date()
                    today = datetime.now().date()
                    age = today.year - birth_date.year
                    # Adjust if birthday hasn't occurred this year
                    if (today.month, today.day) < (birth_date.month, birth_date.day):
                        age -= 1
                    ages.append(age)
            except Exception as e:
                logger.warning(f"Error calculating age for patient: {str(e)}")
                continue
        
        avg_age_years = sum(ages) / len(ages) if ages else 0.0
        
        # Disease statistics (top 10)
        disease_counter = Counter()
        for patient in patients:
            diseases = patient.get('diseases', [])
            if diseases:
                disease_counter.update(diseases)
        
        # Get top 10 diseases
        top_diseases = [
            {"name": disease, "count": count}
            for disease, count in disease_counter.most_common(10)
        ]
        
        # Build response
        metrics = {
            "total_patients": total_patients,
            "avg_bmi": round(avg_bmi, 2),
            "counts_by_sex": counts_by_sex,
            "avg_age_years": round(avg_age_years, 1),
            "top_diseases": top_diseases
        }
        
        logger.info(f"Overview metrics calculated: {total_patients} patients")
        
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
        logger.error(f"Unexpected error in admin_overview handler: {str(e)}", exc_info=True)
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

