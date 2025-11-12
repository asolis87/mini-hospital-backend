#!/usr/bin/env python3
"""
Script to seed DynamoDB with fake patient medical records.

Usage:
    python seed_dynamodb_records.py --input users_output.csv --table-name PatientRecords
    python seed_dynamodb_records.py --input users_output.csv --dry-run
"""
import argparse
import csv
import logging
import os
import sys
import random
from decimal import Decimal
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

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb')

# Common diseases with realistic prevalence
COMMON_DISEASES = [
    'hypertension', 'type 2 diabetes', 'asthma', 'coronary artery disease',
    'chronic kidney disease', 'COPD', 'heart failure', 'atrial fibrillation',
    'osteoarthritis', 'hyperlipidemia', 'anxiety disorder', 'depression',
    'gastroesophageal reflux disease', 'hypothyroidism', 'chronic back pain',
    'migraine', 'sleep apnea', 'anemia', 'allergic rhinitis', 'osteoporosis'
]

# Common medications
COMMON_MEDICATIONS = [
    'lisinopril 10 mg', 'metformin 500 mg', 'amlodipine 5 mg', 'atorvastatin 20 mg',
    'levothyroxine 50 mcg', 'omeprazole 20 mg', 'metoprolol 25 mg', 'albuterol inhaler',
    'losartan 50 mg', 'gabapentin 300 mg', 'hydrochlorothiazide 25 mg', 'sertraline 50 mg',
    'ibuprofen 400 mg', 'aspirin 81 mg', 'vitamin D3 1000 IU', 'insulin glargine',
    'warfarin 5 mg', 'simvastatin 40 mg', 'prednisone 10 mg', 'furosemide 20 mg'
]


def generate_bmi(age, sex):
    """Generate realistic BMI based on age and sex."""
    # Base BMI with some randomness
    if age < 30:
        base_bmi = random.normalvariate(24, 4)
    elif age < 50:
        base_bmi = random.normalvariate(26, 5)
    else:
        base_bmi = random.normalvariate(27, 5)
    
    # Slight adjustment for sex
    if sex == 'M':
        base_bmi += random.uniform(-1, 1)
    
    # Ensure reasonable range
    bmi = max(15.0, min(50.0, base_bmi))
    return round(bmi, 1)


def generate_diseases(age, bmi):
    """Generate realistic diseases based on age and BMI."""
    diseases = []
    
    # Number of diseases increases with age
    if age < 30:
        num_diseases = random.choices([0, 1, 2], weights=[0.7, 0.25, 0.05])[0]
    elif age < 50:
        num_diseases = random.choices([0, 1, 2, 3], weights=[0.4, 0.35, 0.2, 0.05])[0]
    else:
        num_diseases = random.choices([0, 1, 2, 3, 4], weights=[0.2, 0.3, 0.3, 0.15, 0.05])[0]
    
    # Higher BMI increases chance of certain diseases
    disease_pool = COMMON_DISEASES.copy()
    if bmi > 30:
        # Add more weight to metabolic diseases
        disease_pool.extend(['hypertension', 'type 2 diabetes', 'sleep apnea'])
    
    if num_diseases > 0:
        diseases = random.sample(disease_pool, min(num_diseases, len(disease_pool)))
    
    return diseases


def generate_medications(diseases, age):
    """Generate medications based on diseases and age."""
    medications = []
    
    # Base medications on diseases
    disease_med_map = {
        'hypertension': ['lisinopril 10 mg', 'amlodipine 5 mg', 'losartan 50 mg'],
        'type 2 diabetes': ['metformin 500 mg', 'insulin glargine'],
        'hyperlipidemia': ['atorvastatin 20 mg', 'simvastatin 40 mg'],
        'asthma': ['albuterol inhaler'],
        'COPD': ['albuterol inhaler'],
        'hypothyroidism': ['levothyroxine 50 mcg'],
        'gastroesophageal reflux disease': ['omeprazole 20 mg'],
        'anxiety disorder': ['sertraline 50 mg'],
        'depression': ['sertraline 50 mg'],
        'chronic back pain': ['gabapentin 300 mg', 'ibuprofen 400 mg'],
        'atrial fibrillation': ['warfarin 5 mg', 'metoprolol 25 mg'],
    }
    
    for disease in diseases:
        if disease in disease_med_map:
            med_options = disease_med_map[disease]
            medications.append(random.choice(med_options))
    
    # Add random medications (vitamins, etc.)
    if age > 50 and random.random() > 0.5:
        medications.append('vitamin D3 1000 IU')
    
    if age > 60 and random.random() > 0.6:
        medications.append('aspirin 81 mg')
    
    return list(set(medications))  # Remove duplicates


def calculate_age(birthdate):
    """Calculate age from birthdate string (YYYY-MM-DD)."""
    from datetime import datetime
    birth_date = datetime.strptime(birthdate, '%Y-%m-%d').date()
    today = datetime.now().date()
    age = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


def generate_patient_record(user_data):
    """Generate a complete patient medical record."""
    age = calculate_age(user_data['birthdate'])
    bmi = generate_bmi(age, user_data['sex'])
    diseases = generate_diseases(age, bmi)
    medications = generate_medications(diseases, age)
    
    record = {
        'patient_id': user_data['sub'],
        'name': user_data['name'],
        'sex': user_data['sex'],
        'date_of_birth': user_data['birthdate'],
        'bmi': Decimal(str(bmi)),
        'medications': medications,
        'diseases': diseases
    }
    
    return record


def put_patient_record(table, record, dry_run=False):
    """Write patient record to DynamoDB."""
    if dry_run:
        logger.info(f"[DRY RUN] Would write record for patient: {record['patient_id']}")
        return True
    
    try:
        table.put_item(Item=record)
        logger.debug(f"Wrote record for patient: {record['patient_id']}")
        return True
    except ClientError as e:
        logger.error(f"Error writing record: {str(e)}")
        return False


def main():
    """Main function to seed DynamoDB with patient records."""
    parser = argparse.ArgumentParser(
        description='Seed DynamoDB with fake patient medical records'
    )
    parser.add_argument(
        '--table-name',
        type=str,
        help='DynamoDB table name (or set DYNAMODB_TABLE_NAME env var)'
    )
    parser.add_argument(
        '--input',
        type=str,
        default='scripts/users_output.csv',
        help='Input CSV file from seed_cognito_users.py (default: scripts/users_output.csv)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Dry run mode (don\'t actually write to DynamoDB)'
    )
    parser.add_argument(
        '--region',
        type=str,
        default=os.environ.get('AWS_REGION', 'us-east-1'),
        help='AWS region (default: us-east-1)'
    )
    
    args = parser.parse_args()
    
    # Get table name
    table_name = args.table_name or os.environ.get('DYNAMODB_TABLE_NAME')
    if not table_name:
        logger.error("Table name is required (--table-name or DYNAMODB_TABLE_NAME env var)")
        sys.exit(1)
    
    # Check input file exists
    if not os.path.exists(args.input):
        logger.error(f"Input file not found: {args.input}")
        sys.exit(1)
    
    # Update region
    global dynamodb
    dynamodb = boto3.resource('dynamodb', region_name=args.region)
    table = dynamodb.Table(table_name)
    
    logger.info(f"Starting DynamoDB seed process...")
    logger.info(f"Table name: {table_name}")
    logger.info(f"Input file: {args.input}")
    logger.info(f"Dry Run: {args.dry_run}")
    
    # Read input CSV
    user_records = []
    with open(args.input, 'r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        user_records = list(reader)
    
    logger.info(f"Loaded {len(user_records)} user records from CSV")
    
    # Generate and write records
    success_count = 0
    failed_count = 0
    
    for i, user_data in enumerate(user_records):
        # Generate patient record
        patient_record = generate_patient_record(user_data)
        
        # Write to DynamoDB
        if put_patient_record(table, patient_record, args.dry_run):
            success_count += 1
        else:
            failed_count += 1
        
        # Progress update
        if (i + 1) % 100 == 0:
            logger.info(f"Progress: {i + 1}/{len(user_records)} records processed")
    
    # Summary
    logger.info("=" * 60)
    logger.info("Seed process complete!")
    logger.info(f"Successfully written: {success_count} records")
    logger.info(f"Failed: {failed_count} records")
    logger.info("=" * 60)


if __name__ == '__main__':
    main()

