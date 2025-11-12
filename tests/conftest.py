"""
Pytest configuration and shared fixtures.
"""
import os
import pytest
from datetime import datetime


@pytest.fixture
def mock_env_vars(monkeypatch):
    """Set up mock environment variables for tests."""
    monkeypatch.setenv('DYNAMODB_TABLE', 'test-table')
    monkeypatch.setenv('USER_POOL_ID', 'us-east-1_TEST123')
    monkeypatch.setenv('AWS_REGION', 'us-east-1')


@pytest.fixture
def sample_patient_record():
    """Sample patient record for testing."""
    return {
        'patient_id': 'test-sub-123',
        'name': 'John Doe',
        'sex': 'M',
        'date_of_birth': '1990-01-15',
        'bmi': 24.5,
        'medications': ['lisinopril 10 mg', 'metformin 500 mg'],
        'diseases': ['hypertension', 'type 2 diabetes']
    }


@pytest.fixture
def sample_api_gateway_event():
    """Sample API Gateway HTTP API event."""
    return {
        'version': '2.0',
        'routeKey': 'GET /patient/me',
        'rawPath': '/patient/me',
        'headers': {
            'authorization': 'Bearer mock-jwt-token',
            'content-type': 'application/json'
        },
        'requestContext': {
            'http': {
                'method': 'GET',
                'path': '/patient/me'
            },
            'authorizer': {
                'jwt': {
                    'claims': {
                        'sub': 'test-sub-123',
                        'email': 'test@example.com',
                        'cognito:groups': ['Patients']
                    }
                }
            }
        }
    }


@pytest.fixture
def sample_admin_event():
    """Sample API Gateway event with admin authorization."""
    return {
        'version': '2.0',
        'routeKey': 'GET /admin/metrics/overview',
        'rawPath': '/admin/metrics/overview',
        'headers': {
            'authorization': 'Bearer mock-admin-jwt-token',
            'content-type': 'application/json'
        },
        'requestContext': {
            'http': {
                'method': 'GET',
                'path': '/admin/metrics/overview'
            },
            'authorizer': {
                'jwt': {
                    'claims': {
                        'sub': 'admin-sub-456',
                        'email': 'admin@example.com',
                        'cognito:groups': ['Admin']
                    }
                }
            }
        }
    }


@pytest.fixture
def lambda_context():
    """Mock Lambda context object."""
    class MockContext:
        function_name = 'test-function'
        memory_limit_in_mb = 256
        invoked_function_arn = 'arn:aws:lambda:us-east-1:123456789012:function:test-function'
        aws_request_id = 'test-request-id-123'
    
    return MockContext()


@pytest.fixture
def sample_patients_list():
    """Sample list of patient records for aggregation tests."""
    return [
        {
            'patient_id': 'sub-1',
            'name': 'Patient One',
            'sex': 'M',
            'date_of_birth': '1980-05-20',
            'bmi': 25.5,
            'medications': ['aspirin 81 mg'],
            'diseases': ['hypertension']
        },
        {
            'patient_id': 'sub-2',
            'name': 'Patient Two',
            'sex': 'F',
            'date_of_birth': '1992-08-15',
            'bmi': 22.0,
            'medications': ['metformin 500 mg'],
            'diseases': ['type 2 diabetes']
        },
        {
            'patient_id': 'sub-3',
            'name': 'Patient Three',
            'sex': 'X',
            'date_of_birth': '1975-12-10',
            'bmi': 28.3,
            'medications': ['lisinopril 10 mg', 'atorvastatin 20 mg'],
            'diseases': ['hypertension', 'hyperlipidemia']
        }
    ]

