"""
Unit tests for authentication and authorization utilities.
"""
import pytest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))

from lib.auth import (
    extract_claims_from_event,
    get_user_sub,
    get_user_groups,
    is_admin,
    require_admin,
    get_user_email
)


def test_extract_claims_from_event(sample_api_gateway_event):
    """Test extracting JWT claims from API Gateway event."""
    claims = extract_claims_from_event(sample_api_gateway_event)
    
    assert claims is not None
    assert claims['sub'] == 'test-sub-123'
    assert claims['email'] == 'test@example.com'
    assert 'Patients' in claims['cognito:groups']


def test_extract_claims_missing_context():
    """Test extracting claims when context is missing."""
    event = {'requestContext': {}}
    
    with pytest.raises(ValueError, match="No JWT claims found"):
        extract_claims_from_event(event)


def test_get_user_sub(sample_api_gateway_event):
    """Test getting user sub from event."""
    user_sub = get_user_sub(sample_api_gateway_event)
    assert user_sub == 'test-sub-123'


def test_get_user_sub_missing():
    """Test getting user sub when it's missing."""
    event = {
        'requestContext': {
            'authorizer': {
                'jwt': {
                    'claims': {}
                }
            }
        }
    }
    
    with pytest.raises(ValueError, match="User sub not found"):
        get_user_sub(event)


def test_get_user_groups(sample_api_gateway_event):
    """Test getting user groups from event."""
    groups = get_user_groups(sample_api_gateway_event)
    
    assert isinstance(groups, list)
    assert 'Patients' in groups


def test_get_user_groups_empty():
    """Test getting user groups when none exist."""
    event = {
        'requestContext': {
            'authorizer': {
                'jwt': {
                    'claims': {
                        'sub': 'test-123'
                    }
                }
            }
        }
    }
    
    groups = get_user_groups(event)
    assert groups == []


def test_is_admin_true(sample_admin_event):
    """Test is_admin returns True for admin user."""
    assert is_admin(sample_admin_event) is True


def test_is_admin_false(sample_api_gateway_event):
    """Test is_admin returns False for non-admin user."""
    assert is_admin(sample_api_gateway_event) is False


def test_require_admin_success(sample_admin_event):
    """Test require_admin succeeds for admin user."""
    # Should not raise exception
    require_admin(sample_admin_event)


def test_require_admin_failure(sample_api_gateway_event):
    """Test require_admin raises PermissionError for non-admin."""
    with pytest.raises(PermissionError, match="Admin privileges required"):
        require_admin(sample_api_gateway_event)


def test_get_user_email(sample_api_gateway_event):
    """Test getting user email from event."""
    email = get_user_email(sample_api_gateway_event)
    assert email == 'test@example.com'


def test_get_user_email_missing():
    """Test getting user email when it's missing."""
    event = {
        'requestContext': {
            'authorizer': {
                'jwt': {
                    'claims': {
                        'sub': 'test-123'
                    }
                }
            }
        }
    }
    
    email = get_user_email(event)
    assert email is None

