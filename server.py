"""
NetSuite Mock Server - Main Application

A mock server that simulates the NetSuite REST API for testing
AI agent integrations without requiring a live NetSuite environment.
"""

import logging
from flask import Flask, jsonify
from flask_cors import CORS

from config import get_config, Config, setup_logging


logger = logging.getLogger(__name__)


def create_app(config_class: Config = None) -> Flask:
    """
    Application factory function.
    
    Args:
        config_class: Configuration class to use.
    
    Returns:
        Configured Flask application instance.
    """
    app = Flask(__name__)
    
    # Load configuration
    if config_class is None:
        config_class = get_config()
    app.config.from_object(config_class)
    
    # Setup logging
    setup_logging(config_class)
    logger.info("NetSuite Mock Server initializing...")
    
    # Enable CORS
    CORS(app)
    logger.info("CORS enabled")
    
    # Initialize database
    from data.store import init_db, get_store
    init_db(
        db_path=app.config.get('DATABASE_PATH'),
        schema_path=app.config.get('SCHEMA_PATH'),
        seed_dir=app.config.get('SEED_DATA_DIR'),
        reset=app.config.get('RESET_DB_ON_STARTUP', False)
    )
    logger.info("Database initialized")
    
    # Initialize authentication
    from auth import get_validator
    get_validator(strict_mode=app.config.get('STRICT_AUTH', False))
    logger.info("Authentication validator initialized")
    
    # Register blueprints
    from api import record_bp
    from api.suiteql_api import suiteql_bp
    app.register_blueprint(record_bp, url_prefix='/services/rest/record/v1')
    app.register_blueprint(suiteql_bp, url_prefix='/services/rest/query/v1')
    logger.info("API blueprints registered")
    
    # Health check endpoint
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint."""
        store = get_store()
        return jsonify({
            'status': 'healthy',
            'mock': True,
            'version': '2.0.0',
            'phase': 2,
            'storage': 'sqlite',
            'recordTypes': store.get_record_types(),
            'features': ['record-api', 'suiteql', 'advanced-filtering', 'saved-searches']
        })
    
    # Mock credentials endpoint
    @app.route('/mock/credentials', methods=['GET'])
    def mock_credentials():
        """Get mock credentials for agent configuration."""
        from auth import get_mock_credentials
        credentials = get_mock_credentials()
        return jsonify({
            'credentials': credentials,
            'usage': {
                'description': 'Use these credentials to configure your NetSuite client',
                'environment_variables': {
                    'NETSUITE_ACCOUNT_ID': credentials['account_id'],
                    'NETSUITE_CONSUMER_KEY': credentials['consumer_key'],
                    'NETSUITE_CONSUMER_SECRET': credentials['consumer_secret'],
                    'NETSUITE_TOKEN_ID': credentials['token_id'],
                    'NETSUITE_TOKEN_SECRET': credentials['token_secret'],
                    'NETSUITE_BASE_URL': credentials['base_url']
                }
            }
        })
    
    # Database reset endpoint (development only)
    if app.config.get('DEBUG'):
        @app.route('/mock/reset', methods=['POST'])
        def reset_database():
            """Reset database to seed data state."""
            logger.info("Resetting database to seed data")
            init_db(
                db_path=app.config.get('DATABASE_PATH'),
                schema_path=app.config.get('SCHEMA_PATH'),
                seed_dir=app.config.get('SEED_DATA_DIR'),
                reset=True
            )
            return jsonify({'status': 'reset', 'message': 'Database reset to seed data'})
    
    # Register error handlers
    register_error_handlers(app)
    logger.info("Error handlers registered")
    
    logger.info("NetSuite Mock Server initialization complete")
    return app


def register_error_handlers(app: Flask) -> None:
    """Register error handlers that return NetSuite-formatted errors."""
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            'type': 'https://www.netsuite.com/problems/invalid-request',
            'title': 'Invalid Request',
            'status': 400,
            'detail': str(error.description) if hasattr(error, 'description') else 'Bad request',
            'o:errorDetails': [{'detail': str(error.description) if hasattr(error, 'description') else 'Bad request'}]
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            'type': 'https://www.netsuite.com/problems/unauthorized',
            'title': 'Unauthorized',
            'status': 401,
            'detail': 'Invalid or missing authentication credentials',
            'o:errorDetails': [{'detail': str(error.description) if hasattr(error, 'description') else 'Unauthorized'}]
        }), 401
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'type': 'https://www.netsuite.com/problems/not-found',
            'title': 'Not Found',
            'status': 404,
            'detail': 'The requested resource was not found',
            'o:errorDetails': [{'detail': 'Resource not found'}]
        }), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            'type': 'https://www.netsuite.com/problems/method-not-allowed',
            'title': 'Method Not Allowed',
            'status': 405,
            'detail': 'The requested method is not allowed',
            'o:errorDetails': [{'detail': 'Method not allowed'}]
        }), 405
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({
            'type': 'https://www.netsuite.com/problems/internal-error',
            'title': 'Internal Server Error',
            'status': 500,
            'detail': 'An unexpected error occurred',
            'o:errorDetails': [{'detail': 'Internal server error'}]
        }), 500


def print_startup_banner(config: Config) -> None:
    """Print startup information banner."""
    from auth import get_mock_credentials
    
    creds = get_mock_credentials()
    
    print("\n" + "=" * 60)
    print("NetSuite Mock Server - Phase 1 (SQLite)")
    print("=" * 60)
    print(f"\nServer: http://{config.HOST}:{config.PORT}")
    print(f"Database: {config.DATABASE_PATH}")
    print(f"Debug Mode: {config.DEBUG}")
    print(f"\nEndpoints:")
    print(f"  GET  /health              - Health check")
    print(f"  GET  /mock/credentials    - Get mock credentials")
    if config.DEBUG:
        print(f"  POST /mock/reset          - Reset database (debug only)")
    print(f"  *    /services/rest/record/v1/{{type}}[/{{id}}]")
    print(f"\nMock Credentials:")
    print(f"  Account:  {creds['account_id']}")
    print(f"  Consumer: {creds['consumer_key'][:20]}...")
    print(f"  Token:    {creds['token_id'][:20]}...")
    print("\n" + "=" * 60 + "\n")


if __name__ == '__main__':
    config = get_config()
    app = create_app(config)
    print_startup_banner(config)
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
