#!/bin/bash
# Automated deployment script for Hospital Backend

set -e  # Exit on error

echo "=========================================="
echo "Hospital Backend - Automated Deployment"
echo "=========================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}ERROR: AWS CLI not found. Please install it first.${NC}"
    exit 1
fi

# Check SAM CLI
if ! command -v sam &> /dev/null; then
    echo -e "${RED}ERROR: AWS SAM CLI not found. Please install it first.${NC}"
    exit 1
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}ERROR: Python 3 not found. Please install it first.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites check passed${NC}"
echo ""

# Build
echo -e "${YELLOW}Building SAM application...${NC}"
sam build
echo -e "${GREEN}✓ Build complete${NC}"
echo ""

# Deploy
echo -e "${YELLOW}Deploying to AWS...${NC}"
sam deploy --guided
echo -e "${GREEN}✓ Deployment complete${NC}"
echo ""

# Get outputs
echo -e "${YELLOW}Retrieving stack outputs...${NC}"
STACK_NAME=$(grep 'stack_name' samconfig.toml | cut -d'"' -f2)

# Extract outputs
API_URL=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' --output text)
USER_POOL_ID=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`UserPoolId`].OutputValue' --output text)
USER_POOL_CLIENT_ID=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`UserPoolClientId`].OutputValue' --output text)
TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`PatientRecordsTableName`].OutputValue' --output text)
DASHBOARD_BUCKET=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`DashboardBucketName`].OutputValue' --output text)
DASHBOARD_URL=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`DashboardUrl`].OutputValue' --output text)

echo -e "${GREEN}✓ Stack outputs retrieved${NC}"
echo ""

# Display important information
echo "=========================================="
echo "DEPLOYMENT SUCCESSFUL!"
echo "=========================================="
echo ""
echo "Important Information:"
echo "----------------------"
echo "API URL: $API_URL"
echo "User Pool ID: $USER_POOL_ID"
echo "User Pool Client ID: $USER_POOL_CLIENT_ID"
echo "DynamoDB Table: $TABLE_NAME"
echo "Dashboard Bucket: $DASHBOARD_BUCKET"
echo "Dashboard URL: $DASHBOARD_URL"
echo ""

# Upload dashboard files to S3
echo -e "${YELLOW}Uploading dashboard files to S3...${NC}"
aws s3 cp dashboard/index.html s3://$DASHBOARD_BUCKET/ --content-type "text/html"
aws s3 cp dashboard/app.js s3://$DASHBOARD_BUCKET/ --content-type "application/javascript"
aws s3 cp dashboard/error.html s3://$DASHBOARD_BUCKET/ --content-type "text/html"
echo -e "${GREEN}✓ Dashboard uploaded${NC}"
echo ""

# Create .env file
echo -e "${YELLOW}Creating .env file...${NC}"
cat > .env << EOF
# AWS Configuration
AWS_REGION=us-east-1

# API Configuration
API_BASE_URL=$API_URL

# Cognito Configuration
USER_POOL_ID=$USER_POOL_ID
USER_POOL_CLIENT_ID=$USER_POOL_CLIENT_ID

# DynamoDB Configuration
DYNAMODB_TABLE_NAME=$TABLE_NAME

# Dashboard Configuration
DASHBOARD_URL=$DASHBOARD_URL
DASHBOARD_BUCKET=$DASHBOARD_BUCKET

# Seed Configuration
SEED_USER_COUNT=1000
SEED_OUTPUT_CSV=scripts/users_output.csv
ADMIN_EMAIL=admin@hospital.com
ADMIN_PASSWORD=AdminPass123!
EOF
echo -e "${GREEN}✓ .env file created${NC}"
echo ""

echo "=========================================="
echo "NEXT STEPS:"
echo "=========================================="
echo ""
echo "1. Seed users (optional):"
echo "   python scripts/seed_cognito_users.py --count 1000"
echo ""
echo "2. Seed patient records (optional):"
echo "   python scripts/seed_dynamodb_records.py"
echo ""
echo "3. Create admin user:"
echo "   python scripts/make_admin_user.py --email admin@hospital.com"
echo ""
echo "4. Access the dashboard:"
echo "   Open: $DASHBOARD_URL"
echo ""
echo "=========================================="

