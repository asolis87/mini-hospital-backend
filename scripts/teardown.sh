#!/bin/bash
# Automated teardown script for Hospital Backend

set -e  # Exit on error

echo "=========================================="
echo "Hospital Backend - Teardown"
echo "=========================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Get stack name
STACK_NAME=$(grep 'stack_name' samconfig.toml | cut -d'"' -f2 2>/dev/null || echo "hospital-backend")

echo -e "${YELLOW}Stack name: $STACK_NAME${NC}"
echo ""

# Confirm deletion
read -p "Are you sure you want to delete the stack '$STACK_NAME'? (yes/no): " confirmation

if [ "$confirmation" != "yes" ]; then
    echo -e "${RED}Teardown cancelled.${NC}"
    exit 0
fi

echo ""
echo -e "${YELLOW}Getting stack resources...${NC}"

# Get S3 bucket name
DASHBOARD_BUCKET=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`DashboardBucketName`].OutputValue' --output text 2>/dev/null || echo "")

if [ -n "$DASHBOARD_BUCKET" ]; then
    echo -e "${YELLOW}Emptying S3 bucket: $DASHBOARD_BUCKET${NC}"
    aws s3 rm s3://$DASHBOARD_BUCKET --recursive
    echo -e "${GREEN}✓ S3 bucket emptied${NC}"
else
    echo -e "${YELLOW}No S3 bucket found (or already deleted)${NC}"
fi

echo ""
echo -e "${YELLOW}Deleting CloudFormation stack...${NC}"
sam delete --stack-name $STACK_NAME --no-prompts

echo ""
echo -e "${GREEN}✓ Stack deletion initiated${NC}"
echo ""
echo "The stack is being deleted. This may take a few minutes."
echo "You can monitor progress in the AWS CloudFormation console."
echo ""
echo "=========================================="

