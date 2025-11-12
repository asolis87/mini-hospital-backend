"""
Unit tests for admin metrics endpoints.
"""
import pytest
import json
import sys
import os
from unittest.mock import patch

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))


def test_admin_overview_success(sample_admin_event, lambda_context, sample_patients_list, mock_env_vars):
    """Test successful retrieval of overview metrics."""
    from handlers.admin_overview import handler
    
    with patch('handlers.admin_overview.scan_all_patients') as mock_scan:
        mock_scan.return_value = sample_patients_list
        
        response = handler(sample_admin_event, lambda_context)
        
        assert response['statusCode'] == 200
        
        body = json.loads(response['body'])
        assert body['total_patients'] == 3
        assert 'avg_bmi' in body
        assert 'counts_by_sex' in body
        assert body['counts_by_sex']['M'] == 1
        assert body['counts_by_sex']['F'] == 1
        assert body['counts_by_sex']['X'] == 1
        assert 'top_diseases' in body


def test_admin_overview_non_admin(sample_api_gateway_event, lambda_context, mock_env_vars):
    """Test that non-admin users are rejected."""
    from handlers.admin_overview import handler
    
    response = handler(sample_api_gateway_event, lambda_context)
    
    assert response['statusCode'] == 403
    
    body = json.loads(response['body'])
    assert body['error'] == 'Forbidden'


def test_admin_overview_empty_database(sample_admin_event, lambda_context, mock_env_vars):
    """Test with empty database."""
    from handlers.admin_overview import handler
    
    with patch('handlers.admin_overview.scan_all_patients') as mock_scan:
        mock_scan.return_value = []
        
        response = handler(sample_admin_event, lambda_context)
        
        assert response['statusCode'] == 200
        
        body = json.loads(response['body'])
        assert body['total_patients'] == 0
        assert body['avg_bmi'] == 0.0


def test_admin_diseases_success(sample_admin_event, lambda_context, sample_patients_list, mock_env_vars):
    """Test successful retrieval of disease metrics."""
    from handlers.admin_diseases import handler
    
    with patch('handlers.admin_diseases.scan_all_patients') as mock_scan:
        mock_scan.return_value = sample_patients_list
        
        response = handler(sample_admin_event, lambda_context)
        
        assert response['statusCode'] == 200
        
        body = json.loads(response['body'])
        assert 'diseases' in body
        assert body['diseases']['hypertension'] == 2
        assert body['diseases']['type 2 diabetes'] == 1
        assert body['total_count'] == 3


def test_admin_diseases_non_admin(sample_api_gateway_event, lambda_context, mock_env_vars):
    """Test that non-admin users are rejected."""
    from handlers.admin_diseases import handler
    
    response = handler(sample_api_gateway_event, lambda_context)
    
    assert response['statusCode'] == 403


def test_admin_medications_success(sample_admin_event, lambda_context, sample_patients_list, mock_env_vars):
    """Test successful retrieval of medication metrics."""
    from handlers.admin_medications import handler
    
    with patch('handlers.admin_medications.scan_all_patients') as mock_scan:
        mock_scan.return_value = sample_patients_list
        
        response = handler(sample_admin_event, lambda_context)
        
        assert response['statusCode'] == 200
        
        body = json.loads(response['body'])
        assert 'medications' in body
        assert 'lisinopril 10 mg' in body['medications']
        assert body['total_count'] > 0


def test_admin_medications_non_admin(sample_api_gateway_event, lambda_context, mock_env_vars):
    """Test that non-admin users are rejected."""
    from handlers.admin_medications import handler
    
    response = handler(sample_api_gateway_event, lambda_context)
    
    assert response['statusCode'] == 403

