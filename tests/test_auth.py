"""
Tests for authentication module.
"""

import pytest
import time


class TestTBAValidator:
    """Tests for OAuth validation."""
    
    def test_requires_auth_header(self, client):
        """Requests without auth should return 401."""
        response = client.get('/services/rest/record/v1/customer/100')
        assert response.status_code == 401
    
    def test_accepts_valid_auth_header(self, client, auth_headers):
        """Requests with valid auth should succeed."""
        response = client.get('/services/rest/record/v1/customer', headers=auth_headers)
        # Should not get 401 (might get 200 or other code)
        assert response.status_code != 401
    
    def test_requires_all_oauth_fields(self, client):
        """Auth header must contain all required fields."""
        incomplete_header = {
            'Authorization': 'OAuth realm="MOCK_ACCOUNT",oauth_consumer_key="test"'
        }
        
        response = client.get('/services/rest/record/v1/customer', headers=incomplete_header)
        assert response.status_code == 401
    
    def test_validates_timestamp(self, client):
        """OAuth timestamp must be within valid range."""
        old_timestamp = str(int(time.time()) - 400)  # 400 seconds ago (too old)
        
        headers = {
            'Authorization': (
                f'OAuth realm="MOCK_ACCOUNT",'
                f'oauth_consumer_key="mock_consumer_key_abc123",'
                f'oauth_token="mock_token_id_def456",'
                f'oauth_signature_method="HMAC-SHA256",'
                f'oauth_timestamp="{old_timestamp}",'
                f'oauth_nonce="testnonce",'
                f'oauth_version="1.0",'
                f'oauth_signature="sig"'
            )
        }
        
        response = client.get('/services/rest/record/v1/customer', headers=headers)
        assert response.status_code == 401


class TestMockCredentials:
    """Tests for mock credentials helper."""
    
    def test_get_mock_credentials(self):
        """Mock credentials should be available."""
        from auth import get_mock_credentials
        
        creds = get_mock_credentials()
        
        assert 'account_id' in creds
        assert 'consumer_key' in creds
        assert 'consumer_secret' in creds
        assert 'token_id' in creds
        assert 'token_secret' in creds
        assert 'base_url' in creds
