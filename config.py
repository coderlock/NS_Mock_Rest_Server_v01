"""
Configuration management for NetSuite Mock Server.
"""

import os
import logging
from pathlib import Path


class Config:
    """Base configuration class."""
    
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Server settings
    HOST = os.environ.get('NETSUITE_MOCK_HOST', '0.0.0.0')
    PORT = int(os.environ.get('NETSUITE_MOCK_PORT', 8080))
    DEBUG = os.environ.get('NETSUITE_MOCK_DEBUG', 'true').lower() == 'true'
    
    # Authentication settings
    STRICT_AUTH = os.environ.get('STRICT_AUTH', 'false').lower() == 'true'
    
    # Database settings
    BASE_DIR = Path(__file__).parent
    DATABASE_PATH = os.environ.get(
        'DATABASE_PATH', 
        str(BASE_DIR / 'data' / 'mock.db')
    )
    SEED_DATA_DIR = os.environ.get(
        'SEED_DATA_DIR', 
        str(BASE_DIR / 'data' / 'seed')
    )
    SCHEMA_PATH = os.environ.get(
        'SCHEMA_PATH',
        str(BASE_DIR / 'data' / 'schema.sql')
    )
    
    # Reset database on startup (useful for testing)
    RESET_DB_ON_STARTUP = os.environ.get('RESET_DB_ON_STARTUP', 'false').lower() == 'true'
    
    # Logging settings
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    STRICT_AUTH = False
    LOG_LEVEL = 'DEBUG'


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    DEBUG = True
    STRICT_AUTH = False
    DATABASE_PATH = ':memory:'  # Use in-memory database for tests
    RESET_DB_ON_STARTUP = True
    LOG_LEVEL = 'WARNING'


class ProductionConfig(Config):
    """Production-like configuration."""
    DEBUG = False
    STRICT_AUTH = True
    LOG_LEVEL = 'INFO'


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(config_name: str = None) -> Config:
    """Get configuration class by name."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    return config_by_name.get(config_name, DevelopmentConfig)


def setup_logging(config: Config) -> None:
    """Configure application logging."""
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Reduce noise from some libraries
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
