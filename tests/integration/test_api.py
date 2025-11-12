"""
Integration tests for the API.
These tests require a deployed stack with real AWS resources.

Usage:
    export API_URL=https://xxxxx.execute-api.region.amazonaws.com/dev
    export JWT_TOKEN=your-jwt-token
    export ADMIN_JWT_TOKEN=your-admin-jwt-token
    pytest tests/integration/
"""
import os
import pytest
import requests


# Skip integration tests if environment variables are not set
pytestmark = pytest.mark.skipif(
    not os.environ.get('API_URL'),
    reason="Integration tests require API_URL environment variable"
)


@pytest.fixture
def api_url():
    """Get API URL from environment."""
    return os.environ.get('API_URL')


@pytest.fixture
def patient_jwt_token():
    """Get patient JWT token from environment."""
    return os.environ.get('JWT_TOKEN')


@pytest.fixture
def admin_jwt_token():
    """Get admin JWT token from environment."""
    return os.environ.get('ADMIN_JWT_TOKEN')


def test_health_endpoint(api_url):
    """Test the health check endpoint (public)."""
    response = requests.get(f"{api_url}/health")
    
    assert response.status_code == 200
    
    data = response.json()
    assert data['status'] == 'healthy'
    assert 'timestamp' in data


def test_patient_me_with_valid_token(api_url, patient_jwt_token):
    """Test patient endpoint with valid JWT."""
    if not patient_jwt_token:
        pytest.skip("JWT_TOKEN not provided")
    
    headers = {'Authorization': f'Bearer {patient_jwt_token}'}
    response = requests.get(f"{api_url}/patient/me", headers=headers)
    
    assert response.status_code in [200, 404]
    
    if response.status_code == 200:
        data = response.json()
        assert 'patient_id' in data
        assert 'name' in data
        assert 'sex' in data


def test_patient_me_without_token(api_url):
    """Test patient endpoint without JWT (should fail)."""
    response = requests.get(f"{api_url}/patient/me")
    
    assert response.status_code == 401


def test_admin_overview_with_admin_token(api_url, admin_jwt_token):
    """Test admin overview endpoint with admin JWT."""
    if not admin_jwt_token:
        pytest.skip("ADMIN_JWT_TOKEN not provided")
    
    headers = {'Authorization': f'Bearer {admin_jwt_token}'}
    response = requests.get(f"{api_url}/admin/metrics/overview", headers=headers)
    
    assert response.status_code == 200
    
    data = response.json()
    assert 'total_patients' in data
    assert 'avg_bmi' in data
    assert 'counts_by_sex' in data
    assert 'top_diseases' in data


def test_admin_overview_with_patient_token(api_url, patient_jwt_token):
    """Test admin endpoint with patient JWT (should fail)."""
    if not patient_jwt_token:
        pytest.skip("JWT_TOKEN not provided")
    
    headers = {'Authorization': f'Bearer {patient_jwt_token}'}
    response = requests.get(f"{api_url}/admin/metrics/overview", headers=headers)
    
    assert response.status_code == 403


def test_admin_diseases_endpoint(api_url, admin_jwt_token):
    """Test admin diseases endpoint."""
    if not admin_jwt_token:
        pytest.skip("ADMIN_JWT_TOKEN not provided")
    
    headers = {'Authorization': f'Bearer {admin_jwt_token}'}
    response = requests.get(f"{api_url}/admin/metrics/diseases", headers=headers)
    
    assert response.status_code == 200
    
    data = response.json()
    assert 'diseases' in data
    assert 'total_count' in data


def test_admin_medications_endpoint(api_url, admin_jwt_token):
    """Test admin medications endpoint."""
    if not admin_jwt_token:
        pytest.skip("ADMIN_JWT_TOKEN not provided")
    
    headers = {'Authorization': f'Bearer {admin_jwt_token}'}
    response = requests.get(f"{api_url}/admin/metrics/medications", headers=headers)
    
    assert response.status_code == 200
    
    data = response.json()
    assert 'medications' in data
    assert 'total_count' in data

