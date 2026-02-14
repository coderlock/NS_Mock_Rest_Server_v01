# NetSuite Mock Server

A mock server that simulates the NetSuite REST API for testing AI agent integrations without requiring a live NetSuite environment.

## Features

- **REST Record API** - Full CRUD operations for 8 core record types
- **SQLite Storage** - Persistent data with SQL query support
- **OAuth 1.0 Authentication** - Structure validation (signature verification disabled by default)
- **8 Record Types** - Customer, Vendor, Employee, Item, Sales Order, Invoice, Purchase Order, Subsidiary
- **Relationship Resolution** - Automatic refName population via SQL JOINs
- **Line Items** - Full sublist support for transactions
- **Zero Code Changes** - Same agent code works with mock and production
- **Structured Logging** - Configurable logging levels for debugging

## Quick Start

### 1. Setup Virtual Environment

```powershell
# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Windows CMD)
.\venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Server

```powershell
# Use virtual environment Python directly
.\venv\Scripts\python.exe server.py

# Or activate first, then run
.\venv\Scripts\Activate.ps1
python server.py
```

### 3. Test

```powershell
#Check health
curl http://localhost:8080/health

# Get mock credentials
curl http://localhost:8080/mock/credentials

# Run tests  
pytest -v
```

## Configuration

Create a `.env` file based on `.env.example`:

```env
# Server Settings
NETSUITE_MOCK_HOST=0.0.0.0
NETSUITE_MOCK_PORT=8080
NETSUITE_MOCK_DEBUG=true

# Database
DATABASE_PATH=data/mock.db
SEED_DATA_DIR=data/seed
SCHEMA_PATH=data/schema.sql
RESET_DB_ON_STARTUP=false

# Logging
LOG_LEVEL=INFO
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `NETSUITE_MOCK_PORT` | 8080 | Server port |
| `NETSUITE_MOCK_DEBUG` | true | Enable debug mode |
| `DATABASE_PATH` | data/mock.db | SQLite database path |
| `SEED_DATA_DIR` | data/seed | JSON seed data directory |
| `RESET_DB_ON_STARTUP` | false | Reset database on startup |
| `STRICT_AUTH` | false | Enable full OAuth signature verification |
| `LOG_LEVEL` | INFO | Logging level (DEBUG, INFO, WARNING, ERROR) |

## API Endpoints

### System Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/mock/credentials` | Get mock OAuth credentials |
| POST | `/mock/reset` | Reset database (debug mode only) |

### Record API Endpoints

Base path: `/services/rest/record/v1`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/{type}` | List records |
| GET | `/{type}/{id}` | Get record by ID |
| POST | `/{type}` | Create record |
| PATCH | `/{type}/{id}` | Update record |
| DELETE | `/{type}/{id}` | Delete record |
| GET | `/{type}/{id}/{sublist}` | Get sublist (e.g., line items) |

### Supported Record Types

- `subsidiary` - Company subsidiaries
- `employee` - Employees
- `customer` - Customers
- `vendor` - Vendors
- `item` - Inventory items
- `salesOrder` - Sales orders (with line items)
- `invoice` - Invoices (with line items)
- `purchaseOrder` - Purchase orders (with line items)

## Agent Configuration

To use with your NetSuite integration agent:

```python
import os

# Set environment to use mock
os.environ['NETSUITE_ENV'] = 'mock'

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
    # Production configuration
    config = {
        'base_url': f"https://{os.environ['NETSUITE_ACCOUNT_ID']}.suitetalk.api.netsuite.com",
        'account_id': os.environ['NETSUITE_ACCOUNT_ID'],
        'consumer_key': os.environ['NETSUITE_CONSUMER_KEY'],
        'consumer_secret': os.environ['NETSUITE_CONSUMER_SECRET'],
        'token_id': os.environ['NETSUITE_TOKEN_ID'],
        'token_secret': os.environ['NETSUITE_TOKEN_SECRET'],
    }
```

## Testing

```powershell
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_records.py -v

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test
pytest tests/test_data.py::TestDataStoreGet::test_get_existing_customer -v
```

## Project Structure

```
NS_Mock_Rest_Server/
├── server.py              # Application entry point
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variable template
├── .gitignore
├── README.md
│
├── auth/                  # OAuth authentication
│   ├── __init__.py
│   └── tba_validator.py  # OAuth 1.0 TBA validator
│
├── api/                   # REST API endpoints
│   ├── __init__.py
│   └── record_api.py     # Record CRUD endpoints
│
├── data/                  # Data layer
│   ├── __init__.py
│   ├── schema.sql        # Database schema
│   ├── store.py          # SQLite data store
│   ├── seed_loader.py    # JSON to SQLite loader
│   └── seed/             # Seed data (JSON files)
│       ├── subsidiary.json
│       ├── employee.json
│       ├── customer.json
│       ├── vendor.json
│       ├── item.json
│       ├── salesOrder.json
│       ├── invoice.json
│       └── purchaseOrder.json
│
├── docs/                  # Documentation
│   ├── BUILDPLAN_PHASE1.MD
│   ├── DESIGNDOC.MD
│   └── PARKING_LOT.md
│
└── tests/                 # Test suite
    ├── __init__.py
    ├── conftest.py       # pytest fixtures
    ├── test_server.py    # Server tests
    ├── test_auth.py      # Authentication tests
    ├── test_data.py      # Data layer tests
    └── test_records.py   # API endpoint tests
```

## Development

### Adding Seed Data

Edit the JSON files in `data/seed/` and restart the server (or use `/mock/reset`):

```json
// data/seed/customer.json
[
    {
        "id": "100",
        "companyName": "Acme Corporation",
        "email": "orders@acme.com",
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "1"}
    }
]
```

### Database Management

```powershell
# View database
sqlite3 data/mock.db

# Within sqlite3:
.tables          # List tables
.schema customer # View schema
SELECT * FROM customer LIMIT 5;  # Query data
.quit            # Exit
```

### Reset Database

```powershell
# Via API (debug mode only)
curl -X POST http://localhost:8080/mock/reset

# Or delete the database file
Remove-Item data/mock.db
# Restart server to recreate
```

## Phase 2 Roadmap

See [PARKING_LOT.md](docs/PARKING_LOT.md) for future enhancements:

- Input validation with friendly error messages
- Explicit transaction handling
- Enhanced health check with database status
- SuiteQL query endpoint
- Additional record types
- Saved search simulation
- Custom fields support
- Docker deployment

## Troubleshooting

### Virtual Environment Issues

```powershell
# If activation fails
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Test if virtual environment is active
python -c "import sys; print(sys.prefix)"
# Should show path to venv folder
```

### Port Already in Use

```powershell
# Change port in .env
NETSUITE_MOCK_PORT=8081

# Or set environment variable
$env:NETSUITE_MOCK_PORT=8081
python server.py
```

### Database Locked

```powershell
# Stop all server instances
# Then reset database
Remove-Item data/mock.db
```

## Testing with curl

```powershell
# Set auth header
$timestamp = [int][double]::Parse((Get-Date -UFormat %s))
$auth = "OAuth realm=`"MOCK_ACCOUNT`",oauth_consumer_key=`"mock_consumer_key_abc123`",oauth_token=`"mock_token_id_def456`",oauth_signature_method=`"HMAC-SHA256`",oauth_timestamp=`"$timestamp`",oauth_nonce=`"testnonce`",oauth_version=`"1.0`",oauth_signature=`"testsig`""

# List customers
curl -H "Authorization: $auth" http://localhost:8080/services/rest/record/v1/customer

# Get  specific customer
curl -H "Authorization: $auth" http://localhost:8080/services/rest/record/v1/customer/100

# Create customer
curl -H "Authorization: $auth" -H "Content-Type: application/json" -X POST -d "{\"companyName\":\"Test Corp\",\"subsidiary\":{\"id\":\"2\"}}" http://localhost:8080/services/rest/record/v1/customer
```

## License

MIT

## Support

For issues or questions, please refer to:
- [Build Plan](docs/BUILDPLAN_PHASE1.MD)
- [Design Document](docs/DESIGNDOC.MD)
- [Parking Lot](docs/PARKING_LOT.md)

---

**NetSuite Mock Server Phase 1** - Built with Python 3.11, Flask, and SQLite
