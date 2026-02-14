"""
Tests for the main server application.
"""

import pytest


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    def test_health_returns_200(self, client):
        """Health endpoint should return 200."""
        response = client.get('/health')
        assert response.status_code == 200
    
    def test_health_returns_expected_fields(self, client):
        """Health endpoint should return all expected fields."""
        response = client.get('/health')
        data = response.get_json()
        
        assert data['status'] == 'healthy'
        assert data['mock'] is True
        assert 'version' in data
        assert 'phase' in data
        assert data['storage'] == 'sqlite'
        assert 'recordTypes' in data
        assert isinstance(data['recordTypes'], list)


class TestCredentialsEndpoint:
    """Tests for mock credentials endpoint."""
    
    def test_credentials_returns_200(self, client):
        """Credentials endpoint should return 200."""
        response = client.get('/mock/credentials')
        assert response.status_code == 200
    
    def test_credentials_returns_required_fields(self, client):
        """Credentials should have all required fields."""
        response = client.get('/mock/credentials')
        data = response.get_json()
        
        assert 'credentials' in data
        creds = data['credentials']
        
        required_fields = [
            'account_id', 'consumer_key', 'consumer_secret',
            'token_id', 'token_secret', 'base_url'
        ]
        
        for field in required_fields:
            assert field in creds, f"Missing {field}"


class TestErrorHandlers:
    """Tests for error handlers."""
    
    def test_404_returns_netsuite_format(self, client):
        """404 errors should match NetSuite format."""
        response = client.get('/nonexistent')
        assert response.status_code == 404
        
        data = response.get_json()
        assert 'type' in data
        assert 'title' in data
        assert 'status' in data
        assert data['status'] == 404
        assert 'detail' in data
        assert 'o:errorDetails' in data
