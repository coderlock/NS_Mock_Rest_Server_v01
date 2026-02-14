NetSuite Mock Server - Build Plan (Revised for SQLite)
Document Information
Field	Value
Project Name	NetSuite Mock Server
Phase	1
Version	2.0 (SQLite Revision)
Status	Draft
Author	AI Assistant
Created	2024
Related Document	NetSuite Mock Server - Design Document v1.0
Table of Contents

    Executive Summary
    Build Overview
    Prerequisites
    Sprint Plan
    Detailed Task Breakdown
    Testing Milestones
    Deliverables Checklist
    Risk Management
    Appendices

1. Executive Summary
1.1 Purpose

This document provides a detailed, step-by-step build plan for Phase 1 of the NetSuite Mock Server using SQLite for data storage. SQLite provides built-in query capabilities that simplify relationship handling and prepare for SuiteQL support in Phase 2.
1.2 Key Change from Original Plan
Aspect	Original (JSON)	Revised (SQLite)
Runtime Storage	In-memory dicts from JSON	SQLite database
Seed Data	JSON files (runtime)	JSON files → SQLite (startup)
Querying	Manual Python filtering	SQL queries
Relationships	Manual resolution	SQL JOINs
Phase 2 Prep	Build SQL parser	Pass-through to SQLite
1.3 Phase 1 Scope
In Scope	Out of Scope (Phase 2)
REST Record API	SuiteQL query endpoint
OAuth structure validation	Full signature verification
8 core record types	Additional record types
CRUD operations	Saved searches
SQLite storage	Custom fields
Relationship JOINs	File attachments
JSON seed data import	-
1.4 Estimated Timeline
Sprint	Duration	Focus
Sprint 1	2-3 days	Project setup, basic server, health check
Sprint 2	3-4 days	Authentication middleware
Sprint 3	4-5 days	SQLite data layer and schema
Sprint 4	4-5 days	Record API endpoints
Sprint 5	2-3 days	Integration testing and documentation

Total Estimated Duration: 15-20 days
2. Build Overview
2.1 Architecture with SQLite

text

┌────────────────────────────────────────────────────────────────────┐
│                          Flask Application                          │
├────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐          │
│  │   Routes    │     │    Auth     │     │   Error     │          │
│  │ (Blueprints)│     │ Middleware  │     │  Handlers   │          │
│  └──────┬──────┘     └─────────────┘     └─────────────┘          │
│         │                                                          │
│         ▼                                                          │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │                     Record API                           │      │
│  │  GET/POST/PATCH/DELETE /services/rest/record/v1/{type}  │      │
│  └──────────────────────────┬──────────────────────────────┘      │
│                             │                                      │
│                             ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │                      DataStore                           │      │
│  │                                                          │      │
│  │   ┌─────────────┐    ┌─────────────┐    ┌────────────┐ │      │
│  │   │    CRUD     │    │  Formatting │    │   Seed     │ │      │
│  │   │  Operations │    │   (JSON)    │    │   Loader   │ │      │
│  │   └──────┬──────┘    └─────────────┘    └─────┬──────┘ │      │
│  │          │                                     │        │      │
│  └──────────┼─────────────────────────────────────┼────────┘      │
│             │                                     │                │
│             ▼                                     ▼                │
│  ┌─────────────────────────────────────────────────────────┐      │
│  │                     SQLite Database                      │      │
│  │                                                          │      │
│  │   ┌───────────┐  ┌───────────┐  ┌───────────┐          │      │
│  │   │ subsidiary│  │ customer  │  │salesOrder │  ...     │      │
│  │   └───────────┘  └───────────┘  └───────────┘          │      │
│  │                                                          │      │
│  │   ┌───────────┐  ┌───────────┐  ┌───────────┐          │      │
│  │   │  vendor   │  │   item    │  │salesOrder │          │      │
│  │   │           │  │           │  │   Line    │          │      │
│  │   └───────────┘  └───────────┘  └───────────┘          │      │
│  │                                                          │      │
│  └─────────────────────────────────────────────────────────┘      │
│                                                                     │
└────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────┐
                    │    data/seed/*.json     │
                    │   (Human-editable)      │
                    └─────────────────────────┘

2.2 Project Structure

text

netsuite-mock/
│
├── server.py                 # Application entry point
├── config.py                 # Configuration management
├── requirements.txt          # Python dependencies
├── .gitignore
├── README.md
│
├── auth/
│   ├── __init__.py
│   └── tba_validator.py      # OAuth validation
│
├── api/
│   ├── __init__.py
│   └── record_api.py         # REST endpoints
│
├── data/
│   ├── __init__.py
│   ├── store.py              # SQLite operations
│   ├── schema.sql            # Table definitions
│   ├── seed_loader.py        # JSON to SQLite import
│   └── seed/
│       ├── subsidiary.json
│       ├── employee.json
│       ├── customer.json
│       ├── vendor.json
│       ├── item.json
│       ├── salesOrder.json
│       ├── invoice.json
│       └── purchaseOrder.json
│
├── examples/
│   ├── agent_config.py
│   └── simple_agent.py
│
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_server.py
    ├── test_auth.py
    ├── test_data.py
    ├── test_records.py
    ├── test_compatibility.py
    └── test_integration.py

2.3 Data Flow

text

                    Startup
                       │
                       ▼
┌─────────────────────────────────────────┐
│         Load JSON Seed Files            │
│                                         │
│  subsidiary.json ──┐                    │
│  customer.json ────┼──► Parse JSON      │
│  salesOrder.json ──┘                    │
└────────────────────────┬────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────┐
│         Initialize SQLite               │
│                                         │
│  1. Create tables (schema.sql)          │
│  2. Insert seed data                    │
│  3. Store in data/mock.db               │
└────────────────────────┬────────────────┘
                         │
                         ▼
                    Runtime
                       │
                       ▼
┌─────────────────────────────────────────┐
│         API Request                     │
│                                         │
│  GET /customer/100                      │
│         │                               │
│         ▼                               │
│  SQL: SELECT c.*, s.name                │
│        FROM customer c                  │
│        JOIN subsidiary s ON ...         │
│        WHERE c.id = 100                 │
│         │                               │
│         ▼                               │
│  Format as NetSuite JSON                │
│         │                               │
│         ▼                               │
│  Return Response                        │
└─────────────────────────────────────────┘

3. Prerequisites
3.1 Development Environment
Requirement	Version	Verification Command
Python	3.8+	python --version
pip	20.0+	pip --version
Git	2.0+	git --version
SQLite	3.x (bundled with Python)	python -c "import sqlite3; print(sqlite3.sqlite_version)"
3.2 Python Packages

text

Flask>=2.0.0
flask-cors>=3.0.10
pytest>=7.0.0
pytest-cov>=4.0.0
requests>=2.28.0
python-dotenv>=1.0.0

Note: SQLite is included in Python's standard library - no additional installation needed.
4. Sprint Plan
4.1 Sprint 1: Project Foundation (Unchanged)

Duration: 2-3 days

Goal: Establish project structure with a running Flask server.

Tasks:
ID	Task	Hours
1.1	Create project directory structure	0.5
1.2	Initialize Git repository	0.25
1.3	Create virtual environment	0.25
1.4	Create requirements.txt	0.25
1.5	Implement config.py	1
1.6	Implement basic server.py	2
1.7	Add health check endpoint	0.5
1.8	Set up pytest structure	1
1.9	Write initial tests	1.5
1.10	Create README.md	1

Sprint 1 Total: ~8.25 hours
4.2 Sprint 2: Authentication Layer (Unchanged)

Duration: 3-4 days

Goal: Implement OAuth header validation.

Tasks:
ID	Task	Hours
2.1	Create auth/ directory and init.py	0.25
2.2	Implement TBAValidator class	4
2.3	Implement OAuth header parser	2
2.4	Implement timestamp validation	1
2.5	Create authentication middleware	2
2.6	Add mock credentials endpoint	1
2.7	Implement 401 error responses	1
2.8	Write authentication tests	3
2.9	Test with OAuth library simulation	2

Sprint 2 Total: ~16.25 hours
4.3 Sprint 3: SQLite Data Layer (Revised)

Duration: 4-5 days

Goal: Implement SQLite-based data storage with seed data loading.

Tasks:
ID	Task	Hours
3.1	Create data/ directory structure	0.5
3.2	Design and create schema.sql	3
3.3	Implement DataStore class skeleton	2
3.4	Implement database initialization	2
3.5	Implement seed_loader.py	3
3.6	Implement get() method with JOINs	2
3.7	Implement query() method	2
3.8	Implement create() method	2
3.9	Implement update() method	1.5
3.10	Implement delete() method	1
3.11	Implement sublist queries	2
3.12	Implement response formatting	3
3.13	Create JSON seed data files	3
3.14	Write data layer tests	4

Sprint 3 Total: ~31 hours

Key Deliverables:

    data/schema.sql - Complete table definitions
    data/store.py - SQLite-based DataStore
    data/seed_loader.py - JSON to SQLite importer
    data/seed/*.json - Seed data files

4.4 Sprint 4: Record API (Unchanged scope)

Duration: 4-5 days

Goal: Implement all REST API endpoints.

Tasks:
ID	Task	Hours
4.1	Create api/ directory and init.py	0.25
4.2	Create record_api.py blueprint	1
4.3	Implement GET /{type} (list)	2
4.4	Implement GET /{type}/{id}	2
4.5	Implement POST /{type}	2
4.6	Implement PATCH /{type}/{id}	2
4.7	Implement DELETE /{type}/{id}	1.5
4.8	Implement GET /{type}/{id}/{sublist}	2
4.9	Implement error handlers	2
4.10	Ensure NetSuite response format	2
4.11	Register blueprint in server.py	0.5
4.12	Write API endpoint tests	5
4.13	Write compatibility tests	3

Sprint 4 Total: ~25.25 hours
4.5 Sprint 5: Integration and Documentation (Unchanged)

Duration: 2-3 days

Goal: Verify end-to-end functionality and complete documentation.

Tasks:
ID	Task	Hours
5.1	Write end-to-end integration tests	4
5.2	Test with agent simulation	4
5.3	Fix compatibility issues	4
5.4	Update README	2
5.5	Document environment variables	1
5.6	Create example agent configuration	1
5.7	Final code review and cleanup	2
5.8	Create troubleshooting guide	1

Sprint 5 Total: ~19 hours
5. Detailed Task Breakdown
5.1 Sprint 1 Tasks

(Sprint 1 tasks remain the same as the original build plan)
Task 1.1: Create Project Directory Structure

bash

mkdir -p netsuite-mock/{auth,api,data/seed,tests,examples}
touch netsuite-mock/{__init__.py,server.py,config.py,requirements.txt}
touch netsuite-mock/auth/__init__.py
touch netsuite-mock/api/__init__.py
touch netsuite-mock/data/__init__.py
touch netsuite-mock/tests/{__init__.py,conftest.py}

Task 1.4: Create requirements.txt

File: requirements.txt

text

# Web Framework
Flask>=2.0.0
flask-cors>=3.0.10

# Testing
pytest>=7.0.0
pytest-cov>=4.0.0
requests>=2.28.0

# Development
python-dotenv>=1.0.0

# Note: sqlite3 is included in Python standard library

Task 1.5: Implement config.py

File: config.py

python

"""
Configuration management for NetSuite Mock Server.
"""

import os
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


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    STRICT_AUTH = False


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    DEBUG = True
    STRICT_AUTH = False
    DATABASE_PATH = ':memory:'  # Use in-memory database for tests
    RESET_DB_ON_STARTUP = True


class ProductionConfig(Config):
    """Production-like configuration."""
    DEBUG = False
    STRICT_AUTH = True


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

Task 1.6: Implement server.py

File: server.py

python

"""
NetSuite Mock Server - Main Application

A mock server that simulates the NetSuite REST API for testing
AI agent integrations without requiring a live NetSuite environment.
"""

from flask import Flask, jsonify
from flask_cors import CORS

from config import get_config, Config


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
    
    # Enable CORS
    CORS(app)
    
    # Initialize database
    from data.store import init_db, get_store
    init_db(
        db_path=app.config.get('DATABASE_PATH'),
        schema_path=app.config.get('SCHEMA_PATH'),
        seed_dir=app.config.get('SEED_DATA_DIR'),
        reset=app.config.get('RESET_DB_ON_STARTUP', False)
    )
    
    # Initialize authentication
    from auth import get_validator
    get_validator(strict_mode=app.config.get('STRICT_AUTH', False))
    
    # Register blueprints
    from api import record_bp
    app.register_blueprint(record_bp, url_prefix='/services/rest/record/v1')
    
    # Health check endpoint
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint."""
        store = get_store()
        return jsonify({
            'status': 'healthy',
            'mock': True,
            'version': '1.0.0',
            'phase': 1,
            'storage': 'sqlite',
            'recordTypes': store.get_record_types()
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
            init_db(
                db_path=app.config.get('DATABASE_PATH'),
                schema_path=app.config.get('SCHEMA_PATH'),
                seed_dir=app.config.get('SEED_DATA_DIR'),
                reset=True
            )
            return jsonify({'status': 'reset', 'message': 'Database reset to seed data'})
    
    # Register error handlers
    register_error_handlers(app)
    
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
    print(f"\nEndpoints:")
    print(f"  GET  /health              - Health check")
    print(f"  GET  /mock/credentials    - Get mock credentials")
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

5.2 Sprint 2 Tasks

(Sprint 2 tasks remain the same as the original build plan - see original document for auth/tba_validator.py)
5.3 Sprint 3 Tasks (SQLite Implementation)
Task 3.2: Create schema.sql

File: data/schema.sql

sql

-- NetSuite Mock Server Database Schema
-- Version: 1.0
-- 
-- This schema mirrors NetSuite's record structure for testing purposes.
-- Tables use INTEGER PRIMARY KEY for auto-increment behavior.

-- ============================================================
-- SUBSIDIARY
-- ============================================================
CREATE TABLE IF NOT EXISTS subsidiary (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    country TEXT,
    
    FOREIGN KEY (parent_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_subsidiary_parent ON subsidiary(parent_id);

-- ============================================================
-- EMPLOYEE
-- ============================================================
CREATE TABLE IF NOT EXISTS employee (
    id INTEGER PRIMARY KEY,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    title TEXT,
    subsidiary_id INTEGER,
    supervisor_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (supervisor_id) REFERENCES employee(id)
);

CREATE INDEX IF NOT EXISTS idx_employee_subsidiary ON employee(subsidiary_id);

-- ============================================================
-- CUSTOMER
-- ============================================================
CREATE TABLE IF NOT EXISTS customer (
    id INTEGER PRIMARY KEY,
    companyname TEXT,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    subsidiary_id INTEGER,
    salesrep_id INTEGER,
    parent_id INTEGER,
    isperson INTEGER DEFAULT 0,
    status_id TEXT,
    status_refname TEXT,
    balance REAL DEFAULT 0,
    creditlimit REAL DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (salesrep_id) REFERENCES employee(id),
    FOREIGN KEY (parent_id) REFERENCES customer(id)
);

CREATE INDEX IF NOT EXISTS idx_customer_subsidiary ON customer(subsidiary_id);
CREATE INDEX IF NOT EXISTS idx_customer_salesrep ON customer(salesrep_id);

-- ============================================================
-- VENDOR
-- ============================================================
CREATE TABLE IF NOT EXISTS vendor (
    id INTEGER PRIMARY KEY,
    companyname TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    subsidiary_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    balance REAL DEFAULT 0,
    creditlimit REAL DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_vendor_subsidiary ON vendor(subsidiary_id);

-- ============================================================
-- ITEM
-- ============================================================
CREATE TABLE IF NOT EXISTS item (
    id INTEGER PRIMARY KEY,
    itemid TEXT NOT NULL UNIQUE,
    displayname TEXT,
    description TEXT,
    baseprice REAL DEFAULT 0,
    cost REAL DEFAULT 0,
    itemtype TEXT,
    isinactive INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_item_itemid ON item(itemid);

-- ============================================================
-- SALES ORDER
-- ============================================================
CREATE TABLE IF NOT EXISTS salesorder (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    total REAL DEFAULT 0,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_salesorder_entity ON salesorder(entity_id);
CREATE INDEX IF NOT EXISTS idx_salesorder_tranid ON salesorder(tranid);

-- ============================================================
-- SALES ORDER LINE
-- ============================================================
CREATE TABLE IF NOT EXISTS salesorderline (
    id INTEGER PRIMARY KEY,
    salesorder_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (salesorder_id) REFERENCES salesorder(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(salesorder_id, line)
);

CREATE INDEX IF NOT EXISTS idx_salesorderline_order ON salesorderline(salesorder_id);

-- ============================================================
-- INVOICE
-- ============================================================
CREATE TABLE IF NOT EXISTS invoice (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    duedate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    total REAL DEFAULT 0,
    amountremaining REAL DEFAULT 0,
    createdfrom_id INTEGER,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (createdfrom_id) REFERENCES salesorder(id)
);

CREATE INDEX IF NOT EXISTS idx_invoice_entity ON invoice(entity_id);
CREATE INDEX IF NOT EXISTS idx_invoice_createdfrom ON invoice(createdfrom_id);

-- ============================================================
-- INVOICE LINE
-- ============================================================
CREATE TABLE IF NOT EXISTS invoiceline (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(invoice_id, line)
);

CREATE INDEX IF NOT EXISTS idx_invoiceline_invoice ON invoiceline(invoice_id);

-- ============================================================
-- PURCHASE ORDER
-- ============================================================
CREATE TABLE IF NOT EXISTS purchaseorder (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    total REAL DEFAULT 0,
    
    FOREIGN KEY (entity_id) REFERENCES vendor(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_purchaseorder_entity ON purchaseorder(entity_id);

-- ============================================================
-- PURCHASE ORDER LINE
-- ============================================================
CREATE TABLE IF NOT EXISTS purchaseorderline (
    id INTEGER PRIMARY KEY,
    purchaseorder_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (purchaseorder_id) REFERENCES purchaseorder(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(purchaseorder_id, line)
);

CREATE INDEX IF NOT EXISTS idx_purchaseorderline_order ON purchaseorderline(purchaseorder_id);

Task 3.5: Implement seed_loader.py

File: data/seed_loader.py

python

"""
Seed data loader for NetSuite Mock Server.

Loads JSON seed files and imports them into SQLite database.
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional


class SeedLoader:
    """
    Loads seed data from JSON files into SQLite database.
    
    Handles the transformation from NetSuite's nested JSON format
    to flat relational tables.
    """
    
    # Order matters - load dependencies first
    LOAD_ORDER = [
        'subsidiary',
        'employee',
        'customer',
        'vendor',
        'item',
        'salesOrder',
        'invoice',
        'purchaseOrder'
    ]
    
    def __init__(self, conn: sqlite3.Connection, seed_dir: str):
        """
        Initialize the seed loader.
        
        Args:
            conn: SQLite database connection
            seed_dir: Path to directory containing seed JSON files
        """
        self.conn = conn
        self.seed_dir = Path(seed_dir)
    
    def load_all(self) -> Dict[str, int]:
        """
        Load all seed data files.
        
        Returns:
            Dictionary mapping record type to count loaded
        """
        results = {}
        
        for record_type in self.LOAD_ORDER:
            count = self.load_record_type(record_type)
            results[record_type] = count
        
        return results
    
    def load_record_type(self, record_type: str) -> int:
        """
        Load a single record type from its JSON file.
        
        Args:
            record_type: Type of record to load
        
        Returns:
            Number of records loaded
        """
        # Map camelCase to file name
        file_name = self._get_file_name(record_type)
        file_path = self.seed_dir / file_name
        
        if not file_path.exists():
            return 0
        
        with open(file_path, 'r') as f:
            records = json.load(f)
        
        if not isinstance(records, list):
            return 0
        
        count = 0
        for record in records:
            try:
                self._insert_record(record_type, record)
                count += 1
            except sqlite3.Error as e:
                print(f"Warning: Could not insert {record_type} {record.get('id')}: {e}")
        
        self.conn.commit()
        return count
    
    def _get_file_name(self, record_type: str) -> str:
        """Get the JSON file name for a record type."""
        # Handle camelCase to filename mapping
        mapping = {
            'salesOrder': 'salesOrder.json',
            'purchaseOrder': 'purchaseOrder.json'
        }
        return mapping.get(record_type, f'{record_type}.json')
    
    def _insert_record(self, record_type: str, record: Dict) -> None:
        """
        Insert a single record into the appropriate table(s).
        
        Args:
            record_type: Type of record
            record: Record data from JSON
        """
        if record_type == 'subsidiary':
            self._insert_subsidiary(record)
        elif record_type == 'employee':
            self._insert_employee(record)
        elif record_type == 'customer':
            self._insert_customer(record)
        elif record_type == 'vendor':
            self._insert_vendor(record)
        elif record_type == 'item':
            self._insert_item(record)
        elif record_type == 'salesOrder':
            self._insert_sales_order(record)
        elif record_type == 'invoice':
            self._insert_invoice(record)
        elif record_type == 'purchaseOrder':
            self._insert_purchase_order(record)
    
    def _insert_subsidiary(self, record: Dict) -> None:
        """Insert a subsidiary record."""
        self.conn.execute('''
            INSERT INTO subsidiary (id, name, parent_id, isinactive, country)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('name'),
            self._get_ref_id(record.get('parent')),
            1 if record.get('isinactive') else 0,
            record.get('country')
        ))
    
    def _insert_employee(self, record: Dict) -> None:
        """Insert an employee record."""
        self.conn.execute('''
            INSERT INTO employee (id, firstname, lastname, email, phone, title,
                                  subsidiary_id, supervisor_id, isinactive)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('firstname'),
            record.get('lastname'),
            record.get('email'),
            record.get('phone'),
            record.get('title'),
            self._get_ref_id(record.get('subsidiary')),
            self._get_ref_id(record.get('supervisor')),
            1 if record.get('isinactive') else 0
        ))
    
    def _insert_customer(self, record: Dict) -> None:
        """Insert a customer record."""
        status = record.get('status', {})
        
        self.conn.execute('''
            INSERT INTO customer (id, companyname, firstname, lastname, email, phone,
                                  subsidiary_id, salesrep_id, parent_id, isperson,
                                  status_id, status_refname, balance, creditlimit)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('companyName'),
            record.get('firstName'),
            record.get('lastName'),
            record.get('email'),
            record.get('phone'),
            self._get_ref_id(record.get('subsidiary')),
            self._get_ref_id(record.get('salesRep')),
            self._get_ref_id(record.get('parent')),
            1 if record.get('isPerson') else 0,
            status.get('id'),
            status.get('refName'),
            record.get('balance', 0),
            record.get('creditLimit', 0)
        ))
    
    def _insert_vendor(self, record: Dict) -> None:
        """Insert a vendor record."""
        self.conn.execute('''
            INSERT INTO vendor (id, companyname, email, phone, subsidiary_id,
                               isinactive, balance, creditlimit)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('companyName'),
            record.get('email'),
            record.get('phone'),
            self._get_ref_id(record.get('subsidiary')),
            1 if record.get('isinactive') else 0,
            record.get('balance', 0),
            record.get('creditLimit', 0)
        ))
    
    def _insert_item(self, record: Dict) -> None:
        """Insert an item record."""
        self.conn.execute('''
            INSERT INTO item (id, itemid, displayname, description, baseprice,
                             cost, itemtype, isinactive)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('itemId'),
            record.get('displayName'),
            record.get('description'),
            record.get('basePrice', 0),
            record.get('cost', 0),
            record.get('itemType'),
            1 if record.get('isinactive') else 0
        ))
    
    def _insert_sales_order(self, record: Dict) -> None:
        """Insert a sales order with line items."""
        status = record.get('status', {})
        
        # Insert header
        self.conn.execute('''
            INSERT INTO salesorder (id, tranid, entity_id, subsidiary_id, trandate,
                                    status_id, status_refname, memo, total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('tranDate'),
            status.get('id'),
            status.get('refName'),
            record.get('memo'),
            record.get('total', 0)
        ))
        
        # Insert line items
        self._insert_lines('salesorderline', 'salesorder_id', record['id'],
                          record.get('item', {}).get('items', []))
    
    def _insert_invoice(self, record: Dict) -> None:
        """Insert an invoice with line items."""
        status = record.get('status', {})
        
        # Insert header
        self.conn.execute('''
            INSERT INTO invoice (id, tranid, entity_id, subsidiary_id, trandate,
                                duedate, status_id, status_refname, memo, total,
                                amountremaining, createdfrom_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('tranDate'),
            record.get('dueDate'),
            status.get('id'),
            status.get('refName'),
            record.get('memo'),
            record.get('total', 0),
            record.get('amountRemaining', 0),
            self._get_ref_id(record.get('createdFrom'))
        ))
        
        # Insert line items
        self._insert_lines('invoiceline', 'invoice_id', record['id'],
                          record.get('item', {}).get('items', []))
    
    def _insert_purchase_order(self, record: Dict) -> None:
        """Insert a purchase order with line items."""
        status = record.get('status', {})
        
        # Insert header
        self.conn.execute('''
            INSERT INTO purchaseorder (id, tranid, entity_id, subsidiary_id, trandate,
                                       status_id, status_refname, memo, total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('tranDate'),
            status.get('id'),
            status.get('refName'),
            record.get('memo'),
            record.get('total', 0)
        ))
        
        # Insert line items
        self._insert_lines('purchaseorderline', 'purchaseorder_id', record['id'],
                          record.get('item', {}).get('items', []))
    
    def _insert_lines(self, table: str, fk_column: str, parent_id: str,
                      lines: List[Dict]) -> None:
        """Insert line items for a transaction."""
        for line in lines:
            self.conn.execute(f'''
                INSERT INTO {table} ({fk_column}, line, item_id, quantity,
                                     rate, amount, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                parent_id,
                line.get('line'),
                self._get_ref_id(line.get('item')),
                line.get('quantity', 0),
                line.get('rate', 0),
                line.get('amount', 0),
                line.get('description')
            ))
    
    def _get_ref_id(self, ref: Any) -> Optional[str]:
        """Extract ID from a reference field."""
        if ref is None:
            return None
        if isinstance(ref, dict):
            return ref.get('id')
        return ref

Task 3.3-3.12: Implement DataStore Class

File: data/store.py

python

"""
SQLite-based data store for NetSuite Mock Server.

Provides CRUD operations with automatic relationship resolution
using SQL JOINs.
"""

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any

from data.seed_loader import SeedLoader


# Module-level database path
_db_path: str = ':memory:'


def init_db(db_path: str, schema_path: str, seed_dir: str, reset: bool = False) -> None:
    """
    Initialize the database.
    
    Args:
        db_path: Path to SQLite database file (or ':memory:')
        schema_path: Path to schema.sql file
        seed_dir: Path to seed data directory
        reset: If True, drop and recreate all tables
    """
    global _db_path
    _db_path = db_path
    
    # Create directory if needed
    if db_path != ':memory:':
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        if reset and Path(db_path).exists():
            Path(db_path).unlink()
    
    conn = sqlite3.connect(db_path)
    
    # Load and execute schema
    schema_file = Path(schema_path)
    if schema_file.exists():
        with open(schema_file, 'r') as f:
            conn.executescript(f.read())
    
    # Check if data needs to be seeded
    cursor = conn.execute("SELECT COUNT(*) FROM subsidiary")
    count = cursor.fetchone()[0]
    
    if count == 0:
        loader = SeedLoader(conn, seed_dir)
        results = loader.load_all()
        print(f"Loaded seed data: {results}")
    
    conn.commit()
    conn.close()


def get_connection() -> sqlite3.Connection:
    """Get a database connection."""
    conn = sqlite3.connect(_db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


class DataStore:
    """
    SQLite-based data store with NetSuite-compatible operations.
    
    Handles CRUD operations and formats responses to match
    NetSuite's REST API structure.
    """
    
    # Record type to table name mapping
    TABLE_NAMES = {
        'subsidiary': 'subsidiary',
        'employee': 'employee',
        'customer': 'customer',
        'vendor': 'vendor',
        'item': 'item',
        'salesOrder': 'salesorder',
        'salesorder': 'salesorder',
        'invoice': 'invoice',
        'purchaseOrder': 'purchaseorder',
        'purchaseorder': 'purchaseorder'
    }
    
    # Line item table mapping
    LINE_TABLES = {
        'salesorder': 'salesorderline',
        'invoice': 'invoiceline',
        'purchaseorder': 'purchaseorderline'
    }
    
    # Foreign key column for line tables
    LINE_FK = {
        'salesorderline': 'salesorder_id',
        'invoiceline': 'invoice_id',
        'purchaseorderline': 'purchaseorder_id'
    }
    
    def __init__(self):
        """Initialize the data store."""
        pass
    
    def _get_table_name(self, record_type: str) -> str:
        """Get the table name for a record type."""
        return self.TABLE_NAMES.get(record_type, record_type.lower())
    
    def _normalize_record_type(self, record_type: str) -> str:
        """Normalize record type to standard form."""
        mapping = {
            'salesorder': 'salesOrder',
            'purchaseorder': 'purchaseOrder'
        }
        return mapping.get(record_type.lower(), record_type)
    
    # =========================================================
    # READ OPERATIONS
    # =========================================================
    
    def get(self, record_type: str, record_id: str) -> Optional[Dict]:
        """
        Get a single record by ID.
        
        Args:
            record_type: Type of record
            record_id: Record ID
        
        Returns:
            Formatted record dict or None
        """
        conn = get_connection()
        table = self._get_table_name(record_type)
        normalized_type = self._normalize_record_type(record_type)
        
        try:
            row = self._fetch_record_with_joins(conn, table, record_id)
            
            if row is None:
                return None
            
            record = self._format_record(normalized_type, dict(row))
            
            # Add line items for transaction types
            if table in self.LINE_TABLES:
                record['item'] = {
                    'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{normalized_type}/{record_id}/item'}],
                    'items': self.get_sublist(normalized_type, record_id, 'item')
                }
            
            return record
            
        finally:
            conn.close()
    
    def _fetch_record_with_joins(self, conn: sqlite3.Connection, 
                                  table: str, record_id: str) -> Optional[sqlite3.Row]:
        """Fetch a record with related data via JOINs."""
        
        if table == 'customer':
            cursor = conn.execute('''
                SELECT c.*,
                       s.name as subsidiary_name,
                       e.firstname as salesrep_firstname,
                       e.lastname as salesrep_lastname
                FROM customer c
                LEFT JOIN subsidiary s ON c.subsidiary_id = s.id
                LEFT JOIN employee e ON c.salesrep_id = e.id
                WHERE c.id = ?
            ''', (record_id,))
        
        elif table == 'employee':
            cursor = conn.execute('''
                SELECT e.*,
                       s.name as subsidiary_name,
                       sup.firstname as supervisor_firstname,
                       sup.lastname as supervisor_lastname
                FROM employee e
                LEFT JOIN subsidiary s ON e.subsidiary_id = s.id
                LEFT JOIN employee sup ON e.supervisor_id = sup.id
                WHERE e.id = ?
            ''', (record_id,))
        
        elif table == 'vendor':
            cursor = conn.execute('''
                SELECT v.*,
                       s.name as subsidiary_name
                FROM vendor v
                LEFT JOIN subsidiary s ON v.subsidiary_id = s.id
                WHERE v.id = ?
            ''', (record_id,))
        
        elif table == 'salesorder':
            cursor = conn.execute('''
                SELECT so.*,
                       c.companyname as entity_name,
                       s.name as subsidiary_name
                FROM salesorder so
                LEFT JOIN customer c ON so.entity_id = c.id
                LEFT JOIN subsidiary s ON so.subsidiary_id = s.id
                WHERE so.id = ?
            ''', (record_id,))
        
        elif table == 'invoice':
            cursor = conn.execute('''
                SELECT i.*,
                       c.companyname as entity_name,
                       s.name as subsidiary_name,
                       so.tranid as createdfrom_tranid
                FROM invoice i
                LEFT JOIN customer c ON i.entity_id = c.id
                LEFT JOIN subsidiary s ON i.subsidiary_id = s.id
                LEFT JOIN salesorder so ON i.createdfrom_id = so.id
                WHERE i.id = ?
            ''', (record_id,))
        
        elif table == 'purchaseorder':
            cursor = conn.execute('''
                SELECT po.*,
                       v.companyname as entity_name,
                       s.name as subsidiary_name
                FROM purchaseorder po
                LEFT JOIN vendor v ON po.entity_id = v.id
                LEFT JOIN subsidiary s ON po.subsidiary_id = s.id
                WHERE po.id = ?
            ''', (record_id,))
        
        elif table == 'subsidiary':
            cursor = conn.execute('''
                SELECT s.*,
                       p.name as parent_name
                FROM subsidiary s
                LEFT JOIN subsidiary p ON s.parent_id = p.id
                WHERE s.id = ?
            ''', (record_id,))
        
        else:
            cursor = conn.execute(f'SELECT * FROM {table} WHERE id = ?', (record_id,))
        
        return cursor.fetchone()
    
    def query(self, record_type: str, filters: Dict = None,
              limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Query records with optional filtering.
        
        Args:
            record_type: Type of record
            filters: Field-value filter pairs
            limit: Maximum records to return
            offset: Records to skip
        
        Returns:
            List of formatted records
        """
        conn = get_connection()
        table = self._get_table_name(record_type)
        normalized_type = self._normalize_record_type(record_type)
        
        try:
            # Build query
            sql = f'SELECT id FROM {table}'
            params = []
            
            if filters:
                conditions = []
                for field, value in filters.items():
                    # Map camelCase to snake_case
                    db_field = self._to_snake_case(field)
                    conditions.append(f'{db_field} = ?')
                    params.append(value)
                sql += ' WHERE ' + ' AND '.join(conditions)
            
            sql += ' ORDER BY id'
            sql += f' LIMIT ? OFFSET ?'
            params.extend([limit, offset])
            
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            
            # Fetch full records
            records = []
            for row in rows:
                record = self.get(record_type, str(row['id']))
                if record:
                    records.append(record)
            
            return records
            
        finally:
            conn.close()
    
    def get_sublist(self, record_type: str, record_id: str, 
                    sublist_id: str) -> List[Dict]:
        """
        Get line items for a transaction.
        
        Args:
            record_type: Type of parent record
            record_id: Parent record ID
            sublist_id: Sublist identifier (e.g., 'item')
        
        Returns:
            List of formatted line items
        """
        if sublist_id != 'item':
            return []
        
        conn = get_connection()
        table = self._get_table_name(record_type)
        line_table = self.LINE_TABLES.get(table)
        
        if not line_table:
            conn.close()
            return []
        
        try:
            fk_column = self.LINE_FK[line_table]
            
            cursor = conn.execute(f'''
                SELECT l.*, i.displayname as item_name
                FROM {line_table} l
                LEFT JOIN item i ON l.item_id = i.id
                WHERE l.{fk_column} = ?
                ORDER BY l.line
            ''', (record_id,))
            
            rows = cursor.fetchall()
            
            return [self._format_line_item(dict(row)) for row in rows]
            
        finally:
            conn.close()
    
    def get_record_count(self, record_type: str) -> int:
        """Get total count of records of a type."""
        conn = get_connection()
        table = self._get_table_name(record_type)
        
        try:
            cursor = conn.execute(f'SELECT COUNT(*) as cnt FROM {table}')
            return cursor.fetchone()['cnt']
        finally:
            conn.close()
    
    def get_record_types(self) -> List[str]:
        """Get list of available record types."""
        return ['subsidiary', 'employee', 'customer', 'vendor', 'item',
                'salesOrder', 'invoice', 'purchaseOrder']
    
    # =========================================================
    # WRITE OPERATIONS
    # =========================================================
    
    def create(self, record_type: str, data: Dict) -> Dict:
        """
        Create a new record.
        
        Args:
            record_type: Type of record
            data: Record data
        
        Returns:
            Created record with ID
        """
        conn = get_connection()
        table = self._get_table_name(record_type)
        normalized_type = self._normalize_record_type(record_type)
        
        try:
            # Extract line items before flattening
            line_items = data.pop('item', {}).get('items', []) if 'item' in data else []
            
            # Flatten nested references
            flat_data = self._flatten_for_insert(data)
            
            # Build INSERT statement
            columns = ', '.join(flat_data.keys())
            placeholders = ', '.join(['?' for _ in flat_data])
            
            cursor = conn.execute(
                f'INSERT INTO {table} ({columns}) VALUES ({placeholders})',
                list(flat_data.values())
            )
            
            new_id = cursor.lastrowid
            
            # Insert line items
            if line_items and table in self.LINE_TABLES:
                line_table = self.LINE_TABLES[table]
                fk_column = self.LINE_FK[line_table]
                
                for i, line in enumerate(line_items, 1):
                    line_data = {
                        fk_column: new_id,
                        'line': line.get('line', i),
                        'item_id': self._get_ref_id(line.get('item')),
                        'quantity': line.get('quantity', 0),
                        'rate': line.get('rate', 0),
                        'amount': line.get('amount', 0),
                        'description': line.get('description')
                    }
                    
                    cols = ', '.join(line_data.keys())
                    vals = ', '.join(['?' for _ in line_data])
                    conn.execute(
                        f'INSERT INTO {line_table} ({cols}) VALUES ({vals})',
                        list(line_data.values())
                    )
            
            conn.commit()
            return self.get(record_type, str(new_id))
            
        finally:
            conn.close()
    
    def update(self, record_type: str, record_id: str, data: Dict) -> Optional[Dict]:
        """
        Update an existing record.
        
        Args:
            record_type: Type of record
            record_id: Record ID
            data: Fields to update
        
        Returns:
            Updated record or None if not found
        """
        conn = get_connection()
        table = self._get_table_name(record_type)
        
        try:
            # Check record exists
            cursor = conn.execute(f'SELECT id FROM {table} WHERE id = ?', (record_id,))
            if cursor.fetchone() is None:
                return None
            
            # Flatten and update
            flat_data = self._flatten_for_insert(data)
            
            if not flat_data:
                return self.get(record_type, record_id)
            
            set_clause = ', '.join([f'{k} = ?' for k in flat_data.keys()])
            params = list(flat_data.values()) + [record_id]
            
            conn.execute(f'UPDATE {table} SET {set_clause} WHERE id = ?', params)
            conn.commit()
            
            return self.get(record_type, record_id)
            
        finally:
            conn.close()
    
    def delete(self, record_type: str, record_id: str) -> bool:
        """
        Delete a record.
        
        Args:
            record_type: Type of record
            record_id: Record ID
        
        Returns:
            True if deleted, False if not found
        """
        conn = get_connection()
        table = self._get_table_name(record_type)
        
        try:
            cursor = conn.execute(f'DELETE FROM {table} WHERE id = ?', (record_id,))
            conn.commit()
            return cursor.rowcount > 0
            
        finally:
            conn.close()
    
    # =========================================================
    # FORMATTING HELPERS
    # =========================================================
    
    def _format_record(self, record_type: str, row: Dict) -> Dict:
        """Format a database row as a NetSuite-style record."""
        record = {
            'id': str(row['id']),
            'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{record_type}/{row["id"]}'}]
        }
        
        if record_type == 'subsidiary':
            record.update({
                'name': row.get('name'),
                'isinactive': bool(row.get('isinactive'))
            })
            if row.get('parent_id'):
                record['parent'] = {
                    'id': str(row['parent_id']),
                    'refName': row.get('parent_name', '')
                }
        
        elif record_type == 'employee':
            record.update({
                'firstName': row.get('firstname'),
                'lastName': row.get('lastname'),
                'email': row.get('email'),
                'phone': row.get('phonepython

'),
                'title': row.get('title'),
                'isinactive': bool(row.get('isinactive'))
            })
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
            if row.get('supervisor_id'):
                supervisor_name = f"{row.get('supervisor_firstname', '')} {row.get('supervisor_lastname', '')}".strip()
                record['supervisor'] = {
                    'id': str(row['supervisor_id']),
                    'refName': supervisor_name
                }
        
        elif record_type == 'customer':
            record.update({
                'companyName': row.get('companyname'),
                'firstName': row.get('firstname'),
                'lastName': row.get('lastname'),
                'email': row.get('email'),
                'phone': row.get('phone'),
                'isPerson': bool(row.get('isperson')),
                'balance': row.get('balance'),
                'creditLimit': row.get('creditlimit')
            })
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
            if row.get('salesrep_id'):
                salesrep_name = f"{row.get('salesrep_firstname', '')} {row.get('salesrep_lastname', '')}".strip()
                record['salesRep'] = {
                    'id': str(row['salesrep_id']),
                    'refName': salesrep_name
                }
            if row.get('status_id'):
                record['status'] = {
                    'id': row['status_id'],
                    'refName': row.get('status_refname', '')
                }
        
        elif record_type == 'vendor':
            record.update({
                'companyName': row.get('companyname'),
                'email': row.get('email'),
                'phone': row.get('phone'),
                'isinactive': bool(row.get('isinactive')),
                'balance': row.get('balance'),
                'creditLimit': row.get('creditlimit')
            })
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
        
        elif record_type == 'item':
            record.update({
                'itemId': row.get('itemid'),
                'displayName': row.get('displayname'),
                'description': row.get('description'),
                'basePrice': row.get('baseprice'),
                'cost': row.get('cost'),
                'itemType': row.get('itemtype'),
                'isinactive': bool(row.get('isinactive'))
            })
        
        elif record_type == 'salesOrder':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'memo': row.get('memo'),
                'total': row.get('total')
            })
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
            if row.get('status_id'):
                record['status'] = {
                    'id': row['status_id'],
                    'refName': row.get('status_refname', '')
                }
        
        elif record_type == 'invoice':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'dueDate': row.get('duedate'),
                'memo': row.get('memo'),
                'total': row.get('total'),
                'amountRemaining': row.get('amountremaining')
            })
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
            if row.get('createdfrom_id'):
                record['createdFrom'] = {
                    'id': str(row['createdfrom_id']),
                    'refName': row.get('createdfrom_tranid', '')
                }
            if row.get('status_id'):
                record['status'] = {
                    'id': row['status_id'],
                    'refName': row.get('status_refname', '')
                }
        
        elif record_type == 'purchaseOrder':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'memo': row.get('memo'),
                'total': row.get('total')
            })
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
            if row.get('status_id'):
                record['status'] = {
                    'id': row['status_id'],
                    'refName': row.get('status_refname', '')
                }
        
        # Remove None values
        return {k: v for k, v in record.items() if v is not None}
    
    def _format_line_item(self, row: Dict) -> Dict:
        """Format a line item row."""
        line = {
            'line': row.get('line'),
            'quantity': row.get('quantity'),
            'rate': row.get('rate'),
            'amount': row.get('amount'),
            'description': row.get('description')
        }
        
        if row.get('item_id'):
            line['item'] = {
                'id': str(row['item_id']),
                'refName': row.get('item_name', '')
            }
        
        return {k: v for k, v in line.items() if v is not None}
    
    def _flatten_for_insert(self, data: Dict) -> Dict:
        """Flatten nested references for database insert."""
        flat = {}
        
        for key, value in data.items():
            # Skip these fields
            if key in ('id', 'links', 'item'):
                continue
            
            # Convert camelCase to snake_case
            db_key = self._to_snake_case(key)
            
            if isinstance(value, dict) and 'id' in value:
                # Reference field - store just the ID
                flat[f'{db_key}_id'] = value['id']
            elif key == 'status' and isinstance(value, dict):
                # Status is special - has id and refName
                flat['status_id'] = value.get('id')
                flat['status_refname'] = value.get('refName')
            elif isinstance(value, bool):
                # Convert boolean to integer
                flat[db_key] = 1 if value else 0
            else:
                flat[db_key] = value
        
        return flat
    
    def _to_snake_case(self, name: str) -> str:
        """Convert camelCase to snake_case."""
        result = []
        for i, char in enumerate(name):
            if char.isupper() and i > 0:
                result.append('_')
            result.append(char.lower())
        return ''.join(result)
    
    def _get_ref_id(self, ref: Any) -> Optional[str]:
        """Extract ID from a reference field."""
        if ref is None:
            return None
        if isinstance(ref, dict):
            return ref.get('id')
        return ref


# Singleton instance
_store: Optional[DataStore] = None


def get_store() -> DataStore:
    """Get or create the singleton DataStore instance."""
    global _store
    if _store is None:
        _store = DataStore()
    return _store

Task 3.13: Create JSON Seed Data Files

File: data/seed/subsidiary.json

json

[
    {
        "id": "1",
        "name": "Parent Company",
        "isinactive": false,
        "country": "US"
    },
    {
        "id": "2",
        "name": "US Operations",
        "parent": {"id": "1"},
        "isinactive": false,
        "country": "US"
    },
    {
        "id": "3",
        "name": "European Division",
        "parent": {"id": "1"},
        "isinactive": false,
        "country": "UK"
    }
]

File: data/seed/employee.json

json

[
    {
        "id": "1",
        "firstname": "John",
        "lastname": "Smith",
        "email": "john.smith@company.com",
        "phone": "555-0101",
        "title": "Sales Manager",
        "subsidiary": {"id": "2"},
        "isinactive": false
    },
    {
        "id": "2",
        "firstname": "Jane",
        "lastname": "Doe",
        "email": "jane.doe@company.com",
        "phone": "555-0102",
        "title": "Sales Representative",
        "subsidiary": {"id": "2"},
        "supervisor": {"id": "1"},
        "isinactive": false
    },
    {
        "id": "3",
        "firstname": "Robert",
        "lastname": "Johnson",
        "email": "robert.johnson@company.com",
        "phone": "555-0103",
        "title": "European Sales Director",
        "subsidiary": {"id": "3"},
        "isinactive": false
    }
]

File: data/seed/customer.json

json

[
    {
        "id": "100",
        "companyName": "Acme Corporation",
        "email": "orders@acme.com",
        "phone": "555-1000",
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "1"},
        "isPerson": false,
        "status": {"id": "13", "refName": "CUSTOMER-Closed Won"},
        "balance": 1500.00,
        "creditLimit": 50000.00
    },
    {
        "id": "101",
        "companyName": "Globex Industries",
        "email": "purchasing@globex.com",
        "phone": "555-1001",
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "2"},
        "isPerson": false,
        "status": {"id": "13", "refName": "CUSTOMER-Closed Won"},
        "balance": 0.00,
        "creditLimit": 25000.00
    },
    {
        "id": "102",
        "companyName": "Initech LLC",
        "email": "info@initech.com",
        "phone": "555-1002",
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "2"},
        "isPerson": false,
        "status": {"id": "6", "refName": "CUSTOMER-Lead"},
        "balance": 0.00,
        "creditLimit": 10000.00
    },
    {
        "id": "103",
        "firstName": "Michael",
        "lastName": "Scott",
        "email": "michael.scott@email.com",
        "phone": "555-1003",
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "1"},
        "isPerson": true,
        "status": {"id": "13", "refName": "CUSTOMER-Closed Won"},
        "balance": 250.00,
        "creditLimit": 5000.00
    },
    {
        "id": "104",
        "companyName": "Stark Industries EU",
        "email": "orders@stark-eu.com",
        "phone": "+44-20-5555-0001",
        "subsidiary": {"id": "3"},
        "salesRep": {"id": "3"},
        "isPerson": false,
        "status": {"id": "13", "refName": "CUSTOMER-Closed Won"},
        "balance": 5000.00,
        "creditLimit": 100000.00
    }
]

File: data/seed/vendor.json

json

[
    {
        "id": "200",
        "companyName": "Supplier Co",
        "email": "sales@supplier.com",
        "phone": "555-2000",
        "subsidiary": {"id": "2"},
        "isinactive": false,
        "balance": 3500.00,
        "creditLimit": 25000.00
    },
    {
        "id": "201",
        "companyName": "Parts Unlimited",
        "email": "orders@partsunlimited.com",
        "phone": "555-2001",
        "subsidiary": {"id": "2"},
        "isinactive": false,
        "balance": 0.00,
        "creditLimit": 50000.00
    },
    {
        "id": "202",
        "companyName": "European Supplies Ltd",
        "email": "sales@eu-supplies.co.uk",
        "phone": "+44-20-5555-2002",
        "subsidiary": {"id": "3"},
        "isinactive": false,
        "balance": 1200.00,
        "creditLimit": 30000.00
    }
]

File: data/seed/item.json

json

[
    {
        "id": "500",
        "itemId": "WIDGET-001",
        "displayName": "Standard Widget",
        "description": "A standard widget for general use",
        "basePrice": 99.99,
        "cost": 45.00,
        "itemType": "inventoryItem",
        "isinactive": false
    },
    {
        "id": "501",
        "itemId": "GADGET-001",
        "displayName": "Premium Gadget",
        "description": "A premium gadget with advanced features",
        "basePrice": 249.99,
        "cost": 120.00,
        "itemType": "inventoryItem",
        "isinactive": false
    },
    {
        "id": "502",
        "itemId": "SVC-INSTALL",
        "displayName": "Installation Service",
        "description": "Professional installation service",
        "basePrice": 150.00,
        "cost": 75.00,
        "itemType": "serviceItem",
        "isinactive": false
    },
    {
        "id": "503",
        "itemId": "WIDGET-002",
        "displayName": "Deluxe Widget",
        "description": "An upgraded widget with extra features",
        "basePrice": 149.99,
        "cost": 65.00,
        "itemType": "inventoryItem",
        "isinactive": false
    },
    {
        "id": "504",
        "itemId": "PART-001",
        "displayName": "Replacement Part A",
        "description": "Replacement part for widgets",
        "basePrice": 29.99,
        "cost": 12.00,
        "itemType": "inventoryItem",
        "isinactive": false
    },
    {
        "id": "505",
        "itemId": "SVC-SUPPORT",
        "displayName": "Annual Support Contract",
        "description": "One year of premium support",
        "basePrice": 499.99,
        "cost": 100.00,
        "itemType": "serviceItem",
        "isinactive": false
    }
]

File: data/seed/salesOrder.json

json

[
    {
        "id": "1001",
        "tranId": "SO-1001",
        "entity": {"id": "100"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-01-15",
        "status": {"id": "B", "refName": "Pending Fulfillment"},
        "memo": "Initial order for Q1",
        "total": 649.95,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 5,
                    "rate": 99.99,
                    "amount": 499.95,
                    "description": "Standard Widget"
                },
                {
                    "line": 2,
                    "item": {"id": "502"},
                    "quantity": 1,
                    "rate": 150.00,
                    "amount": 150.00,
                    "description": "Installation Service"
                }
            ]
        }
    },
    {
        "id": "1002",
        "tranId": "SO-1002",
        "entity": {"id": "101"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-01-20",
        "status": {"id": "A", "refName": "Pending Approval"},
        "memo": "Rush order - priority handling",
        "total": 499.98,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "501"},
                    "quantity": 2,
                    "rate": 249.99,
                    "amount": 499.98,
                    "description": "Premium Gadget"
                }
            ]
        }
    },
    {
        "id": "1003",
        "tranId": "SO-1003",
        "entity": {"id": "100"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-01-25",
        "status": {"id": "B", "refName": "Pending Fulfillment"},
        "memo": "Follow-up order",
        "total": 329.97,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "503"},
                    "quantity": 2,
                    "rate": 149.99,
                    "amount": 299.98,
                    "description": "Deluxe Widget"
                },
                {
                    "line": 2,
                    "item": {"id": "504"},
                    "quantity": 1,
                    "rate": 29.99,
                    "amount": 29.99,
                    "description": "Replacement Part A"
                }
            ]
        }
    },
    {
        "id": "1004",
        "tranId": "SO-1004",
        "entity": {"id": "104"},
        "subsidiary": {"id": "3"},
        "tranDate": "2024-01-28",
        "status": {"id": "H", "refName": "Closed"},
        "memo": "European customer order",
        "total": 999.90,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 10,
                    "rate": 99.99,
                    "amount": 999.90,
                    "description": "Standard Widget (EU)"
                }
            ]
        }
    }
]

File: data/seed/invoice.json

json

[
    {
        "id": "2001",
        "tranId": "INV-2001",
        "entity": {"id": "100"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-01-30",
        "dueDate": "2024-02-28",
        "createdFrom": {"id": "1001"},
        "status": {"id": "A", "refName": "Open"},
        "memo": "Invoice for SO-1001",
        "total": 649.95,
        "amountRemaining": 649.95,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 5,
                    "rate": 99.99,
                    "amount": 499.95,
                    "description": "Standard Widget"
                },
                {
                    "line": 2,
                    "item": {"id": "502"},
                    "quantity": 1,
                    "rate": 150.00,
                    "amount": 150.00,
                    "description": "Installation Service"
                }
            ]
        }
    },
    {
        "id": "2002",
        "tranId": "INV-2002",
        "entity": {"id": "103"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-02-05",
        "dueDate": "2024-03-05",
        "status": {"id": "B", "refName": "Paid In Full"},
        "memo": "Retail customer invoice",
        "total": 99.99,
        "amountRemaining": 0.00,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 1,
                    "rate": 99.99,
                    "amount": 99.99,
                    "description": "Standard Widget"
                }
            ]
        }
    },
    {
        "id": "2003",
        "tranId": "INV-2003",
        "entity": {"id": "104"},
        "subsidiary": {"id": "3"},
        "tranDate": "2024-02-10",
        "dueDate": "2024-03-10",
        "createdFrom": {"id": "1004"},
        "status": {"id": "A", "refName": "Open"},
        "memo": "Invoice for SO-1004",
        "total": 999.90,
        "amountRemaining": 999.90,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 10,
                    "rate": 99.99,
                    "amount": 999.90,
                    "description": "Standard Widget (EU)"
                }
            ]
        }
    }
]

File: data/seed/purchaseOrder.json

json

[
    {
        "id": "3001",
        "tranId": "PO-3001",
        "entity": {"id": "200"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-01-10",
        "status": {"id": "B", "refName": "Pending Receipt"},
        "memo": "Inventory replenishment",
        "total": 2250.00,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 50,
                    "rate": 45.00,
                    "amount": 2250.00,
                    "description": "Standard Widget - Bulk order"
                }
            ]
        }
    },
    {
        "id": "3002",
        "tranId": "PO-3002",
        "entity": {"id": "201"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-01-18",
        "status": {"id": "A", "refName": "Pending Approval"},
        "memo": "New product stock",
        "total": 6000.00,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "501"},
                    "quantity": 50,
                    "rate": 120.00,
                    "amount": 6000.00,
                    "description": "Premium Gadget - Initial stock"
                }
            ]
        }
    },
    {
        "id": "3003",
        "tranId": "PO-3003",
        "entity": {"id": "202"},
        "subsidiary": {"id": "3"},
        "tranDate": "2024-01-22",
        "status": {"id": "C", "refName": "Fully Received"},
        "memo": "EU inventory",
        "total": 2250.00,
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 50,
                    "rate": 45.00,
                    "amount": 2250.00,
                    "description": "Standard Widget - EU Stock"
                }
            ]
        }
    }
]

Task 3.14: Write Data Layer Tests

File: tests/test_data.py

python

"""
Tests for the SQLite data layer.
"""

import pytest
import tempfile
import os
from pathlib import Path


class TestDatabaseInitialization:
    """Tests for database initialization."""
    
    def test_init_creates_tables(self, app):
        """Database should have all required tables."""
        from data.store import get_connection
        
        conn = get_connection()
        cursor = conn.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
        tables = {row['name'] for row in cursor.fetchall()}
        conn.close()
        
        expected_tables = {
            'subsidiary', 'employee', 'customer', 'vendor', 'item',
            'salesorder', 'salesorderline',
            'invoice', 'invoiceline',
            'purchaseorder', 'purchaseorderline'
        }
        
        assert expected_tables.issubset(tables)
    
    def test_seed_data_loaded(self, app):
        """Seed data should be loaded on initialization."""
        from data.store import get_store
        
        store = get_store()
        
        # Check each record type has data
        assert store.get_record_count('customer') > 0
        assert store.get_record_count('subsidiary') > 0
        assert store.get_record_count('item') > 0


class TestDataStoreGet:
    """Tests for DataStore.get() method."""
    
    def test_get_existing_customer(self, app):
        """Should return existing customer with resolved references."""
        from data.store import get_store
        
        store = get_store()
        customer = store.get('customer', '100')
        
        assert customer is not None
        assert customer['id'] == '100'
        assert 'companyName' in customer
        assert 'links' in customer
    
    def test_get_customer_has_subsidiary_refname(self, app):
        """Customer should have subsidiary with refName."""
        from data.store import get_store
        
        store = get_store()
        customer = store.get('customer', '100')
        
        assert 'subsidiary' in customer
        assert 'id' in customer['subsidiary']
        assert 'refName' in customer['subsidiary']
        assert customer['subsidiary']['refName'] != ''
    
    def test_get_customer_has_salesrep_refname(self, app):
        """Customer should have salesRep with refName."""
        from data.store import get_store
        
        store = get_store()
        customer = store.get('customer', '100')
        
        if 'salesRep' in customer:
            assert 'id' in customer['salesRep']
            assert 'refName' in customer['salesRep']
    
    def test_get_nonexistent_record(self, app):
        """Should return None for nonexistent record."""
        from data.store import get_store
        
        store = get_store()
        result = store.get('customer', '99999')
        
        assert result is None
    
    def test_get_sales_order_with_lines(self, app):
        """Sales order should include line items."""
        from data.store import get_store
        
        store = get_store()
        order = store.get('salesOrder', '1001')
        
        assert order is not None
        assert 'item' in order
        assert 'items' in order['item']
        assert len(order['item']['items']) > 0
    
    def test_get_sales_order_lines_have_item_refname(self, app):
        """Line items should have item refName."""
        from data.store import get_store
        
        store = get_store()
        order = store.get('salesOrder', '1001')
        
        line = order['item']['items'][0]
        assert 'item' in line
        assert 'refName' in line['item']
    
    def test_get_invoice_with_createdfrom(self, app):
        """Invoice should have createdFrom reference."""
        from data.store import get_store
        
        store = get_store()
        invoice = store.get('invoice', '2001')
        
        assert invoice is not None
        if 'createdFrom' in invoice:
            assert 'id' in invoice['createdFrom']
            assert 'refName' in invoice['createdFrom']


class TestDataStoreQuery:
    """Tests for DataStore.query() method."""
    
    def test_query_all_customers(self, app):
        """Should return all customers."""
        from data.store import get_store
        
        store = get_store()
        customers = store.query('customer')
        
        assert len(customers) > 0
        assert all('id' in c for c in customers)
    
    def test_query_with_limit(self, app):
        """Should respect limit parameter."""
        from data.store import get_store
        
        store = get_store()
        customers = store.query('customer', limit=2)
        
        assert len(customers) <= 2
    
    def test_query_with_offset(self, app):
        """Should respect offset parameter."""
        from data.store import get_store
        
        store = get_store()
        all_customers = store.query('customer')
        offset_customers = store.query('customer', offset=1)
        
        if len(all_customers) > 1:
            assert len(offset_customers) == len(all_customers) - 1
    
    def test_query_with_filter(self, app):
        """Should filter by field value."""
        from data.store import get_store
        
        store = get_store()
        # Get a known customer's company name
        customer = store.get('customer', '100')
        company_name = customer['companyName']
        
        filtered = store.query('customer', filters={'companyName': company_name})
        
        assert len(filtered) >= 1
        assert all(c['companyName'] == company_name for c in filtered)


class TestDataStoreCreate:
    """Tests for DataStore.create() method."""
    
    def test_create_customer(self, app):
        """Should create new customer with generated ID."""
        from data.store import get_store
        
        store = get_store()
        
        new_customer = {
            'companyName': 'Test Company',
            'email': 'test@test.com',
            'subsidiary': {'id': '2'}
        }
        
        created = store.create('customer', new_customer)
        
        assert created is not None
        assert 'id' in created
        assert created['companyName'] == 'Test Company'
        assert 'subsidiary' in created
    
    def test_create_sales_order_with_lines(self, app):
        """Should create sales order with line items."""
        from data.store import get_store
        
        store = get_store()
        
        new_order = {
            'tranId': 'SO-TEST-001',
            'entity': {'id': '100'},
            'subsidiary': {'id': '2'},
            'tranDate': '2024-03-01',
            'total': 199.98,
            'item': {
                'items': [
                    {
                        'line': 1,
                        'item': {'id': '500'},
                        'quantity': 2,
                        'rate': 99.99,
                        'amount': 199.98
                    }
                ]
            }
        }
        
        created = store.create('salesOrder', new_order)
        
        assert created is not None
        assert 'id' in created
        assert 'item' in created
        assert len(created['item']['items']) == 1
    
    def test_create_assigns_unique_id(self, app):
        """Should assign unique IDs."""
        from data.store import get_store
        
        store = get_store()
        
        first = store.create('customer', {'companyName': 'First'})
        second = store.create('customer', {'companyName': 'Second'})
        
        assert first['id'] != second['id']


class TestDataStoreUpdate:
    """Tests for DataStore.update() method."""
    
    def test_update_customer(self, app):
        """Should update existing customer."""
        from data.store import get_store
        
        store = get_store()
        
        # Create a customer to update
        created = store.create('customer', {'companyName': 'Original Name'})
        
        updated = store.update('customer', created['id'], {'companyName': 'Updated Name'})
        
        assert updated is not None
        assert updated['companyName'] == 'Updated Name'
    
    def test_update_nonexistent_record(self, app):
        """Should return None for nonexistent record."""
        from data.store import get_store
        
        store = get_store()
        result = store.update('customer', '99999', {'companyName': 'Ghost'})
        
        assert result is None
    
    def test_update_preserves_other_fields(self, app):
        """Should preserve fields not in update."""
        from data.store import get_store
        
        store = get_store()
        
        # Get original
        original = store.get('customer', '100')
        original_email = original.get('email')
        
        # Update just phone
        store.update('customer', '100', {'phone': '555-UPDATED'})
        
        # Check email preserved
        updated = store.get('customer', '100')
        assert updated.get('email') == original_email
        assert updated.get('phone') == '555-UPDATED'


class TestDataStoreDelete:
    """Tests for DataStore.delete() method."""
    
    def test_delete_customer(self, app):
        """Should delete existing customer."""
        from data.store import get_store
        
        store = get_store()
        
        # Create a customer to delete
        created = store.create('customer', {'companyName': 'To Delete'})
        
        result = store.delete('customer', created['id'])
        
        assert result is True
        assert store.get('customer', created['id']) is None
    
    def test_delete_nonexistent_record(self, app):
        """Should return False for nonexistent record."""
        from data.store import get_store
        
        store = get_store()
        result = store.delete('customer', '99999')
        
        assert result is False
    
    def test_delete_sales_order_cascades_lines(self, app):
        """Deleting sales order should delete line items."""
        from data.store import get_store, get_connection
        
        store = get_store()
        
        # Create order with lines
        new_order = {
            'tranId': 'SO-DELETE-TEST',
            'entity': {'id': '100'},
            'subsidiary': {'id': '2'},
            'item': {
                'items': [
                    {'line': 1, 'item': {'id': '500'}, 'quantity': 1, 'rate': 99.99, 'amount': 99.99}
                ]
            }
        }
        created = store.create('salesOrder', new_order)
        order_id = created['id']
        
        # Verify lines exist
        conn = get_connection()
        cursor = conn.execute(
            'SELECT COUNT(*) as cnt FROM salesorderline WHERE salesorder_id = ?',
            (order_id,)
        )
        assert cursor.fetchone()['cnt'] > 0
        conn.close()
        
        # Delete order
        store.delete('salesOrder', order_id)
        
        # Verify lines deleted
        conn = get_connection()
        cursor = conn.execute(
            'SELECT COUNT(*) as cnt FROM salesorderline WHERE salesorder_id = ?',
            (order_id,)
        )
        assert cursor.fetchone()['cnt'] == 0
        conn.close()


class TestDataStoreSublist:
    """Tests for DataStore.get_sublist() method."""
    
    def test_get_sales_order_items(self, app):
        """Should return line items for sales order."""
        from data.store import get_store
        
        store = get_store()
        lines = store.get_sublist('salesOrder', '1001', 'item')
        
        assert len(lines) > 0
        assert 'line' in lines[0]
        assert 'item' in lines[0]
        assert 'quantity' in lines[0]
    
    def test_get_invoice_items(self, app):
        """Should return line items for invoice."""
        from data.store import get_store
        
        store = get_store()
        lines = store.get_sublist('invoice', '2001', 'item')
        
        assert len(lines) > 0
    
    def test_get_invalid_sublist(self, app):
        """Should return empty list for invalid sublist."""
        from data.store import get_store
        
        store = get_store()
        lines = store.get_sublist('customer', '100', 'invalid')
        
        assert lines == []

5.4 Sprint 4 Tasks
Task 4.2: Create Record API Blueprint

File: api/init.py

python

"""
API module for NetSuite Mock Server.
"""

from api.record_api import record_bp

__all__ = ['record_bp']

File: api/record_api.py

python

"""
Record API endpoints for NetSuite Mock Server.

Implements REST API for CRUD operations on records.
"""

from flask import Blueprint, jsonify, request
from data.store import get_store
from auth import require_auth


record_bp = Blueprint('record', __name__)


@record_bp.route('/<record_type>', methods=['GET'])
@require_auth
def list_records(record_type: str):
    """
    List records of a given type.
    
    Query Parameters:
        limit: Maximum records (default: 100)
        offset: Records to skip (default: 0)
        q: Filter expression (field=value AND field2=value2)
    """
    store = get_store()
    
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    filters = _parse_filter_expression(request.args.get('q'))
    
    records = store.query(record_type, filters=filters, limit=limit, offset=offset)
    total = store.get_record_count(record_type)
    
    return jsonify({
        'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{record_type}'}],
        'count': len(records),
        'hasMore': (offset + len(records)) < total,
        'items': records,
        'offset': offset,
        'totalResults': total
    })


@record_bp.route('/<record_type>/<record_id>', methods=['GET'])
@require_auth
def get_record(record_type: str, record_id: str):
    """Get a single record by ID."""
    store = get_store()
    
    record = store.get(record_type, record_id)
    
    if record is None:
        return _not_found_response(record_type, record_id)
    
    return jsonify(record)


@record_bp.route('/<record_type>', methods=['POST'])
@require_auth
def create_record(record_type: str):
    """Create a new record."""
    store = get_store()
    
    data = request.get_json()
    if not data:
        return _bad_request_response('Request body is required')
    
    try:
        record = store.create(record_type, data)
    except Exception as e:
        return _bad_request_response(str(e))
    
    response = jsonify(record)
    response.status_code = 201
    response.headers['Location'] = f"/services/rest/record/v1/{record_type}/{record['id']}"
    
    return response


@record_bp.route('/<record_type>/<record_id>', methods=['PATCH'])
@require_auth
def update_record(record_type: str, record_id: str):
    """Update an existing record."""
    store = get_store()
    
    data = request.get_json()
    if not data:
        return _bad_request_response('Request body is required')
    
    record = store.update(record_type, record_id, data)
    
    if record is None:
        return _not_found_response(record_type, record_id)
    
    return jsonify(record)


@record_bp.route('/<record_type>/<record_id>', methods=['DELETE'])
@require_auth
def delete_record(record_type: str, record_id: str):
    """Delete a record."""
    store = get_store()
    
    success = store.delete(record_type, record_id)
    
    if not success:
        return _not_found_response(record_type, record_id)
    
    return '', 204


@record_bp.route('/<record_type>/<record_id>/<sublist_id>', methods=['GET'])
@require_auth
def get_sublist(record_type: str, record_id: str, sublist_id: str):
    """Get a sublist from a record."""
    store = get_store()
    
    # Verify parent record exists
    record = store.get(record_type, record_id)
    if record is None:
        return _not_found_response(record_type, record_id)
    
    # Get sublist
    items = store.get_sublist(record_type, record_id, sublist_id)
    
    if items is None:
        return jsonify({
            'type': 'https://www.netsuite.com/problems/sublist-not-found',
            'title': 'Sublist Not Found',
            'status': 404,
            'detail': f"Sublist '{sublist_id}' not found",
            'o:errorDetails': [{'detail': f"Sublist '{sublist_id}' not found"}]
        }), 404
    
    return jsonify({
        'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{record_type}/{record_id}/{sublist_id}'}],
        'items': items,
        'totalResults': len(items)
    })


def _parse_filter_expression(expression: str) -> dict:
    """Parse filter expression (field=value AND field2=value2)."""
    if not expression:
        return {}
    
    filters = {}
    parts = expression.split(' AND ')
    
    for part in parts:
        part = part.strip()
        if '=' in part:
            field, value = part.split('=', 1)
            filters[field.strip()] = value.strip().strip('"\'')
    
    return filters


def _not_found_response(record_type: str, record_id: str):
    """Generate 404 response."""
    return jsonify({
        'type': 'https://www.netsuite.com/problems/record-not-found',
        'title': 'Record Not Found',
        'status': 404,
        'detail': f'{record_type} with ID {record_id} not found',
        'o:errorDetails': [{'detail': f'Record not found: {record_type} {record_id}'}]
    }), 404


def _bad_request_response(message: str):
    """Generate 400 response."""
    return jsonify({
        'type': 'https://www.netsuite.com/problems/invalid-request',
        'title': 'Invalid Request',
        'status': 400,
        'detail': message,
        'o:errorDetails': [{'detail': message}]
    }), 400

Task 4.12-4.13: Write API and Compatibility Tests

File: tests/test_records.py

python

"""
Tests for Record API endpoints.
"""

import pytest


class TestListRecords:
    """Tests for GET /{recordType} endpoint."""
    
    def test_list_customers(self, client, auth_headers):
        """Should return list of customers."""
        response = client.get(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert 'items' in data
        assert 'count' in data
        assert 'hasMore' in data
        assert 'totalResults' in data
        assert 'links' in data
    
    def test_list_with_limit(self, client, auth_headers):
        """Should respect limit parameter."""
        response = client.get(
            '/services/rest/record/v1/customer?limit=2',
            headers=auth_headers
        )
        
        data = response.get_json()
        assert len(data['items']) <= 2
    
    def test_list_requires_auth(self, client):
        """Should require authentication."""
        response = client.get('/services/rest/record/v1/customer')
        assert response.status_code == 401


class TestGetRecord:
    """Tests for GET /{recordType}/{id} endpoint."""
    
    def test_get_existing_customer(self, client, auth_headers):
        """Should return existing customer."""
        response = client.get(
            '/services/rest/record/v1/customer/100',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert data['id'] == '100'
        assert 'companyName' in data
        assert 'links' in data
    
    def test_get_nonexistent_record(self, client, auth_headers):
        """Should return 404 for nonexistent record."""
        response = client.get(
            '/services/rest/record/v1/customer/99999',
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.get_json()
        
        assert data['status'] == 404
        assert 'type' in data
    
    def test_get_sales_order_with_lines(self, client, auth_headers):
        """Should return sales order with item sublist."""
        response = client.get(
            '/services/rest/record/v1/salesOrder/1001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert 'item' in data
        assert 'items' in data['item']
        assert len(data['item']['items']) > 0


class TestCreateRecord:
    """Tests for POST /{recordType} endpoint."""
    
    def test_create_customer(self, client, auth_headers):
        """Should create new customer."""
        new_customer = {
            'companyName': 'New Test Company',
            'email': 'new@test.com',
            'subsidiary': {'id': '2'}
        }
        
        response = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json=new_customer
        )
        
        assert response.status_code == 201
        data = response.get_json()
        
        assert 'id' in data
        assert data['companyName'] == 'New Test Company'
        assert 'Location' in response.headers
    
    def test_create_without_body(self, client, auth_headers):
        """Should return 400 for missing body."""
        response = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        
        assert response.status_code == 400


class TestUpdateRecord:
    """Tests for PATCH /{recordType}/{id} endpoint."""
    
    def test_update_customer(self, client, auth_headers):
        """Should update existing customer."""
        # First create a customer
        create_resp = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json={'companyName': 'Update Test'}
        )
        customer_id = create_resp.get_json()['id']
        
        # Update it
        response = client.patch(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers,
            json={'email': 'updated@test.com'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['email'] == 'updated@test.com'
    
    def test_update_nonexistent_record(self, client, auth_headers):
        """Should return 404 for nonexistent record."""
        response = client.patch(
            '/services/rest/record/v1/customer/99999',
            headers=auth_headers,
            json={'email': 'ghost@test.com'}
        )
        
        assert response.status_code == 404


class TestDeleteRecord:
    """Tests for DELETE /{recordType}/{id} endpoint."""
    
    def test_delete_customer(self, client, auth_headers):
        """Should delete existing customer."""
        # Create a customer to delete
        create_resp = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json={'companyName': 'Delete Test'}
        )
        customer_id = create_resp.get_json()['id']
        
        # Delete it
        response = client.delete(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers
        )
        
        assert response.status_code == 204
        
        # Verify deleted
        get_resp = client.get(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers
        )
        assert get_resp.status_code == 404
    
    def test_delete_nonexistent_record(self, client, auth_headers):
        """Should return 404 for nonexistent record."""
        response = client.delete(
            '/services/rest/record/v1/customer/99999',
            headers=auth_headers
        )
        
        assert response.status_code == 404


class TestGetSublist:
    """Tests for GET /{recordType}/{id}/{sublistId} endpoint."""
    
    def test_get_sales_order_items(self, client, auth_headers):
        """Should return sales order line items."""
        response = client.get(
            '/services/rest/record/v1/salesOrder/1001/item',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert 'items' in data
        assert 'links' in data
        assert len(data['items']) > 0
    
    def test_get_nonexistent_record_sublist(self, client, auth_headers):
        """Should return 404 for nonexistent parent record."""
        response = client.get(
            '/services/rest/record/v1/salesOrder/99999/item',
            headers=auth_headers
        )
        
        assert response.status_code == 404

File: tests/test_compatibility.py

python

"""
Compatibility tests for NetSuite API format.
"""

import pytest


class TestListResponseFormat:
    """Tests for list endpoint response format."""
    
    def test_list_has_required_fields(self, client, auth_headers):
        """List response should have all required fields."""
        response = client.get(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        
        data = response.get_json()
        
        required = ['links', 'count', 'hasMore', 'items', 'offset', 'totalResults']
        for field in required:
            assert field in data, f"Missing {field}"
    
    def test_hasmore_is_boolean(self, client, auth_headers):
        """hasMore should be a boolean."""
        response = client.get(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        
        data = response.get_json()
        assert isinstance(data['hasMore'], bool)


class TestRecordResponseFormat:
    """Tests for single record response format."""
    
    def test_record_has_id_and_links(self, client, auth_headers):
        """Record should have id and links."""
        response = client.get(
            '/services/rest/record/v1/customer/100',
            headers=auth_headers
        )
        
        data = response.get_json()
        
        assert 'id' in data
        assert 'links' in data
        assert isinstance(data['links'], list)
    
    def test_reference_has_id_and_refname(self, client, auth_headers):
        """Reference fields should have id and refName."""
        response = client.get(
            '/services/rest/record/v1/customer/100',
            headers=auth_headers
        )
        
        data = response.get_json()
        
        if 'subsidiary' in data:
            assert 'id' in data['subsidiary']
            assert 'refName' in data['subsidiary']


class TestErrorResponseFormat:
    """Tests for error response format."""
    
    def test_404_has_required_fields(self, client, auth_headers):
        """404 should match NetSuite format."""
        response = client.get(
            '/services/rest/record/v1/customer/99999',
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.get_json()
        
        assert 'type' in data
        assert 'title' in data
        assert 'status' in data
        assert 'detail' in data
        assert 'o:errorDetails' in data
        
        assert data['status'] == 404
        assert data['type'].startswith('https://')
    
    def test_401_has_required_fields(self, client):
        """401 should match NetSuite format."""
        response = client.get('/services/rest/record/v1/customer/100')
        
        assert response.status_code == 401
        data = response.get_json()
        
        assert data['status'] == 401
        assert 'type' in data


class TestCreateResponseFormat:
    """Tests for create endpoint response format."""
    
    def test_create_returns_201_with_location(self, client, auth_headers):
        """Create should return 201 with Location header."""
        response = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json={'companyName': 'Format Test'}
        )
        
        assert response.status_code == 201
        assert 'Location' in response.headers


class TestDeleteResponseFormat:
    """Tests for delete endpoint response format."""
    
    def test_delete_returns_204_no_content(self, client, auth_headers):
        """Delete should return 204 with no content."""
        # Create then delete
        create_resp = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json={'companyName': 'Delete Format Test'}
        )
        customer_id = create_resp.get_json()['id']
        
        response = client.delete(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers
        )
        
        assert response.status_code == 204
        assert response.data == b''

5.5 Sprint 5: Test Fixtures Update

File: tests/conftest.py

python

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

6. Testing Milestones
Milestone 1: Server Starts (End of Sprint 1)

bash

python server.py &
curl http://localhost:8080/health
# Expected: {"status": "healthy", "storage": "sqlite", ...}

pytest tests/test_server.py -v

Milestone 2: Authentication Works (End of Sprint 2)

bash

pytest tests/test_auth.py -v
curl http://localhost:8080/mock/credentials

Milestone 3: SQLite Data Layer Works (End of Sprint 3)

bash

pytest tests/test_data.py -v

# Verify database created
ls -la data/mock.db

# Check tables
sqlite3 data/mock.db ".tables"

Milestone 4: API Complete (End of Sprint 4)

bash

pytest tests/test_records.py tests/test_compatibility.py -v

Milestone 5: Integration Complete (End of Sprint 5)

bash

pytest -v
python examples/simple_agent.py

7. Deliverables Checklist
Code Deliverables
Item	Sprint	Status
server.py	1	☐
config.py	1	☐
requirements.txt	1	☐
auth/init.py	2	☐
auth/tba_validator.py	2	☐
data/init.py	3	☐
data/schema.sql	3	☐
data/store.py	3	☐
data/seed_loader.py	3	☐
data/seed/*.json (8 files)	3	☐
api/init.py	4	☐
api/record_api.py	4	☐
tests/conftest.py	1	☐
tests/test_server.py	1	☐
tests/test_auth.py	2	☐
tests/test_data.py	3	☐
tests/test_records.py	4	☐
tests/test_compatibility.py	4	☐
tests/test_integration.py	5	☐
examples/agent_config.py	5	☐
examples/simple_agent.py	5	☐
README.md	5	☐
.gitignore	1	☐
.gitignore

gitignore

# Python
__pycache__/
*.py[cod]
*$py.class
venv/
env/
.env

# IDE
.idea/
.vscode/
*.swp

# Testing
.pytest_cache/
.coverage
htmlcov/

# Database
data/mock.db
*.db

# Distribution
dist/
build/
*.egg-info/

8. Risk Management
Risk	Probability	Impact	Mitigation
SQLite schema mismatch	Medium	Medium	Test with real NetSuite data samples
JSON → SQLite mapping errors	Medium	Medium	Thorough seed_loader tests
Concurrent access issues	Low	Low	SQLite handles this for testing scale
camelCase/snake_case bugs	Medium	Low	Consistent conversion helpers
9. Appendices
Appendix A: SQLite Useful Commands

bash

# Open database
sqlite3 data/mock.db

# List tables
.tables

# Show schema
.schema customer

# Query data
SELECT * FROM customer LIMIT 5;

# Check foreign keys
PRAGMA foreign_key_list(salesorderline);

# Export to SQL
.dump > backup.sql

Appendix B: Quick Test Commands

bash

# Run all tests
pytest

# Run with output
pytest -v -s

# Run specific test
pytest tests/test_data.py::TestDataStoreGet::test_get_existing_customer

# Run with coverage
pytest --cov=. --cov-report=html

Appendix C: curl Commands

bash

# Set auth header
AUTH='Authorization: OAuth realm="MOCK_ACCOUNT",oauth_consumer_key="mock_consumer_key_abc123",oauth_token="mock_token_id_def456",oauth_signature_method="HMAC-SHA256",oauth_timestamp="'$(date +%s)'",oauth_nonce="n123",oauth_version="1.0",oauth_signature="sig"'

# List customers
curl -H "$AUTH" http://localhost:8080/services/rest/record/v1/customer

Appendix D: Environment Setup Script

File: scripts/setup.sh

bash

#!/bin/bash
# NetSuite Mock Server - Setup Script

set -e

echo "=================================="
echo "NetSuite Mock Server Setup"
echo "=================================="

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "Error: Python 3.8+ required. Found: $python_version"
    exit 1
fi

echo "✓ Python version: $python_version"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo "✓ Dependencies installed"

# Create directories if needed
mkdir -p data/seed

# Check if seed data exists
if [ ! -f "data/seed/customer.json" ]; then
    echo "Warning: Seed data not found in data/seed/"
    echo "         The server will create default seed data on first run."
fi

# Verify SQLite
sqlite_version=$(python3 -c "import sqlite3; print(sqlite3.sqlite_version)")
echo "✓ SQLite version: $sqlite_version"

echo ""
echo "=================================="
echo "Setup complete!"
echo ""
echo "To start the server:"
echo "  source venv/bin/activate"
echo "  python server.py"
echo ""
echo "To run tests:"
echo "  pytest -v"
echo "=================================="

File: scripts/reset_db.sh

bash

#!/bin/bash
# Reset the mock database to seed data state

set -e

DB_PATH="${DATABASE_PATH:-data/mock.db}"

if [ -f "$DB_PATH" ]; then
    echo "Removing existing database: $DB_PATH"
    rm "$DB_PATH"
fi

echo "Database will be recreated on next server start."
echo ""
echo "To reset via API (while server is running):"
echo "  curl -X POST http://localhost:8080/mock/reset"

Appendix E: Docker Support (Optional)

File: Dockerfile

dockerfile

FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directory
RUN mkdir -p data/seed

# Expose port
EXPOSE 8080

# Environment variables
ENV NETSUITE_MOCK_HOST=0.0.0.0
ENV NETSUITE_MOCK_PORT=8080
ENV DATABASE_PATH=/app/data/mock.db

# Run server
CMD ["python", "server.py"]

File: docker-compose.yml

yaml

version: '3.8'

services:
  netsuite-mock:
    build: .
    ports:
      - "8080:8080"
    volumes:
      - ./data/seed:/app/data/seed:ro  # Seed data (read-only)
      - mock-db:/app/data               # Database storage
    environment:
      - NETSUITE_MOCK_DEBUG=true
      - RESET_DB_ON_STARTUP=false

volumes:
  mock-db:

Docker Commands:

bash

# Build image
docker build -t netsuite-mock .

# Run container
docker run -p 8080:8080 netsuite-mock

# Run with docker-compose
docker-compose up

# Run with database reset
docker-compose run --rm netsuite-mock python -c "
from data.store import init_db
init_db('data/mock.db', 'data/schema.sql', 'data/seed', reset=True)
print('Database reset complete')
"

Appendix F: Integration Test with Agent

File: tests/test_integration.py

python

"""
End-to-end integration tests simulating agent workflows.
"""

import pytest
import time


class TestCustomerWorkflow:
    """Test complete customer management workflow."""
    
    def test_customer_lifecycle(self, client, auth_headers):
        """Create, read, update, delete customer."""
        # Create
        create_resp = client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json={
                'companyName': 'Lifecycle Test Corp',
                'email': 'lifecycle@test.com',
                'subsidiary': {'id': '2'}
            }
        )
        assert create_resp.status_code == 201
        customer_id = create_resp.get_json()['id']
        
        # Read
        get_resp = client.get(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers
        )
        assert get_resp.status_code == 200
        assert get_resp.get_json()['companyName'] == 'Lifecycle Test Corp'
        
        # Update
        patch_resp = client.patch(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers,
            json={'phone': '555-LIFE'}
        )
        assert patch_resp.status_code == 200
        assert patch_resp.get_json()['phone'] == '555-LIFE'
        
        # Delete
        delete_resp = client.delete(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers
        )
        assert delete_resp.status_code == 204
        
        # Verify gone
        verify_resp = client.get(
            f'/services/rest/record/v1/customer/{customer_id}',
            headers=auth_headers
        )
        assert verify_resp.status_code == 404


class TestSalesOrderWorkflow:
    """Test sales order with line items workflow."""
    
    def test_create_order_with_lines(self, client, auth_headers):
        """Create sales order with multiple line items."""
        order_data = {
            'tranId': f'SO-INT-{int(time.time())}',
            'entity': {'id': '100'},
            'subsidiary': {'id': '2'},
            'tranDate': '2024-03-15',
            'memo': 'Integration test order',
            'item': {
                'items': [
                    {
                        'line': 1,
                        'item': {'id': '500'},
                        'quantity': 5,
                        'rate': 99.99,
                        'amount': 499.95
                    },
                    {
                        'line': 2,
                        'item': {'id': '501'},
                        'quantity': 2,
                        'rate': 249.99,
                        'amount': 499.98
                    }
                ]
            },
            'total': 999.93
        }
        
        # Create order
        create_resp = client.post(
            '/services/rest/record/v1/salesOrder',
            headers=auth_headers,
            json=order_data
        )
        assert create_resp.status_code == 201
        
        order = create_resp.get_json()
        assert 'id' in order
        assert len(order['item']['items']) == 2
        
        # Get line items directly
        lines_resp = client.get(
            f"/services/rest/record/v1/salesOrder/{order['id']}/item",
            headers=auth_headers
        )
        assert lines_resp.status_code == 200
        
        lines = lines_resp.get_json()
        assert len(lines['items']) == 2
        
        # Verify line items have resolved references
        for line in lines['items']:
            assert 'item' in line
            assert 'refName' in line['item']


class TestRelationshipNavigation:
    """Test navigating between related records."""
    
    def test_customer_to_subsidiary(self, client, auth_headers):
        """Navigate from customer to subsidiary."""
        # Get customer
        cust_resp = client.get(
            '/services/rest/record/v1/customer/100',
            headers=auth_headers
        )
        customer = cust_resp.get_json()
        
        # Navigate to subsidiary
        sub_id = customer['subsidiary']['id']
        sub_resp = client.get(
            f'/services/rest/record/v1/subsidiary/{sub_id}',
            headers=auth_headers
        )
        assert sub_resp.status_code == 200
        
        subsidiary = sub_resp.get_json()
        assert subsidiary['name'] == customer['subsidiary']['refName']
    
    def test_invoice_to_sales_order(self, client, auth_headers):
        """Navigate from invoice to source sales order."""
        # Get invoice with createdFrom
        inv_resp = client.get(
            '/services/rest/record/v1/invoice/2001',
            headers=auth_headers
        )
        
        if inv_resp.status_code == 200:
            invoice = inv_resp.get_json()
            
            if 'createdFrom' in invoice:
                # Navigate to source order
                so_id = invoice['createdFrom']['id']
                so_resp = client.get(
                    f'/services/rest/record/v1/salesOrder/{so_id}',
                    headers=auth_headers
                )
                assert so_resp.status_code == 200


class TestPagination:
    """Test pagination through records."""
    
    def test_paginate_customers(self, client, auth_headers):
        """Paginate through all customers."""
        all_ids = set()
        offset = 0
        limit = 2
        
        while True:
            resp = client.get(
                f'/services/rest/record/v1/customer?limit={limit}&offset={offset}',
                headers=auth_headers
            )
            assert resp.status_code == 200
            
            data = resp.get_json()
            
            for item in data['items']:
                all_ids.add(item['id'])
            
            if not data['hasMore']:
                break
            
            offset += limit
            
            # Safety limit
            if offset > 100:
                break
        
        # Verify we got all records
        assert len(all_ids) == data['totalResults']


class TestDatabaseReset:
    """Test database reset functionality."""
    
    def test_reset_endpoint(self, client, auth_headers):
        """Reset endpoint should restore seed data."""
        # Create a record
        client.post(
            '/services/rest/record/v1/customer',
            headers=auth_headers,
            json={'companyName': 'Before Reset'}
        )
        
        # Count customers
        before_resp = client.get(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        before_count = before_resp.get_json()['totalResults']
        
        # Reset database
        reset_resp = client.post('/mock/reset')
        assert reset_resp.status_code == 200
        
        # Count should be back to seed data count
        after_resp = client.get(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        after_count = after_resp.get_json()['totalResults']
        
        # After reset, we should have fewer (or same) customers
        assert after_count <= before_count

Appendix G: Example Agent Code

File: examples/simple_agent.py

python

"""
Simple example agent demonstrating NetSuite Mock Server usage.
"""

import os
import sys
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests


class NetSuiteAgent:
    """
    Simple NetSuite agent that works with both mock and production.
    """
    
    def __init__(self):
        """Initialize with configuration from environment."""
        self.env = os.environ.get('NETSUITE_ENV', 'mock')
        
        if self.env == 'mock':
            self.base_url = os.environ.get('NETSUITE_BASE_URL', 'http://localhost:8080')
            self.account_id = 'MOCK_ACCOUNT'
            self.consumer_key = 'mock_consumer_key_abc123'
            self.consumer_secret = 'mock_consumer_secret_xyz789'
            self.token_id = 'mock_token_id_def456'
            self.token_secret = 'mock_token_secret_uvw012'
        else:
            self.base_url = f"https://{os.environ['NETSUITE_ACCOUNT_ID']}.suitetalk.api.netsuite.com"
            self.account_id = os.environ['NETSUITE_ACCOUNT_ID']
            self.consumer_key = os.environ['NETSUITE_CONSUMER_KEY']
            self.consumer_secret = os.environ['NETSUITE_CONSUMER_SECRET']
            self.token_id = os.environ['NETSUITE_TOKEN_ID']
            self.token_secret = os.environ['NETSUITE_TOKEN_SECRET']
    
    def _build_auth_header(self, method: str, url: str) -> str:
        """Build OAuth 1.0 Authorization header."""
        timestamp = str(int(time.time()))
        nonce = f"nonce{timestamp}{os.getpid()}"
        
        params = {
            'oauth_consumer_key': self.consumer_key,
            'oauth_token': self.token_id,
            'oauth_signature_method': 'HMAC-SHA256',
            'oauth_timestamp': timestamp,
            'oauth_nonce': nonce,
            'oauth_version': '1.0'
        }
        
        # Build signature base string
        sorted_params = sorted(params.items())
        param_str = '&'.join(f"{k}={urllib.parse.quote(str(v), safe='')}" 
                            for k, v in sorted_params)
        
        base_string = '&'.join([
            method.upper(),
            urllib.parse.quote(url, safe=''),
            urllib.parse.quote(param_str, safe='')
        ])
        
        # Build signing key
        signing_key = f"{urllib.parse.quote(self.consumer_secret, safe='')}&{urllib.parse.quote(self.token_secret, safe='')}"
        
        # Generate signature
        signature = base64.b64encode(
            hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha256).digest()
        ).decode()
        
        params['oauth_signature'] = signature
        
        # Build header
        header_parts = [f'realm="{self.account_id}"']
        for k, v in params.items():
            header_parts.append(f'{k}="{urllib.parse.quote(str(v), safe="")}"')
        
        return 'OAuth ' + ','.join(header_parts)
    
    def _request(self, method: str, path: str, json=None):
        """Make authenticated request to NetSuite."""
        url = f"{self.base_url}{path}"
        headers = {
            'Authorization': self._build_auth_header(method, url),
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        response = requests.request(method, url, headers=headers, json=json)
        return response
    
    def get_customer(self, customer_id: str) -> dict:
        """Get customer by ID."""
        resp = self._request('GET', f'/services/rest/record/v1/customer/{customer_id}')
        resp.raise_for_status()
        return resp.json()
    
    def list_customers(self, limit: int = 10) -> list:
        """List customers."""
        resp = self._request('GET', f'/services/rest/record/v1/customer?limit={limit}')
        resp.raise_for_status()
        return resp.json()['items']
    
    def create_customer(self, data: dict) -> dict:
        """Create a new customer."""
        resp = self._request('POST', '/services/rest/record/v1/customer', json=data)
        resp.raise_for_status()
        return resp.json()
    
    def create_sales_order(self, customer_id: str, items: list) -> dict:
        """Create a sales order."""
        order = {
            'entity': {'id': customer_id},
            'subsidiary': {'id': '2'},
            'tranDate': time.strftime('%Y-%m-%d'),
            'item': {'items': items}
        }
        
        resp = self._request('POST', '/services/rest/record/v1/salesOrder', json=order)
        resp.raise_for_status()
        return resp.json()
    
    def get_sales_order(self, order_id: str) -> dict:
        """Get sales order by ID."""
        resp = self._request('GET', f'/services/rest/record/v1/salesOrder/{order_id}')
        resp.raise_for_status()
        return resp.json()


def main():
    """Demo the agent."""
    print("=" * 50)
    print("NetSuite Agent Demo")
    print("=" * 50)
    
    agent = NetSuiteAgent()
    print(f"\nEnvironment: {agent.env}")
    print(f"Base URL: {agent.base_url}")
    
    # List customers
    print("\n1. Listing customers...")
    try:
        customers = agent.list_customers(limit=3)
        for c in customers:
            name = c.get('companyName') or f"{c.get('firstName', '')} {c.get('lastName', '')}".strip()
            print(f"   [{c['id']}] {name}")
    except Exception as e:
        print(f"   Error: {e}")
        return
    
    # Get customer details
    if customers:
        print(f"\n2. Getting customer {customers[0]['id']} details...")
        customer = agent.get_customer(customers[0]['id'])
        print(f"   Company: {customer.get('companyName')}")
        print(f"   Email: {customer.get('email')}")
        if 'subsidiary' in customer:
            print(f"   Subsidiary: {customer['subsidiary'].get('refName')}")
    
    # Create a customer
    print("\n3. Creating new customer...")
    new_customer = agent.create_customer({
        'companyName': f"Demo Company {int(time.time())}",
        'email': 'demo@example.com',
        'subsidiary': {'id': '2'}
    })
    print(f"   Created: [{new_customer['id']}] {new_customer['companyName']}")
    
    # Create a sales order
    print("\n4. Creating sales order...")
    order = agent.create_sales_order(
        customer_id='100',
        items=[
            {
                'line': 1,
                'item': {'id': '500'},
                'quantity': 2,
                'rate': 99.99,
                'amount': 199.98
            }
        ]
    )
    print(f"   Created: [{order['id']}] {order.get('tranId', 'N/A')}")
    
    # Get order with lines
    print(f"\n5. Getting order {order['id']} with line items...")
    full_order = agent.get_sales_order(order['id'])
    print(f"   Customer: {full_order['entity'].get('refName')}")
    print(f"   Lines:")
    for line in full_order.get('item', {}).get('items', []):
        print(f"      Line {line['line']}: {line['item'].get('refName')} x {line['quantity']}")
    
    print("\n" + "=" * 50)
    print("Demo complete!")
    print("=" * 50)


if __name__ == '__main__':
    main()

Appendix H: Final README.md

File: README.md

markdown

# NetSuite Mock Server

A mock server that simulates the NetSuite REST API for testing AI agent integrations.

## Features

- **REST Record API** - Full CRUD operations
- **SQLite Storage** - Persistent data with SQL query support
- **OAuth 1.0 Authentication** - Structure validation (no signature verification)
- **8 Record Types** - Customer, Vendor, Employee, Item, Sales Order, Invoice, Purchase Order, Subsidiary
- **Relationship Resolution** - Automatic refName population
- **Line Items** - Full sublist support for transactions
- **Zero Code Changes** - Same agent code works with mock and production

## Quick Start

```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
python server.py

# Test
curl http://localhost:8080/health

Configuration
Variable	Default	Description
NETSUITE_MOCK_PORT	8080	Server port
DATABASE_PATH	data/mock.db	SQLite database path
SEED_DATA_DIR	data/seed	JSON seed data directory
RESET_DB_ON_STARTUP	false	Reset database on startup
API Endpoints
Method	Endpoint	Description
GET	/health	Health check
GET	/mock/credentials	Get mock OAuth credentials
POST	/mock/reset	Reset database (debug mode)
GET	/services/rest/record/v1/{type}	List records
GET	/services/rest/record/v1/{type}/{id}	Get record
POST	/services/rest/record/v1/{type}	Create record
PATCH	/services/rest/record/v1/{type}/{id}	Update record
DELETE	/services/rest/record/v1/{type}/{id}	Delete record
GET	/services/rest/record/v1/{type}/{id}/{sublist}	Get sublist
Agent Configuration

python

import os

if os.environ.get('NETSUITE_ENV') == 'mock':
    config = {
        'base_url': 'http://localhost:8080',
        'account_id': 'MOCK_ACCOUNT',
        'consumer_key': 'mock_consumer_key_abc123',
        'consumer_secret': 'mock_consumer_secret_xyz789',
        'token_id': 'mock_token_id_def456',
        'token_secret': 'mock_token_secret_uvw012',
    }
else:
    # Production configuration from environment
    config = {
        'base_url': f"https://{os.environ['NETSUITE_ACCOUNT_ID']}.suitetalk.api.netsuite.com",
        ...
    }

Testing

bash

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific tests
pytest tests/test_records.py -v

Project Structure

text

netsuite-mock/
├── server.py           # Application entry point
├── config.py           # Configuration
├── auth/               # OAuth authentication
├── api/                # REST API endpoints
├── data/
│   ├── schema.sql      # Database schema
│   ├── store.py        # SQLite data store
│   ├── seed_loader.py  # JSON to SQLite loader
│   └── seed/           # JSON seed data
├── tests/              # pytest tests
└── examples/           # Example agent code

Phase 2 Roadmap

    SuiteQL query endpoint
    Additional record types
    Saved search simulation
    Custom fields support

License

MIT

text


---

## Document Complete

This concludes the **NetSuite Mock Server Build Plan (SQLite Revision)**. 

### Summary of Key Changes from Original Plan:

1. **Data Storage**: JSON files → SQLite database
2. **New Files Added**:
   - `data/schema.sql` - Database schema
   - `data/seed_loader.py` - JSON to SQLite import
3. **Simplified**:
   - Relationship resolution via SQL JOINs
   - Filtering via SQL WHERE clauses
   - No separate `relationships.py` needed (handled in store.py)
4. **Benefits**:
   - Phase 2 SuiteQL will be much easier
   - Better query capabilities
   - Standard SQL tooling for debugging

### Next Steps:

1. Review this Build Plan
2. Begin Sprint 1 implementation
3. Check off deliverables as completed
4. Test each milestone before proceeding

Would you like me to clarify any section or provide additional detail on any specific task?