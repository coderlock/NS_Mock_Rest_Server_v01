"""
Token-Based Authentication (TBA) validator for NetSuite OAuth 1.0.

This module validates OAuth 1.0 authorization headers. In non-strict mode,
it only validates structure. Full signature verification is not implemented
in the MVP.
"""

import logging
import re
import time
from functools import wraps
from flask import request, jsonify
from typing import Dict, Optional


logger = logging.getLogger(__name__)


class TBAValidator:
    """
    OAuth 1.0 Token-Based Authentication validator.
    
    In strict mode, validates OAuth signatures (not implemented in MVP).
    In non-strict mode, validates header structure only.
    """
    
    # OAuth header pattern
    OAUTH_PATTERN = re.compile(
        r'OAuth\s+realm="([^"]+)"'
        r'(?:,?\s*oauth_consumer_key="([^"]+)")?'
        r'(?:,?\s*oauth_token="([^"]+)")?'
        r'(?:,?\s*oauth_signature_method="([^"]+)")?'
        r'(?:,?\s*oauth_timestamp="([^"]+)")?'
        r'(?:,?\s*oauth_nonce="([^"]+)")?'
        r'(?:,?\s*oauth_version="([^"]+)")?'
        r'(?:,?\s*oauth_signature="([^"]+)")?'
    )
    
    # Maximum timestamp difference (5 minutes)
    MAX_TIMESTAMP_DIFF = 300
    
    def __init__(self, strict_mode: bool = False):
        """
        Initialize the validator.
        
        Args:
            strict_mode: If True, perform full signature verification.
                        If False, only validate structure.
        """
        self.strict_mode = strict_mode
        logger.info(f"TBAValidator initialized (strict_mode={strict_mode})")
    
    def validate_request(self, auth_header: str) -> bool:
        """
        Validate an OAuth authorization header.
        
        Args:
            auth_header: The Authorization header value
        
        Returns:
            True if valid, False otherwise
        """
        if not auth_header:
            logger.debug("Missing authorization header")
            return False
        
        # Parse OAuth header
        params = self._parse_oauth_header(auth_header)
        if not params:
            logger.debug("Failed to parse OAuth header")
            return False
        
        # Validate required fields
        required_fields = [
            'realm', 'oauth_consumer_key', 'oauth_token',
            'oauth_signature_method', 'oauth_timestamp',
            'oauth_nonce', 'oauth_version', 'oauth_signature'
        ]
        
        missing_fields = [f for f in required_fields if not params.get(f)]
        if missing_fields:
            logger.debug(f"Missing OAuth fields: {missing_fields}")
            return False
        
        # Validate timestamp (only in strict mode for mock testing)
        if self.strict_mode and not self._validate_timestamp(params['oauth_timestamp']):
            logger.debug("Invalid timestamp")
            return False
        
        # Validate signature method
        if params['oauth_signature_method'] not in ['HMAC-SHA256', 'HMAC-SHA1']:
            logger.debug(f"Invalid signature method: {params['oauth_signature_method']}")
            return False
        
        # Validate version
        if params['oauth_version'] != '1.0':
            logger.debug(f"Invalid OAuth version: {params['oauth_version']}")
            return False
        
        # In strict mode, validate signature (not implemented in MVP)
        if self.strict_mode:
            logger.warning("Strict mode signature verification not implemented in MVP")
            # Would validate signature here in production
        
        logger.debug("OAuth header validated successfully")
        return True
    
    def _parse_oauth_header(self, header: str) -> Optional[Dict[str, str]]:
        """
        Parse OAuth header into components.
        
        Args:
            header: Authorization header value
        
        Returns:
            Dictionary of OAuth parameters or None
        """
        if not header.startswith('OAuth '):
            return None
        
        params = {}
        
        # Extract key-value pairs
        parts = header[6:].split(',')  # Skip 'OAuth '
        
        for part in parts:
            part = part.strip()
            if '=' in part:
                key, value = part.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"')
                params[key] = value
        
        return params
    
    def _validate_timestamp(self, timestamp_str: str) -> bool:
        """
        Validate OAuth timestamp.
        
        Args:
            timestamp_str: Timestamp string from OAuth header
        
        Returns:
            True if valid, False otherwise
        """
        try:
            timestamp = int(timestamp_str)
            current_time = int(time.time())
            diff = abs(current_time - timestamp)
            
            if diff > self.MAX_TIMESTAMP_DIFF:
                logger.debug(f"Timestamp too old/new: {diff}s difference")
                return False
            
            return True
            
        except (ValueError, TypeError):
            return False


# Singleton validator instance
_validator: Optional[TBAValidator] = None


def get_validator(strict_mode: bool = None) -> TBAValidator:
    """
    Get or create the singleton validator instance.
    
    Args:
        strict_mode: If provided, set strict mode. Otherwise use existing.
    
    Returns:
        TBAValidator instance
    """
    global _validator
    if _validator is None or strict_mode is not None:
        _validator = TBAValidator(strict_mode=strict_mode or False)
    return _validator


def require_auth(f):
    """
    Decorator to require authentication for a route.
    
    Usage:
        @app.route('/protected')
        @require_auth
        def protected_route():
            return 'Success'
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        
        validator = get_validator()
        if not validator.validate_request(auth_header):
            logger.warning(f"Authentication failed for {request.method} {request.path}")
            return jsonify({
                'type': 'https://www.netsuite.com/problems/unauthorized',
                'title': 'Unauthorized',
                'status': 401,
                'detail': 'Invalid or missing authentication credentials',
                'o:errorDetails': [{'detail': 'Authentication required'}]
            }), 401
        
        return f(*args, **kwargs)
    
    return decorated_function


def get_mock_credentials() -> Dict[str, str]:
    """
    Get mock credentials for testing.
    
    Returns:
        Dictionary with mock OAuth credentials
    """
    return {
        'account_id': 'TSTDRV123456',
        'consumer_key': 'mock_consumer_key',
        'consumer_secret': 'mock_consumer_secret',
        'token_id': 'mock_token',
        'token_secret': 'mock_token_secret',
        'base_url': 'http://localhost:8080'
    }
