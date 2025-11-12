#!/usr/bin/env python3
"""
Script to seed Cognito User Pool with fake patient users.

Usage:
    python seed_cognito_users.py --count 1000 --output users_output.csv
    python seed_cognito_users.py --count 100 --dry-run
"""
import argparse
import csv
import logging
import os
import sys
from datetime import datetime, timedelta
import random
import boto3
from faker import Faker
from botocore.exceptions import ClientError

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Faker
fake = Faker()

# Initialize Cognito client
cognito = boto3.client('cognito-idp')


def generate_fake_patient():
    """Generate a fake patient with realistic data."""
    gender = random.choice(['male', 'female'])
    
    # Generate birthdate (between 18 and 90 years old)
    years_ago = random.randint(18, 90)
    birthdate = datetime.now() - timedelta(days=years_ago * 365 + random.randint(0, 365))
    
    if gender == 'male':
        name = fake.name_male()
        sex = 'M'
    else:
        name = fake.name_female()
        sex = 'F'
    
    # Small chance of non-binary
    if random.random() < 0.02:
        sex = 'X'
    
    email = fake.unique.email()
    
    return {
        'name': name,
        'email': email,
        'gender': gender,
        'sex': sex,
        'birthdate': birthdate.strftime('%Y-%m-%d')
    }


def create_cognito_user(user_pool_id, patient_data, temporary_password, dry_run=False):
    """
    Create a user in Cognito User Pool.
    
    Args:
        user_pool_id: Cognito User Pool ID
        patient_data: Dictionary with patient data
        temporary_password: Temporary password for the user
        dry_run: If True, don't actually create the user
        
    Returns:
        User sub (UUID) or None if dry_run or error
    """
    if dry_run:
        logger.info(f"[DRY RUN] Would create user: {patient_data['email']}")
        return f"dry-run-{fake.uuid4()}"
    
    try:
        response = cognito.admin_create_user(
            UserPoolId=user_pool_id,
            Username=patient_data['email'],
            UserAttributes=[
                {'Name': 'email', 'Value': patient_data['email']},
                {'Name': 'email_verified', 'Value': 'true'},
                {'Name': 'name', 'Value': patient_data['name']},
                {'Name': 'birthdate', 'Value': patient_data['birthdate']},
                {'Name': 'gender', 'Value': patient_data['gender']},
            ],
            TemporaryPassword=temporary_password,
            MessageAction='SUPPRESS',  # Don't send email
            DesiredDeliveryMediums=['EMAIL']
        )
        
        # Extract user sub
        user_sub = None
        for attr in response['User']['Attributes']:
            if attr['Name'] == 'sub':
                user_sub = attr['Value']
                break
        
        logger.info(f"Created user: {patient_data['email']} (sub: {user_sub})")
        return user_sub
    
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'UsernameExistsException':
            logger.warning(f"User already exists: {patient_data['email']}")
            # Try to get existing user's sub
            try:
                response = cognito.admin_get_user(
                    UserPoolId=user_pool_id,
                    Username=patient_data['email']
                )
                for attr in response['UserAttributes']:
                    if attr['Name'] == 'sub':
                        return attr['Value']
            except:
                pass
            return None
        else:
            logger.error(f"Error creating user {patient_data['email']}: {str(e)}")
            return None


def add_user_to_patients_group(user_pool_id, username, dry_run=False):
    """Add user to the Patients group."""
    if dry_run:
        logger.info(f"[DRY RUN] Would add {username} to Patients group")
        return
    
    try:
        cognito.admin_add_user_to_group(
            UserPoolId=user_pool_id,
            Username=username,
            GroupName='Patients'
        )
        logger.debug(f"Added {username} to Patients group")
    except ClientError as e:
        logger.warning(f"Error adding user to group: {str(e)}")


def main():
    """Main function to seed Cognito users."""
    parser = argparse.ArgumentParser(
        description='Seed Cognito User Pool with fake patient users'
    )
    parser.add_argument(
        '--user-pool-id',
        type=str,
        help='Cognito User Pool ID (or set USER_POOL_ID env var)'
    )
    parser.add_argument(
        '--count',
        type=int,
        default=1000,
        help='Number of users to create (default: 1000)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='scripts/users_output.csv',
        help='Output CSV file path (default: scripts/users_output.csv)'
    )
    parser.add_argument(
        '--password',
        type=str,
        default='TempPass123!',
        help='Temporary password for all users (default: TempPass123!)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Dry run mode (don\'t actually create users)'
    )
    parser.add_argument(
        '--region',
        type=str,
        default=os.environ.get('AWS_REGION', 'us-east-1'),
        help='AWS region (default: us-east-1)'
    )
    
    args = parser.parse_args()
    
    # Get User Pool ID
    user_pool_id = args.user_pool_id or os.environ.get('USER_POOL_ID')
    if not user_pool_id:
        logger.error("User Pool ID is required (--user-pool-id or USER_POOL_ID env var)")
        sys.exit(1)
    
    # Update region
    global cognito
    cognito = boto3.client('cognito-idp', region_name=args.region)
    
    logger.info(f"Starting user seed process...")
    logger.info(f"User Pool ID: {user_pool_id}")
    logger.info(f"Count: {args.count}")
    logger.info(f"Output: {args.output}")
    logger.info(f"Dry Run: {args.dry_run}")
    
    # Prepare CSV output
    output_data = []
    
    # Create users
    created_count = 0
    failed_count = 0
    
    for i in range(args.count):
        patient_data = generate_fake_patient()
        
        user_sub = create_cognito_user(
            user_pool_id,
            patient_data,
            args.password,
            args.dry_run
        )
        
        if user_sub:
            # Add to Patients group
            add_user_to_patients_group(
                user_pool_id,
                patient_data['email'],
                args.dry_run
            )
            
            # Save to output
            output_data.append({
                'email': patient_data['email'],
                'temporary_password': args.password,
                'sub': user_sub,
                'name': patient_data['name'],
                'sex': patient_data['sex'],
                'birthdate': patient_data['birthdate']
            })
            
            created_count += 1
        else:
            failed_count += 1
        
        # Progress update
        if (i + 1) % 100 == 0:
            logger.info(f"Progress: {i + 1}/{args.count} users processed")
    
    # Write CSV output
    if not args.dry_run and output_data:
        with open(args.output, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['email', 'temporary_password', 'sub', 'name', 'sex', 'birthdate']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(output_data)
        
        logger.info(f"User data written to: {args.output}")
    
    # Summary
    logger.info("=" * 60)
    logger.info("Seed process complete!")
    logger.info(f"Successfully created: {created_count} users")
    logger.info(f"Failed: {failed_count} users")
    logger.info(f"Output file: {args.output}")
    logger.info("=" * 60)
    
    if not args.dry_run:
        logger.info(f"\nNext step: Run seed_dynamodb_records.py with --input {args.output}")


if __name__ == '__main__':
    main()

