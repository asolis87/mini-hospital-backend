#!/usr/bin/env python3
"""
Script to create or promote a user to Admin group in Cognito.

Usage:
    python make_admin_user.py --email admin@hospital.com
    python make_admin_user.py --email admin@hospital.com --password AdminPass123!
"""
import argparse
import logging
import os
import sys
import boto3
from botocore.exceptions import ClientError

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Cognito client
cognito = boto3.client('cognito-idp')


def create_admin_user(user_pool_id, email, password, name=None):
    """
    Create a new admin user in Cognito.
    
    Args:
        user_pool_id: Cognito User Pool ID
        email: Admin email
        password: Admin password (temporary)
        name: Admin name (optional)
        
    Returns:
        User sub if successful, None otherwise
    """
    try:
        attributes = [
            {'Name': 'email', 'Value': email},
            {'Name': 'email_verified', 'Value': 'true'}
        ]
        
        if name:
            attributes.append({'Name': 'name', 'Value': name})
        
        response = cognito.admin_create_user(
            UserPoolId=user_pool_id,
            Username=email,
            UserAttributes=attributes,
            TemporaryPassword=password,
            MessageAction='SUPPRESS',
            DesiredDeliveryMediums=['EMAIL']
        )
        
        # Extract user sub
        user_sub = None
        for attr in response['User']['Attributes']:
            if attr['Name'] == 'sub':
                user_sub = attr['Value']
                break
        
        logger.info(f"Created admin user: {email} (sub: {user_sub})")
        return user_sub
    
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'UsernameExistsException':
            logger.info(f"User already exists: {email}")
            # Get existing user's sub
            try:
                response = cognito.admin_get_user(
                    UserPoolId=user_pool_id,
                    Username=email
                )
                for attr in response['UserAttributes']:
                    if attr['Name'] == 'sub':
                        return attr['Value']
            except:
                pass
            return None
        else:
            logger.error(f"Error creating admin user: {str(e)}")
            return None


def add_user_to_admin_group(user_pool_id, username):
    """
    Add user to the Admin group.
    
    Args:
        user_pool_id: Cognito User Pool ID
        username: Username (email)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        cognito.admin_add_user_to_group(
            UserPoolId=user_pool_id,
            Username=username,
            GroupName='Admin'
        )
        logger.info(f"Added {username} to Admin group")
        return True
    except ClientError as e:
        logger.error(f"Error adding user to Admin group: {str(e)}")
        return False


def set_permanent_password(user_pool_id, username, password):
    """
    Set a permanent password for the user.
    
    Args:
        user_pool_id: Cognito User Pool ID
        username: Username (email)
        password: Permanent password
        
    Returns:
        True if successful, False otherwise
    """
    try:
        cognito.admin_set_user_password(
            UserPoolId=user_pool_id,
            Username=username,
            Password=password,
            Permanent=True
        )
        logger.info(f"Set permanent password for {username}")
        return True
    except ClientError as e:
        logger.error(f"Error setting permanent password: {str(e)}")
        return False


def main():
    """Main function to create admin user."""
    parser = argparse.ArgumentParser(
        description='Create or promote a user to Admin group'
    )
    parser.add_argument(
        '--user-pool-id',
        type=str,
        help='Cognito User Pool ID (or set USER_POOL_ID env var)'
    )
    parser.add_argument(
        '--email',
        type=str,
        required=True,
        help='Admin user email'
    )
    parser.add_argument(
        '--password',
        type=str,
        default='AdminPass123!',
        help='Admin password (default: AdminPass123!)'
    )
    parser.add_argument(
        '--name',
        type=str,
        default='Admin User',
        help='Admin display name (default: Admin User)'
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
    
    logger.info("=" * 60)
    logger.info("Creating Admin User")
    logger.info("=" * 60)
    logger.info(f"User Pool ID: {user_pool_id}")
    logger.info(f"Email: {args.email}")
    logger.info(f"Name: {args.name}")
    
    # Create or get user
    user_sub = create_admin_user(user_pool_id, args.email, args.password, args.name)
    
    if not user_sub:
        logger.error("Failed to create or retrieve admin user")
        sys.exit(1)
    
    # Add to Admin group
    if not add_user_to_admin_group(user_pool_id, args.email):
        logger.error("Failed to add user to Admin group")
        sys.exit(1)
    
    # Set permanent password
    if not set_permanent_password(user_pool_id, args.email, args.password):
        logger.warning("Failed to set permanent password (user may need to change on first login)")
    
    # Summary
    logger.info("=" * 60)
    logger.info("Admin user created successfully!")
    logger.info("=" * 60)
    logger.info(f"Email: {args.email}")
    logger.info(f"Password: {args.password}")
    logger.info(f"User Sub: {user_sub}")
    logger.info("")
    logger.info("IMPORTANT: Save these credentials securely!")
    logger.info("You can use these credentials to sign in to the dashboard.")
    logger.info("=" * 60)


if __name__ == '__main__':
    main()

