NetSuite Mock Server - Design Document
Document Information
Field	Value
Project Name	NetSuite Mock Server
Version	2.0
Status	Draft
Author	AI Assistant
Created	2024
Last Updated	2024
Storage Backend	SQLite
Table of Contents

    Executive Summary
    Goals and Objectives
    System Architecture
    Component Design
    Data Model
    API Specification
    Authentication Design
    Configuration Management
    Error Handling
    Testing Strategy
    Future Enhancements (Phase 2)
    Appendices

1. Executive Summary
1.1 Purpose

This document describes the design of a mock server that simulates the NetSuite REST API. The server enables development and testing of NetSuite integration agents without requiring access to a live NetSuite environment.
1.2 Background

An AI agent team has been developed to interact with NetSuite for managing relationships and transactions. Testing this agent requires a NetSuite-compatible API endpoint. A mock server provides:

    Cost-effective testing without NetSuite licenses
    Controlled test data and scenarios
    Faster development iteration cycles
    Isolation from production data

1.3 Key Design Decision: SQLite Storage

This version uses SQLite for data storage instead of in-memory JSON structures. This decision provides:
Benefit	Description
SQL Queries	Built-in filtering, sorting, and relationship JOINs
Phase 2 Ready	SuiteQL support becomes straightforward
Persistence	Data survives server restarts
Tooling	Standard SQLite tools for debugging and inspection
Relationships	Foreign keys handle referential integrity
1.4 Scope

Phase 1 (This Document):

    REST Record API simulation
    Token-Based Authentication (structure validation)
    SQLite database with JSON seed data import
    Core record types: Customer, Vendor, Employee, Item, Sales Order, Invoice, Purchase Order, Subsidiary
    CRUD operations with relationship handling via SQL JOINs
    Transaction line items (sublists)

Phase 2 (Future):

    SuiteQL query endpoint (leveraging SQLite)
    Advanced filtering and search
    Additional record types
    Saved search simulation

1.5 Success Criteria
Criterion	Measurement
API Compatibility	Agent integration tests pass against mock
Zero Code Changes	Only environment variables change between mock and production
Relationship Integrity	JOINs correctly resolve references with refName
Developer Experience	Setup completes in under 5 minutes
Response Format	Matches NetSuite REST API structure
2. Goals and Objectives
2.1 Primary Goals
Goal	Description	Measurement
API Compatibility	Mock responses structurally identical to NetSuite	All agent tests pass
Zero Code Changes	Agent works unchanged with mock and production	Only config differs
Relationship Integrity	Records reference each other correctly	JOINs resolve properly
Developer Experience	Easy setup and operation	< 5 minute setup
Phase 2 Preparation	Architecture supports SuiteQL	SQLite enables SQL queries
2.2 Non-Goals

    Full NetSuite feature parity
    Performance matching NetSuite's scale
    User interface or web application
    Multi-tenant support
    Production deployment (development/testing only)

2.3 Constraints

    Must run locally or in a container
    Python 3.8+ compatibility
    Minimal external dependencies
    SQLite for storage (no external database server)
    Single-developer operation

3. System Architecture
3.1 High-Level Architecture

text

┌─────────────────────────────────────────────────────────────────┐
│                         AI Agent Team                            │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Agent 1   │  │   Agent 2   │  │   Agent N   │              │
│  │ (Customers) │  │  (Orders)   │  │ (Inventory) │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
│         │                │                │                      │
│         └────────────────┼────────────────┘                      │
│                          │                                       │
│                          ▼                                       │
│                 ┌─────────────────┐                              │
│                 │  NetSuite Client │                             │
│                 │  (OAuth 1.0 TBA) │                             │
│                 └────────┬────────┘                              │
└──────────────────────────┼──────────────────────────────────────┘
                           │
                           │ HTTPS (Production) / HTTP (Mock)
                           │
         ┌─────────────────┴─────────────────┐
         │                                   │
         ▼                                   ▼
┌─────────────────┐                 ┌─────────────────┐
│    NetSuite     │                 │   Mock Server   │
│   Production    │                 │   (This Project)│
│                 │                 │                 │
│ *.netsuite.com  │                 │ localhost:8080  │
└─────────────────┘                 └─────────────────┘

3.2 Mock Server Internal Architecture

text

┌────────────────────────────────────────────────────────────────────┐
│                         Mock Server                                 │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                      Flask Application                         │ │
│  │                                                                │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐   │ │
│  │  │   Routes    │  │    Auth     │  │   Error Handlers    │   │ │
│  │  │ (Blueprint) │  │ Middleware  │  │  (NetSuite format)  │   │ │
│  │  └──────┬──────┘  └──────┬──────┘  └─────────────────────┘   │ │
│  │         │                │                                    │ │
│  └─────────┼────────────────┼────────────────────────────────────┘ │
│            │                │                                      │
│            ▼                ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                        API Layer                               │ │
│  │                                                                │ │
│  │  ┌─────────────────────────────────────────────────────────┐  │ │
│  │  │                    Record API                            │  │ │
│  │  │                                                          │  │ │
│  │  │  GET    /services/rest/record/v1/{type}      List       │  │ │
│  │  │  GET    /services/rest/record/v1/{type}/{id} Get        │  │ │
│  │  │  POST   /services/rest/record/v1/{type}      Create     │  │ │
│  │  │  PATCH  /services/rest/record/v1/{type}/{id} Update     │  │ │
│  │  │  DELETE /services/rest/record/v1/{type}/{id} Delete     │  │ │
│  │  │  GET    /services/rest/record/v1/{type}/{id}/{sublist}  │  │ │
│  │  │                                                          │  │ │
│  │  └─────────────────────────────────────────────────────────┘  │ │
│  │                                                                │ │
│  └────────────────────────────┬───────────────────────────────────┘ │
│                               │                                     │
│                               ▼                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                       Data Layer                               │ │
│  │                                                                │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐   │ │
│  │  │  DataStore  │  │    Seed     │  │     Response        │   │ │
│  │  │   (CRUD)    │  │   Loader    │  │    Formatter        │   │ │
│  │  └──────┬──────┘  └──────┬──────┘  └─────────────────────┘   │ │
│  │         │                │                                    │ │
│  │         │                │                                    │ │
│  └─────────┼────────────────┼────────────────────────────────────┘ │
│            │                │                                      │
│            ▼                ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                     SQLite Database                            │ │
│  │                                                                │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │ │
│  │  │subsidiary│ │ customer │ │  vendor  │ │     employee     │  │ │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘  │ │
│  │                                                                │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │ │
│  │  │   item   │ │salesorder│ │ invoice  │ │  purchaseorder   │  │ │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘  │ │
│  │                                                                │ │
│  │  ┌──────────────────┐ ┌────────────────┐ ┌────────────────┐   │ │
│  │  │ salesorderline   │ │  invoiceline   │ │purchaseorderline│  │ │
│  │  └──────────────────┘ └────────────────┘ └────────────────┘   │ │
│  │                                                                │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                               ▲                                     │
│                               │                                     │
│                    ┌──────────┴──────────┐                         │
│                    │  data/seed/*.json   │                         │
│                    │  (Initial Import)   │                         │
│                    └─────────────────────┘                         │
│                                                                     │
└────────────────────────────────────────────────────────────────────┘

3.3 Request Flow

text

┌────────┐     ┌────────────┐     ┌────────────┐     ┌──────────┐     ┌───────────┐
│ Agent  │────▶│    Auth    │────▶│   Route    │────▶│   Data   │────▶│  SQLite   │
│Request │     │ Middleware │     │  Handler   │     │  Store   │     │  Database │
└────────┘     └────────────┘     └────────────┘     └──────────┘     └───────────┘
                    │                                      │                │
                    │                                      │                │
                    ▼                                      ▼                ▼
              ┌──────────┐                           ┌──────────┐    ┌───────────┐
              │ 401 if   │                           │ Format   │    │ SQL Query │
              │ invalid  │                           │ Response │    │ with JOIN │
              └──────────┘                           └──────────┘    └───────────┘
                                                          │
                                                          ▼
                                                    ┌───────────┐
                                                    │   JSON    │
                                                    │ Response  │
                                                    └───────────┘

3.4 Data Flow: Startup

text

┌─────────────────────────────────────────────────────────────────┐
│                         Server Startup                           │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Check Database Exists                         │
│                                                                  │
│   data/mock.db exists?                                          │
│         │                                                        │
│    ┌────┴────┐                                                  │
│    │         │                                                  │
│   Yes        No                                                 │
│    │         │                                                  │
│    ▼         ▼                                                  │
│  Skip    ┌──────────────────────────────────────────────────┐  │
│  Init    │           Initialize Database                     │  │
│    │     │                                                   │  │
│    │     │  1. Create database file                         │  │
│    │     │  2. Execute schema.sql (CREATE TABLE ...)        │  │
│    │     │  3. Load JSON seed files                         │  │
│    │     │  4. Transform and INSERT into SQLite             │  │
│    │     │                                                   │  │
│    │     └──────────────────────────────────────────────────┘  │
│    │         │                                                  │
│    └────┬────┘                                                  │
│         │                                                        │
│         ▼                                                        │
│    Server Ready                                                  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

3.5 Data Flow: JSON Seed to SQLite

text

┌─────────────────────────────────────────────────────────────────┐
│                    Seed Data Loading                             │
└─────────────────────────────────────────────────────────────────┘

  data/seed/customer.json                    SQLite customer table
  ┌─────────────────────┐                   ┌─────────────────────┐
  │ [                   │                   │ id | companyname |  │
  │   {                 │                   │    | subsidiary_id| │
  │     "id": "100",    │    Transform      │    | salesrep_id |  │
  │     "companyName":  │ ──────────────▶   ├────┼─────────────┼──┤
  │       "Acme Corp",  │                   │100 │ Acme Corp   │  │
  │     "subsidiary": { │    Flatten        │    │ 2           │  │
  │       "id": "2"     │    References     │    │ 1           │  │
  │     },              │                   └─────────────────────┘
  │     "salesRep": {   │
  │       "id": "1"     │
  │     }               │
  │   }                 │
  │ ]                   │
  └─────────────────────┘

  Reference Resolution (on READ):
  ┌─────────────────────────────────────────────────────────────┐
  │                                                              │
  │  SELECT c.*, s.name as subsidiary_name                      │
  │  FROM customer c                                             │
  │  LEFT JOIN subsidiary s ON c.subsidiary_id = s.id           │
  │  WHERE c.id = 100                                            │
  │                                                              │
  │  Result formatted as:                                        │
  │  {                                                           │
  │    "id": "100",                                              │
  │    "companyName": "Acme Corp",                               │
  │    "subsidiary": {                                           │
  │      "id": "2",                                              │
  │      "refName": "US Operations"  <── From JOIN              │
  │    }                                                         │
  │  }                                                           │
  │                                                              │
  └─────────────────────────────────────────────────────────────┘

3.6 Technology Stack
Component	Technology	Justification
Language	Python 3.8+	Matches agent development environment
Web Framework	Flask	Lightweight, simple, well-documented
Database	SQLite	Built into Python, no server needed, SQL support
Data Format	JSON (seed), SQL (runtime)	Human-editable seeds, powerful queries
Testing	pytest	Standard Python testing framework
4. Component Design
4.1 Component Overview

text

netsuite-mock/
│
├── server.py                 # Application entry point
├── config.py                 # Configuration management
├── requirements.txt          # Python dependencies
│
├── auth/
│   ├── __init__.py
│   └── tba_validator.py      # OAuth validation logic
│
├── api/
│   ├── __init__.py
│   └── record_api.py         # REST endpoint handlers
│
├── data/
│   ├── __init__.py
│   ├── schema.sql            # SQLite table definitions
│   ├── store.py              # Database operations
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
└── tests/
    ├── __init__.py
    ├── conftest.py           # pytest fixtures
    ├── test_auth.py
    ├── test_data.py
    ├── test_records.py
    └── test_compatibility.py

4.2 Component: server.py

Purpose: Application entry point and Flask application factory.

Responsibilities:

    Create and configure Flask application
    Initialize SQLite database
    Register blueprints (API routes)
    Initialize authentication middleware
    Configure error handlers
    Provide utility endpoints (health, credentials, reset)

Key Functions:

python

def create_app(config_class: Config = None) -> Flask:
    """
    Factory function to create configured Flask application.
    
    Args:
        config_class: Configuration class to use
        
    Returns:
        Configured Flask application instance
    """

def register_error_handlers(app: Flask) -> None:
    """
    Register error handlers that return NetSuite-formatted errors.
    """

Endpoints Registered:
Endpoint	Method	Description
/health	GET	Health check with database status
/mock/credentials	GET	Return mock OAuth credentials
/mock/reset	POST	Reset database to seed state (debug only)
4.3 Component: config.py

Purpose: Centralized configuration management.

Configuration Parameters:
Parameter	Type	Default	Description
SECRET_KEY	string	"dev-secret"	Flask secret key
HOST	string	"0.0.0.0"	Server bind address
PORT	integer	8080	Server port
DEBUG	boolean	True	Flask debug mode
STRICT_AUTH	boolean	False	Validate OAuth signatures
DATABASE_PATH	string	"data/mock.db"	SQLite database file path
SCHEMA_PATH	string	"data/schema.sql"	SQL schema file path
SEED_DATA_DIR	string	"data/seed"	JSON seed files directory
RESET_DB_ON_STARTUP	boolean	False	Recreate database on start

Configuration Classes:

python

class Config:
    """Base configuration"""
    
class DevelopmentConfig(Config):
    """Development - debug enabled, no strict auth"""
    
class TestingConfig(Config):
    """Testing - in-memory database, reset on start"""
    DATABASE_PATH = ':memory:'
    RESET_DB_ON_STARTUP = True
    
class ProductionConfig(Config):
    """Production-like - strict auth enabled"""

4.4 Component: auth/tba_validator.py

Purpose: Validate Token-Based Authentication headers.

Responsibilities:

    Parse OAuth Authorization headers
    Validate required OAuth parameters
    Check timestamp freshness
    Provide mock credentials
    Decorator for protecting routes

Classes and Functions:

python

class TBAValidator:
    """
    Validates NetSuite Token-Based Authentication headers.
    
    Attributes:
        strict_mode: If True, validates cryptographic signatures
        timestamp_tolerance: Maximum age of timestamp in seconds
    """
    
    MOCK_CREDENTIALS = {
        'account_id': 'MOCK_ACCOUNT',
        'consumer_key': 'mock_consumer_key_abc123',
        'consumer_secret': 'mock_consumer_secret_xyz789',
        'token_id': 'mock_token_id_def456',
        'token_secret': 'mock_token_secret_uvw012',
        'base_url': 'http://localhost:8080'
    }
    
    def validate_request(self, request) -> Tuple[bool, Optional[str]]:
        """Validate OAuth header structure."""
    
    def _parse_oauth_header(self, header: str) -> Dict[str, str]:
        """Parse OAuth header into parameter dict."""
    
    def _validate_timestamp(self, timestamp: str) -> Tuple[bool, Optional[str]]:
        """Check timestamp is within tolerance."""

def require_auth(f):
    """Decorator to require authentication on routes."""

def get_mock_credentials() -> Dict[str, str]:
    """Return mock credentials for agent configuration."""

Required OAuth Parameters:
Parameter	Description
realm	NetSuite account ID
oauth_consumer_key	Integration consumer key
oauth_token	Token ID
oauth_signature_method	Must be "HMAC-SHA256"
oauth_timestamp	Unix timestamp (within 5 min)
oauth_nonce	Unique request identifier
oauth_version	Must be "1.0"
oauth_signature	Request signature
4.5 Component: data/schema.sql

Purpose: Define SQLite database schema.

Design Principles:

    Table names are lowercase (SQLite convention)
    Foreign keys enforce referential integrity
    Indexes on frequently queried columns
    ON DELETE CASCADE for line item tables

Tables:
Table	Description	Key Relationships
subsidiary	Company subsidiaries	Self-referential (parent)
employee	Employee records	→ subsidiary, → employee (supervisor)
customer	Customer records	→ subsidiary, → employee (salesRep)
vendor	Vendor records	→ subsidiary
item	Product/service items	None
salesorder	Sales order headers	→ customer, → subsidiary
salesorderline	Sales order lines	→ salesorder (CASCADE), → item
invoice	Invoice headers	→ customer, → subsidiary, → salesorder
invoiceline	Invoice lines	→ invoice (CASCADE), → item
purchaseorder	Purchase order headers	→ vendor, → subsidiary
purchaseorderline	Purchase order lines	→ purchaseorder (CASCADE), → item

Schema Excerpt:

sql

CREATE TABLE IF NOT EXISTS customer (
    id INTEGER PRIMARY KEY,
    companyname TEXT,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    subsidiary_id INTEGER,
    salesrep_id INTEGER,
    isperson INTEGER DEFAULT 0,
    status_id TEXT,
    status_refname TEXT,
    balance REAL DEFAULT 0,
    creditlimit REAL DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (salesrep_id) REFERENCES employee(id)
);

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

4.6 Component: data/seed_loader.py

Purpose: Load JSON seed files into SQLite database.

Responsibilities:

    Read JSON seed files
    Transform nested structures to flat rows
    Handle reference fields (extract IDs)
    Insert data in correct order (dependencies first)
    Handle line items for transactions

Class:

python

class SeedLoader:
    """
    Loads seed data from JSON files into SQLite.
    
    Attributes:
        conn: SQLite connection
        seed_dir: Path to seed directory
    """
    
    LOAD_ORDER = [
        'subsidiary',   # No dependencies
        'employee',     # → subsidiary
        'customer',     # → subsidiary, employee
        'vendor',       # → subsidiary
        'item',         # No dependencies
        'salesOrder',   # → customer, subsidiary (+ lines)
        'invoice',      # → customer, subsidiary, salesOrder (+ lines)
        'purchaseOrder' # → vendor, subsidiary (+ lines)
    ]
    
    def load_all(self) -> Dict[str, int]:
        """Load all seed files in dependency order."""
    
    def load_record_type(self, record_type: str) -> int:
        """Load a single record type."""
    
    def _transform_customer(self, record: Dict) -> Dict:
        """Flatten customer JSON to table row."""
    
    def _insert_lines(self, table: str, fk: str, parent_id: str, lines: List):
        """Insert line items for a transaction."""

Transformation Example:

python

# Input JSON:
{
    "id": "100",
    "companyName": "Acme Corp",
    "subsidiary": {"id": "2"},
    "salesRep": {"id": "1"},
    "status": {"id": "13", "refName": "Active"}
}

# Transformed for INSERT:
{
    "id": 100,
    "companyname": "Acme Corp",
    "subsidiary_id": 2,
    "salesrep_id": 1,
    "status_id": "13",
    "status_refname": "Active"
}

4.7 Component: data/store.py

Purpose: SQLite database operations with NetSuite-compatible formatting.

Responsibilities:

    Database initialization
    CRUD operations
    SQL JOINs for relationship resolution
    Response formatting (flat rows → nested JSON)
    Sublist queries

Key Functions:

python

def init_db(db_path: str, schema_path: str, seed_dir: str, reset: bool = False):
    """
    Initialize SQLite database.
    
    - Creates database file if needed
    - Executes schema.sql
    - Loads seed data if tables empty
    """

def get_connection() -> sqlite3.Connection:
    """Get database connection with row factory."""

class DataStore:
    """
    SQLite-based data store with NetSuite-compatible operations.
    """
    
    def get(self, record_type: str, record_id: str) -> Optional[Dict]:
        """
        Get single record with resolved references.
        
        Uses JOINs to populate refName fields.
        """
    
    def query(self, record_type: str, filters: Dict = None,
              limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Query records with filtering and pagination.
        """
    
    def create(self, record_type: str, data: Dict) -> Dict:
        """
        Create record, handling nested references and line items.
        """
    
    def update(self, record_type: str, record_id: str, data: Dict) -> Optional[Dict]:
        """
        Update record fields.
        """
    
    def delete(self, record_type: str, record_id: str) -> bool:
        """
        Delete record (cascades to line items).
        """
    
    def get_sublist(self, record_type: str, record_id: str, 
                    sublist_id: str) -> List[Dict]:
        """
        Get line items for a transaction.
        """
    
    def _format_record(self, record_type: str, row: Dict) -> Dict:
        """
        Format database row as NetSuite-style JSON.
        
        - Converts snake_case to camelCase
        - Builds reference objects with refName
        - Adds links array
        """
    
    def _flatten_for_insert(self, data: Dict) -> Dict:
        """
        Flatten nested JSON for database INSERT.
        
        - Extracts IDs from reference objects
        - Converts camelCase to snake_case
        """

JOIN Example (Customer):

sql

SELECT 
    c.*,
    s.name as subsidiary_name,
    e.firstname as salesrep_firstname,
    e.lastname as salesrep_lastname
FROM customer c
LEFT JOIN subsidiary s ON c.subsidiary_id = s.id
LEFT JOIN employee e ON c.salesrep_id = e.id
WHERE c.id = ?

Response Formatting:

python

# Database row:
{
    'id': 100,
    'companyname': 'Acme Corp',
    'subsidiary_id': 2,
    'subsidiary_name': 'US Operations',
    'salesrep_id': 1,
    'salesrep_firstname': 'John',
    'salesrep_lastname': 'Smith'
}

# Formatted response:
{
    'id': '100',
    'links': [{'rel': 'self', 'href': '/services/rest/record/v1/customer/100'}],
    'companyName': 'Acme Corp',
    'subsidiary': {
        'id': '2',
        'refName': 'US Operations'
    },
    'salesRep': {
        'id': '1',
        'refName': 'John Smith'
    }
}

4.8 Component: api/record_api.py

Purpose: REST API endpoint handlers.

Endpoints:
Method	Path	Function	Description
GET	/{type}	list_records	List with pagination/filtering
GET	/{type}/{id}	get_record	Get single record
POST	/{type}	create_record	Create new record
PATCH	/{type}/{id}	update_record	Update existing record
DELETE	/{type}/{id}	delete_record	Delete record
GET	/{type}/{id}/{sublist}	get_sublist	Get line items

Implementation:

python

record_bp = Blueprint('record', __name__)

@record_bp.route('/<record_type>', methods=['GET'])
@require_auth
def list_records(record_type: str):
    """List records with optional filtering and pagination."""
    store = get_store()
    
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    filters = _parse_filter_expression(request.args.get('q'))
    
    records = store.query(record_type, filters=filters, 
                         limit=limit, offset=offset)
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

5. Data Model
5.1 Entity Relationship Diagram

text

                              ┌─────────────────┐
                              │   subsidiary    │
                              │─────────────────│
                              │ id (PK)         │
                              │ name            │
                    ┌────────▶│ parent_id (FK)  │◀────────┐
                    │         └────────┬────────┘         │
                    │                  │ (self-ref)       │
                    │                  └──────────────────┘
                    │
        ┌───────────┼───────────┬───────────────┬───────────────┐
        │           │           │               │               │
        ▼           ▼           ▼               ▼               ▼
┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐
│ employee  │ │ customer  │ │  vendor   │ │salesorder │ │  invoice  │
│───────────│ │───────────│ │───────────│ │───────────│ │───────────│
│ id (PK)   │ │ id (PK)   │ │ id (PK)   │ │ id (PK)   │ │ id (PK)   │
│ firstname │ │companyname│ │companyname│ │ tranid    │ │ tranid    │
│ lastname  │ │ email     │ │ email     │ │ entity_id │ │ entity_id │
│subsidiary▶│ │subsidiary▶│ │subsidiary▶│ │subsidiary▶│ │subsidiary▶│
│supervisor▶│ │ salesrep ▶│ │           │ │           │ │createdfrom│
└─────┬─────┘ └─────┬─────┘ └───────────┘ └─────┬─────┘ └─────┬─────┘
      │             │                           │             │
      │ (self-ref)  │                           │             │
      └─────────────┘                           │             │
                                                ▼             ▼
                    ┌───────────┐        ┌───────────┐ ┌───────────┐
                    │   item    │        │salesorder │ │ invoice   │
                    │───────────│        │   line    │ │   line    │
                    │ id (PK)   │◀───────│───────────│ │───────────│
                    │ itemid    │        │ id (PK)   │ │ id (PK)   │
                    │displayname│        │ order_id  │ │invoice_id │
                    │ baseprice │        │ line      │ │ line      │
                    └───────────┘        │ item_id ▶ │ │ item_id ▶ │
                          ▲              │ quantity  │ │ quantity  │
                          │              │ rate      │ │ rate      │
                          │              │ amount    │ │ amount    │
                          │              └───────────┘ └───────────┘
                          │
                    ┌─────┴─────┐
                    │purchaseorder
                    │   line    │
                    │───────────│
                    │ id (PK)   │
                    │ order_id  │
                    │ item_id ▶ │
                    └───────────┘

5.2 SQLite Table Definitions
subsidiary

sql

CREATE TABLE subsidiary (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    country TEXT,
    
    FOREIGN KEY (parent_id) REFERENCES subsidiary(id)
);

employee

sql

CREATE TABLE employee (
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

customer

sql

CREATE TABLE customer (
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

vendor

sql

CREATE TABLE vendor (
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

item

sql

CREATE TABLE item (
    id INTEGER PRIMARY KEY,
    itemid TEXT NOT NULL UNIQUE,
    displayname TEXT,
    description TEXT,
    baseprice REAL DEFAULT 0,
    cost REAL DEFAULT 0,
    itemtype TEXT,
    isinactive INTEGER DEFAULT 0
);

salesorder

sql

CREATE TABLE salesorder (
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

salesorderline

sql

CREATE TABLE salesorderline (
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

invoice

sql

CREATE TABLE invoice (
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

invoiceline

sql

CREATE TABLE invoiceline (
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

purchaseorder

sql

CREATE TABLE purchaseorder (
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

purchaseorderline

sql

CREATE TABLE purchaseorderline (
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

5.3 JSON Seed Data Format

Seed data files use NetSuite's nested JSON format for human readability. The SeedLoader transforms these into flat table rows.
Example: customer.json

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
    }
]

Example: salesOrder.json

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
    }
]

5.4 Field Mapping: JSON to SQLite
JSON Field (camelCase)	SQLite Column (snake_case)	Notes
companyName	companyname	Direct mapping
firstName	firstname	Direct mapping
subsidiary	subsidiary_id	Extract ID from object
salesRep	salesrep_id	Extract ID from object
isPerson	isperson	Boolean → Integer (0/1)
status	status_id, status_refname	Split into two columns
creditLimit	creditlimit	Direct mapping
item.items	→ salesorderline table	Separate table
6. API Specification
6.1 Base URL

text

Mock:       http://localhost:8080/services/rest/record/v1
Production: https://{accountId}.suitetalk.api.netsuite.com/services/rest/record/v1

6.2 Common Headers

Request Headers:
Header	Required	Description
Authorization	Yes	OAuth 1.0 authorization string
Content-Type	POST/PATCH	application/json
Accept	No	application/json (default)

Response Headers:
Header	Description
Content-Type	application/json
Location	Created resource URL (POST only)
6.3 Response Formats
6.3.1 Single Record Response

json

{
    "links": [
        {
            "rel": "self",
            "href": "/services/rest/record/v1/customer/100"
        }
    ],
    "id": "100",
    "companyName": "Acme Corporation",
    "email": "orders@acme.com",
    "phone": "555-1000",
    "isPerson": false,
    "balance": 1500.00,
    "creditLimit": 50000.00,
    "subsidiary": {
        "id": "2",
        "refName": "US Operations"
    },
    "salesRep": {
        "id": "1",
        "refName": "John Smith"
    },
    "status": {
        "id": "13",
        "refName": "CUSTOMER-Closed Won"
    }
}

6.3.2 List Response

json

{
    "links": [
        {
            "rel": "self",
            "href": "/services/rest/record/v1/customer"
        }
    ],
    "count": 5,
    "hasMore": false,
    "items": [
        {
            "links": [{"rel": "self", "href": "/services/rest/record/v1/customer/100"}],
            "id": "100",
            "companyName": "Acme Corporation",
            ...
        },
        ...
    ],
    "offset": 0,
    "totalResults": 5
}

6.3.3 Transaction with Line Items

json

{
    "links": [
        {
            "rel": "self",
            "href": "/services/rest/record/v1/salesOrder/1001"
        }
    ],
    "id": "1001",
    "tranId": "SO-1001",
    "tranDate": "2024-01-15",
    "total": 649.95,
    "entity": {
        "id": "100",
        "refName": "Acme Corporation"
    },
    "subsidiary": {
        "id": "2",
        "refName": "US Operations"
    },
    "status": {
        "id": "B",
        "refName": "Pending Fulfillment"
    },
    "memo": "Initial order for Q1",
    "item": {
        "links": [
            {
                "rel": "self",
                "href": "/services/rest/record/v1/salesOrder/1001/item"
            }
        ],
        "items": [
            {
                "line": 1,
                "item": {
                    "id": "500",
                    "refName": "Standard Widget"
                },
                "quantity": 5,
                "rate": 99.99,
                "amount": 499.95,
                "description": "Standard Widget"
            },
            {
                "line": 2,
                "item": {
                    "id": "502",
                    "refName": "Installation Service"
                },
                "quantity": 1,
                "rate": 150.00,
                "amount": 150.00,
                "description": "Installation Service"
            }
        ]
    }
}

6.3.4 Sublist Response

json

{
    "links": [
        {
            "rel": "self",
            "href": "/services/rest/record/v1/salesOrder/1001/item"
        }
    ],
    "items": [
        {
            "line": 1,
            "item": {
                "id": "500",
                "refName": "Standard Widget"
            },
            "quantity": 5,
            "rate": 99.99,
            "amount": 499.95,
            "description": "Standard Widget"
        }
    ],
    "totalResults": 2
}

6.3.5 Error Response

json

{
    "type": "https://www.netsuite.com/problems/record-not-found",
    "title": "Record Not Found",
    "status": 404,
    "detail": "customer with ID 999 not found",
    "o:errorDetails": [
        {
            "detail": "Record not found: customer 999"
        }
    ]
}

6.4 Endpoints
6.4.1 List Records

text

GET /services/rest/record/v1/{recordType}

Parameters:
Parameter	Location	Type	Default	Description
recordType	path	string	required	Record type name
limit	query	integer	100	Max records to return
offset	query	integer	0	Records to skip
q	query	string	-	Filter expression

Filter Expression Syntax:

text

field=value
field=value AND field2=value2

Example:

text

GET /services/rest/record/v1/customer?limit=10&offset=0&q=subsidiary_id=2

6.4.2 Get Record

text

GET /services/rest/record/v1/{recordType}/{id}

Parameters:
Parameter	Location	Type	Description
recordType	path	string	Record type name
id	path	string	Record internal ID
6.4.3 Create Record

text

POST /services/rest/record/v1/{recordType}

Request Body:

json

{
    "companyName": "New Company",
    "email": "contact@newcompany.com",
    "subsidiary": {"id": "2"},
    "salesRep": {"id": "1"}
}

Response: 201 Created with Location header
6.4.4 Update Record

text

PATCH /services/rest/record/v1/{recordType}/{id}

Request Body:

json

{
    "email": "newemail@company.com",
    "phone": "555-9999"
}

Response: 200 OK with updated record
6.4.5 Delete Record

text

DELETE /services/rest/record/v1/{recordType}/{id}

Response: 204 No Content
6.4.6 Get Sublist

text

GET /services/rest/record/v1/{recordType}/{id}/{sublistId}

Parameters:
Parameter	Location	Type	Description
recordType	path	string	Parent record type
id	path	string	Parent record ID
sublistId	path	string	Sublist identifier (e.g., "item")
6.5 HTTP Status Codes
Code	Meaning	When Used
200	OK	Successful GET, PATCH
201	Created	Successful POST
204	No Content	Successful DELETE
400	Bad Request	Invalid JSON, missing required fields
401	Unauthorized	Missing/invalid OAuth header
404	Not Found	Record doesn't exist
405	Method Not Allowed	Unsupported HTTP method
500	Internal Server Error	Unexpected error
7. Authentication Design
7.1 Overview

The mock server simulates NetSuite's Token-Based Authentication (TBA), which uses OAuth 1.0 with HMAC-SHA256 signatures.

Key Design Decision: In non-strict mode (default), the server validates header structure but does not verify cryptographic signatures. This allows agents to use real OAuth libraries without the server needing to know the secrets.
7.2 Authentication Flow

text

┌─────────────────────────────────────────────────────────────────────┐
│                           Agent Request                              │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 1. Agent OAuth Library builds Authorization header:                  │
│                                                                      │
│    Authorization: OAuth                                              │
│      realm="MOCK_ACCOUNT",                                           │
│      oauth_consumer_key="mock_consumer_key_abc123",                 │
│      oauth_token="mock_token_id_def456",                            │
│      oauth_signature_method="HMAC-SHA256",                          │
│      oauth_timestamp="1704067200",                                  │
│      oauth_nonce="a1b2c3d4e5",                                      │
│      oauth_version="1.0",                                           │
│      oauth_signature="base64_encoded_signature"                     │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 2. Mock Server Validation (Non-Strict Mode):                         │
│                                                                      │
│    ✓ Authorization header exists                                     │
│    ✓ Header starts with "OAuth "                                     │
│    ✓ realm parameter present                                         │
│    ✓ oauth_consumer_key present                                      │
│    ✓ oauth_token present                                             │
│    ✓ oauth_signature_method = "HMAC-SHA256"                         │
│    ✓ oauth_timestamp within 5 minutes                                │
│    ✓ oauth_nonce present                                             │
│    ✓ oauth_version = "1.0"                                           │
│    ✓ oauth_signature present                                         │
│                                                                      │
│    ✗ Signature value NOT cryptographically verified                  │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                       ┌────────────┴────────────┐
                       │                         │
                       ▼                         ▼
               ┌───────────────┐        ┌───────────────┐
               │    Valid      │        │   Invalid     │
               │               │        │               │
               │ Continue to   │        │ Return 401    │
               │ route handler │        │ Unauthorized  │
               └───────────────┘        └───────────────┘

7.3 Mock Credentials
Parameter	Mock Value
Account ID (realm)	MOCK_ACCOUNT
Consumer Key	mock_consumer_key_abc123
Consumer Secret	mock_consumer_secret_xyz789
Token ID	mock_token_id_def456
Token Secret	mock_token_secret_uvw012
Base URL	http://localhost:8080
7.4 Agent Configuration Example

python

import os

def get_netsuite_config():
    """Get configuration based on environment."""
    env = os.environ.get('NETSUITE_ENV', 'mock')
    
    if env == 'production':
        return {
            'base_url': f"https://{os.environ['NETSUITE_ACCOUNT_ID']}.suitetalk.api.netsuite.com",
            'account_id': os.environ['NETSUITE_ACCOUNT_ID'],
            'consumer_key': os.environ['NETSUITE_CONSUMER_KEY'],
            'consumer_secret': os.environ['NETSUITE_CONSUMER_SECRET'],
            'token_id': os.environ['NETSUITE_TOKEN_ID'],
            'token_secret': os.environ['NETSUITE_TOKEN_SECRET'],
        }
    else:
        return {
            'base_url': os.environ.get('NETSUITE_BASE_URL', 'http://localhost:8080'),
            'account_id': 'MOCK_ACCOUNT',
            'consumer_key': 'mock_consumer_key_abc123',
            'consumer_secret': 'mock_consumer_secret_xyz789',
            'token_id': 'mock_token_id_def456',
            'token_secret': 'mock_token_secret_uvw012',
        }

8. Configuration Management
8.1 Environment Variables
Variable	Default	Description
SECRET_KEY	dev-secret-key	Flask secret key
NETSUITE_MOCK_HOST	0.0.0.0	Server bind address
NETSUITE_MOCK_PORT	8080	Server port
NETSUITE_MOCK_DEBUG	true	Enable Flask debug mode
STRICT_AUTH	false	Validate OAuth signatures
DATABASE_PATH	data/mock.db	SQLite database file
SCHEMA_PATH	data/schema.sql	SQL schema file
SEED_DATA_DIR	data/seed	JSON seed data directory
RESET_DB_ON_STARTUP	false	Recreate database on start
FLASK_ENV	development	Flask environment
8.2 Configuration Classes

python

class Config:
    """Base configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')
    HOST = os.environ.get('NETSUITE_MOCK_HOST', '0.0.0.0')
    PORT = int(os.environ.get('NETSUITE_MOCK_PORT', 8080))
    DEBUG = os.environ.get('NETSUITE_MOCK_DEBUG', 'true').lower() == 'true'
    STRICT_AUTH = os.environ.get('STRICT_AUTH', 'false').lower() == 'true'
    DATABASE_PATH = os.environ.get('DATABASE_PATH', 'data/mock.db')
    SCHEMA_PATH = os.environ.get('SCHEMA_PATH', 'data/schema.sql')
    SEED_DATA_DIR = os.environ.get('SEED_DATA_DIR', 'data/seed')
    RESET_DB_ON_STARTUP = os.environ.get('RESET_DB_ON_STARTUP', 'false').lower() == 'true'

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    STRICT_AUTH = False

class TestingConfig(Config):
    """Testing configuration - in-memory database"""
    TESTING = True
    DEBUG = True
    STRICT_AUTH = False
    DATABASE_PATH = ':memory:'
    RESET_DB_ON_STARTUP = True

class ProductionConfig(Config):
    """Production-like configuration"""
    DEBUG = False
    STRICT_AUTH = True

8.3 File Locations

text

netsuite-mock/
├── data/
│   ├── mock.db          # SQLite database (gitignored)
│   ├── schema.sql       # Table definitions
│   └── seed/            # JSON seed files
│       ├── subsidiary.json
│       ├── employee.json
│       ├── customer.json
│       ├── vendor.json
│       ├── item.json
│       ├── salesOrder.json
│       ├── invoice.json
│       └── purchaseOrder.json

9. Error Handling
9.1 Error Response Format

All errors follow NetSuite's standard error format:

json

{
    "type": "https://www.netsuite.com/problems/{error-type}",
    "title": "Human Readable Title",
    "status": 400,
    "detail": "Detailed error message",
    "o:errorDetails": [
        {
            "detail": "Specific error detail",
            "o:errorCode": "OPTIONAL_ERROR_CODE"
        }
    ]
}

9.2 Error Types
HTTP Status	Type Suffix	Title	Causes
400	invalid-request	Invalid Request	Malformed JSON, missing fields
401	unauthorized	Unauthorized	Missing/invalid OAuth
404	record-not-found	Record Not Found	ID doesn't exist
404	sublist-not-found	Sublist Not Found	Invalid sublist name
405	method-not-allowed	Method Not Allowed	Wrong HTTP method
500	internal-error	Internal Server Error	Unexpected error
9.3 Error Handler Implementation

python

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'type': 'https://www.netsuite.com/problems/not-found',
        'title': 'Not Found',
        'status': 404,
        'detail': 'The requested resource was not found',
        'o:errorDetails': [{'detail': 'Resource not found'}]
    }), 404

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({
        'type': 'https://www.netsuite.com/problems/unauthorized',
        'title': 'Unauthorized',
        'status': 401,
        'detail': 'Invalid or missing authentication credentials',
        'o:errorDetails': [{'detail': str(error.description)}]
    }), 401

10. Testing Strategy
10.1 Test Categories
Category	Purpose	Location
Unit Tests	Test individual functions	tests/test_*.py
API Tests	Test endpoint behavior	tests/test_records.py
Auth Tests	Test authentication	tests/test_auth.py
Data Tests	Test SQLite operations	tests/test_data.py
Compatibility Tests	Verify NetSuite format	tests/test_compatibility.py
Integration Tests	End-to-end workflows	tests/test_integration.py
10.2 Test Configuration

python

# tests/conftest.py

@pytest.fixture
def app():
    """Create application with in-memory database."""
    class TempTestConfig(Testing Config):
        DATABASE_PATH = ':memory:'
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
    """Generate valid OAuth headers."""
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

10.3 Test Examples
Authentication Tests

python

class TestAuthentication:
    """Tests for OAuth authentication."""
    
    def test_missing_auth_header_returns_401(self, client):
        """Request without Authorization should fail."""
        response = client.get('/services/rest/record/v1/customer')
        assert response.status_code == 401
    
    def test_invalid_auth_scheme_returns_401(self, client):
        """Non-OAuth auth should fail."""
        response = client.get(
            '/services/rest/record/v1/customer',
            headers={'Authorization': 'Bearer token123'}
        )
        assert response.status_code == 401
    
    def test_expired_timestamp_returns_401(self, client):
        """Expired timestamp should fail."""
        old_timestamp = str(int(time.time()) - 600)
        headers = {
            'Authorization': f'OAuth realm="MOCK_ACCOUNT",...,oauth_timestamp="{old_timestamp}",...'
        }
        response = client.get('/services/rest/record/v1/customer', headers=headers)
        assert response.status_code == 401
    
    def test_valid_auth_succeeds(self, client, auth_headers):
        """Valid OAuth should succeed."""
        response = client.get('/services/rest/record/v1/customer', headers=auth_headers)
        assert response.status_code == 200

Data Layer Tests

python

class TestDataStore:
    """Tests for SQLite data store."""
    
    def test_get_existing_record(self, app):
        """Should return record with resolved references."""
        from data.store import get_store
        store = get_store()
        
        customer = store.get('customer', '100')
        
        assert customer is not None
        assert customer['id'] == '100'
        assert 'subsidiary' in customer
        assert 'refName' in customer['subsidiary']
    
    def test_query_with_filter(self, app):
        """Should filter records by field value."""
        from data.store import get_store
        store = get_store()
        
        results = store.query('customer', filters={'companyname': 'Acme Corporation'})
        
        assert len(results) >= 1
        assert all(r['companyName'] == 'Acme Corporation' for r in results)
    
    def test_create_with_lines(self, app):
        """Should create transaction with line items."""
        from data.store import get_store
        store = get_store()
        
        order = store.create('salesOrder', {
            'tranId': 'SO-TEST',
            'entity': {'id': '100'},
            'subsidiary': {'id': '2'},
            'item': {
                'items': [
                    {'line': 1, 'item': {'id': '500'}, 'quantity': 2, 'rate': 99.99, 'amount': 199.98}
                ]
            }
        })
        
        assert 'id' in order
        assert len(order['item']['items']) == 1
    
    def test_delete_cascades_lines(self, app):
        """Deleting transaction should delete line items."""
        from data.store import get_store, get_connection
        store = get_store()
        
        # Create and delete
        order = store.create('salesOrder', {...})
        order_id = order['id']
        store.delete('salesOrder', order_id)
        
        # Verify lines deleted
        conn = get_connection()
        cursor = conn.execute(
            'SELECT COUNT(*) FROM salesorderline WHERE salesorder_id = ?',
            (order_id,)
        )
        assert cursor.fetchone()[0] == 0

API Compatibility Tests

python

class TestResponseFormat:
    """Tests for NetSuite API compatibility."""
    
    def test_list_response_structure(self, client, auth_headers):
        """List response should have required fields."""
        response = client.get('/services/rest/record/v1/customer', headers=auth_headers)
        data = response.get_json()
        
        assert 'links' in data
        assert 'count' in data
        assert 'hasMore' in data
        assert 'items' in data
        assert 'offset' in data
        assert 'totalResults' in data
        
        assert isinstance(data['hasMore'], bool)
        assert isinstance(data['items'], list)
    
    def test_record_has_links(self, client, auth_headers):
        """Record should have links array."""
        response = client.get('/services/rest/record/v1/customer/100', headers=auth_headers)
        data = response.get_json()
        
        assert 'links' in data
        assert any(link['rel'] == 'self' for link in data['links'])
    
    def test_reference_has_refname(self, client, auth_headers):
        """Reference fields should have id and refName."""
        response = client.get('/services/rest/record/v1/customer/100', headers=auth_headers)
        data = response.get_json()
        
        if 'subsidiary' in data:
            assert 'id' in data['subsidiary']
            assert 'refName' in data['subsidiary']
    
    def test_error_format(self, client, auth_headers):
        """Errors should match NetSuite format."""
        response = client.get('/services/rest/record/v1/customer/99999', headers=auth_headers)
        data = response.get_json()
        
        assert 'type' in data
        assert 'title' in data
        assert 'status' in data
        assert 'detail' in data
        assert 'o:errorDetails' in data

10.4 Running Tests

bash

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_records.py

# Run specific test class
pytest tests/test_records.py::TestGetRecord

# Run with coverage
pytest --cov=. --cov-report=html

# Run and stop on first failure
pytest -x

11. Future Enhancements (Phase 2)
11.1 SuiteQL Support

With SQLite as the backend, SuiteQL support becomes straightforward:

text

POST /services/rest/query/v1/suiteql

Request:

json

{
    "q": "SELECT id, companyName, email FROM customer WHERE balance > 1000"
}

Implementation Approach:

    Parse incoming SuiteQL query
    Map NetSuite table/field names to SQLite equivalents
    Execute against SQLite database
    Format results as NetSuite response

Table Name Mapping:
NetSuite Table	SQLite Table
customer	customer
transaction	salesorder, invoice, purchaseorder
transactionLine	salesorderline, invoiceline, etc.
11.2 Additional Record Types
Record Type	Priority	Notes
Contact	High	Related to customer
Opportunity	High	Sales pipeline
Item Fulfillment	Medium	Shipping
Item Receipt	Medium	Receiving
Journal Entry	Medium	Accounting
Payment	Medium	AR/AP
Credit Memo	Low	Returns
Custom Records	Low	Requires schema extension
11.3 Advanced Features
Feature	Description	Complexity
Saved Searches	Pre-defined queries	Medium
Workflows	State machine simulation	High
Custom Fields	Dynamic schema extension	Medium
File Attachments	Mock file cabinet	Low
Transformations	Create invoice from SO	Medium
Bulk Operations	Multi-record updates	Low
11.4 Operational Improvements
Improvement	Description
Docker Support	Containerized deployment
Admin UI	Web interface for data management
Request Logging	Detailed request/response logs
Performance Metrics	Response time tracking
Data Import/Export	Backup and restore
12. Appendices
Appendix A: Quick Start Guide

bash

# 1. Clone and setup
git clone <repository>
cd netsuite-mock
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Start server
python server.py

# 3. Verify
curl http://localhost:8080/health

# 4. Get credentials
curl http://localhost:8080/mock/credentials

# 5. Test API (with auth)
curl -H "Authorization: OAuth realm=\"MOCK_ACCOUNT\",oauth_consumer_key=\"mock_consumer_key_abc123\",oauth_token=\"mock_token_id_def456\",oauth_signature_method=\"HMAC-SHA256\",oauth_timestamp=\"$(date +%s)\",oauth_nonce=\"test\",oauth_version=\"1.0\",oauth_signature=\"sig\"" \
  http://localhost:8080/services/rest/record/v1/customer

Appendix B: SQLite Commands

bash

# Open database
sqlite3 data/mock.db

# List tables
.tables

# Show schema
.schema customer

# Query data
SELECT * FROM customer LIMIT 5;

# Show with headers
.headers on
.mode column
SELECT id, companyname, email FROM customer;

# Check foreign keys
PRAGMA foreign_key_list(salesorderline);

# Export to SQL
.output backup.sql
.dump
.output stdout

# Import from SQL
.read backup.sql

Appendix C: curl Command Reference

bash

# Set auth variable
export AUTH='Authorization: OAuth realm="MOCK_ACCOUNT",oauth_consumer_key="mock_consumer_key_abc123",oauth_token="mock_token_id_def456",oauth_signature_method="HMAC-SHA256",oauth_timestamp="'$(date +%s)'",oauth_nonce="n'$$'",oauth_version="1.0",oauth_signature="sig"'

# Health check
curl http://localhost:8080/health | jq

# Get credentials
curl http://localhost:8080/mock/credentials | jq

# List customers
curl -H "$AUTH" http://localhost:8080/services/rest/record/v1/customer | jq

# Get single customer
curl -H "$AUTH" http://localhost:8080/services/rest/record/v1/customer/100 | jq

# Create customer
curl -X POST -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"companyName":"Test Co","email":"test@test.com","subsidiary":{"id":"2"}}' \
  http://localhost:8080/services/rest/record/v1/customer | jq

# Update customer
curl -X PATCH -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"phone":"555-1234"}' \
  http://localhost:8080/services/rest/record/v1/customer/100 | jq

# Delete customer
curl -X DELETE -H "$AUTH" \
  http://localhost:8080/services/rest/record/v1/customer/100

# Get sales order with lines
curl -H "$AUTH" http://localhost:8080/services/rest/record/v1/salesOrder/1001 | jq

# Get line items only
curl -H "$AUTH" http://localhost:8080/services/rest/record/v1/salesOrder/1001/item | jq

# Reset database
curl -X POST http://localhost:8080/mock/reset | jq

Appendix D: Troubleshooting
Server Won't Start

bash

# Check Python version
python --version  # Need 3.8+

# Check dependencies
pip install -r requirements.txt

# Check port availability
lsof -i :8080  # macOS/Linux
netstat -an | findstr 8080  # Windows

# Try different port
NETSUITE_MOCK_PORT=9000 python server.py

401 Unauthorized

    Check Authorization header format starts with "OAuth "
    Verify all required parameters present
    Check timestamp is current (within 5 minutes)
    Get correct credentials from /mock/credentials

404 Not Found

    Check record type spelling (case-sensitive: salesOrder not salesorder)
    Verify record exists: check seed data or list records first
    Check URL path format

Database Issues

bash

# Reset database
rm data/mock.db
python server.py  # Will recreate

# Or via API
curl -X POST http://localhost:8080/mock/reset

# Check database integrity
sqlite3 data/mock.db "PRAGMA integrity_check;"

Appendix E: Glossary
Term	Definition
TBA	Token-Based Authentication - NetSuite's OAuth 1.0 implementation
SuiteQL	NetSuite's SQL-like query language
Internal ID	Numeric identifier for records in NetSuite
Sublist	Child records embedded within a parent (e.g., order lines)
Record Type	Category of data in NetSuite (e.g., customer, salesOrder)
Reference Field	Field that links to another record
refName	Display name for a referenced record
tranId	Transaction identifier (e.g., SO-1001, INV-2001)
Appendix F: NetSuite Documentation References

    REST API Overview: https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/chapter_1540391670.html
    Record API: https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_1545222128.html
    Authentication: https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_1534941088.html
    SuiteQL: https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_156257770590.html
    Record Types: https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/chapter_N3255441.html

Appendix G: Project File Listing

text

netsuite-mock/
├── server.py                    # Application entry point
├── config.py                    # Configuration classes
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
├── .gitignore                   # Git ignore rules
│
├── auth/
│   ├── __init__.py              # Module exports
│   └── tba_validator.py         # OAuth validation
│
├── api/
│   ├── __init__.py              # Module exports
│   └── record_api.py            # REST API endpoints
│
├── data/
│   ├── __init__.py              # Module exports
│   ├── schema.sql               # SQLite table definitions
│   ├── store.py                 # Database operations
│   ├── seed_loader.py           # JSON to SQLite import
│   ├── mock.db                  # SQLite database (gitignored)
│   └── seed/
│       ├── subsidiary.json      # Subsidiary seed data
│       ├── employee.json        # Employee seed data
│       ├── customer.json        # Customer seed data
│       ├── vendor.json          # Vendor seed data
│       ├── item.json            # Item seed data
│       ├── salesOrder.json      # Sales order seed data
│       ├── invoice.json         # Invoice seed data
│       └── purchaseOrder.json   # Purchase order seed data
│
├── examples/
│   ├── agent_config.py          # Agent configuration example
│   └── simple_agent.py          # Simple agent example
│
├── scripts/
│   ├── setup.sh                 # Setup script
│   └── reset_db.sh              # Database reset script
│
└── tests/
    ├── __init__.py
    ├── conftest.py              # pytest fixtures
    ├── test_server.py           # Server tests
    ├── test_auth.py             # Authentication tests
    ├── test_data.py             # Data layer tests
    ├── test_records.py          # API endpoint tests
    ├── test_compatibility.py    # Format compatibility tests
    └── test_integration.py      # End-to-end tests

Document Revision History
Version	Date	Author	Changes
1.0	2024	AI Assistant	Initial design document (JSON storage)
2.0	2024	AI Assistant	Revised for SQLite storage backend
Summary of Changes from Version 1.0
Area	Version 1.0	Version 2.0
Storage	In-memory JSON	SQLite database
Data Files	JSON (runtime)	JSON (seed) → SQLite (runtime)
Querying	Manual Python filtering	SQL queries
Relationships	Manual resolution	SQL JOINs
Persistence	Lost on restart	Persisted in mock.db
New Components	-	schema.sql, seed_loader.py
Removed Components	relationships.py	Merged into store.py
Phase 2 Impact	Need SQL parser	Pass-through to SQLite

End of Design Document