"""
Unit tests for patient self-service endpoint.
"""
import pytest
import json
import sys
import os
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))


def test_patient_me_success(sample_api_gateway_event, lambda_context, sample_patient_record, mock_env_vars):
    """Test successful retrieval of patient record."""
    from handlers.patient_me import handler
    
    with patch('handlers.patient_me.get_patient_record') as mock_get:
        mock_get.return_value = sample_patient_record
        
        response = handler(sample_api_gateway_event, lambda_context)
        
        assert response['statusCode'] == 200
        
        body = json.loads(response['body'])
        assert body['patient_id'] == 'test-sub-123'
        assert body['name'] == 'John Doe'
        assert body['sex'] == 'M'
        
        # Verify get_patient_record was called with correct sub
        mock_get.assert_called_once_with('test-sub-123')


def test_patient_me_not_found(sample_api_gateway_event, lambda_context, mock_env_vars):
    """Test when patient record is not found."""
    from handlers.patient_me import handler
    
    with patch('handlers.patient_me.get_patient_record') as mock_get:
        mock_get.return_value = None
        
        response = handler(sample_api_gateway_event, lambda_context)
        
        assert response['statusCode'] == 404
        
        body = json.loads(response['body'])
        assert body['error'] == 'NotFound'


def test_patient_me_unauthorized(lambda_context, mock_env_vars):
    """Test with missing JWT claims."""
    from handlers.patient_me import handler
    
    event = {'requestContext': {}}
    
    response = handler(event, lambda_context)
    
    assert response['statusCode'] == 401
    
    body = json.loads(response['body'])
    assert body['error'] == 'Unauthorized'


def test_patient_me_database_error(sample_api_gateway_event, lambda_context, mock_env_vars):
    """Test handling of database errors."""
    from handlers.patient_me import handler
    
    with patch('handlers.patient_me.get_patient_record') as mock_get:
        mock_get.side_effect = Exception('DynamoDB error')
        
        response = handler(sample_api_gateway_event, lambda_context)
        
        assert response['statusCode'] == 500
        
        body = json.loads(response['body'])
        assert body['error'] == 'InternalServerError'

