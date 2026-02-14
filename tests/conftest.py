"""
pytest configuration and fixtures.
"""

import pytest
import time
import os
import tempfile

from server import create_app
from config import TestingConfig


@pytest.fixture
def app():
    """Create application for testing."""
    # Use temporary directory for test database
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a test config with temp paths
        class TempTestConfig(TestingConfig):
            DATABASE_PATH = os.path.join(tmpdir, 'test.db')
            SEED_DATA_DIR = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'data', 'seed'
            )
            SCHEMA_PATH = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'data', 'schema.sql'
            )
            RESET_DB_ON_STARTUP = True
        
        app = create_app(TempTestConfig)
        app.config['TESTING'] = True
        
        yield app


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def auth_headers():
    """Generate valid OAuth headers for testing."""
    timestamp = str(int(time.time()))
    
    return {
        'Authorization': (
            f'OAuth realm="MOCK_ACCOUNT",'
            f'oauth_consumer_key="mock_consumer_key_abc123",'
            f'oauth_token="mock_token_id_def456",'
            f'oauth_signature_method="HMAC-SHA256",'
            f'oauth_timestamp="{timestamp}",'
            f'oauth_nonce="testnonce123",'
            f'oauth_version="1.0",'
            f'oauth_signature="testsignature"'
        ),
        'Content-Type': 'application/json'
    }
