NetSuite Mock Server - Phase 2 Build Plan
Document Information
Field	Value
Project Name	NetSuite Mock Server - Phase 2
Version	1.0
Status	Draft
Created	2024

Prerequisites	Phase 1 Complete

Table of Contents

    Executive Summary
    Phase 2 Goals & Success Criteria
    Feature 1: SuiteQL Query Endpoint
    Feature 2: Advanced Filtering
    Feature 3: Additional Record Types
    Feature 4: Saved Search Simulation
    Implementation Phases
    File Structure Changes
    Testing Strategy
    Risk Assessment & Mitigations

1. Executive Summary
1.1 Purpose

This document provides a detailed implementation plan for Phase 2 of the NetSuite Mock Server. Phase 2 extends the mock server with SuiteQL support, advanced filtering capabilities, additional record types, and saved search simulation.

1.2 Key Deliverables
    Deliverable	            Description	                                                    Priority
    SuiteQL Endpoint	    /services/rest/query/v1/suiteql POST endpoint	                Critical
    Advanced Filtering	    Enhanced query parameter parsing with operators	                High
    Additional Record Types	Contact, Opportunity, Item Fulfillment, Payment, Journal Entry	High
    Saved Search Simulation	Pre-defined and executable saved searches                       Medium

1.3 Architecture Impact

Phase 2 leverages the SQLite decision from Phase 1, making SuiteQL implementation straightforward by passing queries (with translation) directly to the SQLite engine.

text

┌─────────────────────────────────────────────────────────────────┐
│                     Phase 2 Architecture                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │  Record API  │    │  SuiteQL API │    │ Search API   │      │
│  │  (Phase 1)   │    │  (NEW)       │    │ (NEW)        │      │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘      │
│         │                   │                   │               │
│         └───────────────────┼───────────────────┘               │
│                             ▼                                   │
│                   ┌──────────────────┐                         │
│                   │  Query Translator │ (NEW)                  │
│                   │  - Table mapping  │                         │
│                   │  - Field mapping  │                         │
│                   │  - SQL validation │                         │
│                   └────────┬─────────┘                         │
│                            ▼                                    │
│                   ┌──────────────────┐                         │
│                   │  SQLite Database │                         │
│                   │  (Phase 1)       │                         │
│                   └──────────────────┘                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

2. Phase 2 Goals & Success Criteria

2.1 Goals
Goal	Description	Measurement
SuiteQL Compatibility	Mock server accepts and executes SuiteQL queries	Agent SuiteQL tests pass
Query Flexibility	Support common SQL operations (SELECT, WHERE, JOIN, ORDER BY)	90% of agent queries work
Extended Record Coverage	Support additional record types used by agents	All required types available
Search Capability	Simulate NetSuite saved searches	Search execution returns expected results

2.2 Success Criteria

    SuiteQL endpoint returns correctly formatted results
    Table/field name translation handles NetSuite naming conventions
    All high-priority record types implemented with relationships
    Saved searches can be listed and executed
    All existing Phase 1 tests continue to pass
    New Phase 2 features have >80% test coverage

2.3 Non-Goals (Phase 2)

    Real-time data synchronization
    Full SuiteQL syntax support (focus on common patterns)
    Custom record type creation at runtime
    Workflow/state machine simulation
    Multi-currency support

3. Feature 1: SuiteQL Query Endpoint
3.1 Overview

SuiteQL is NetSuite's SQL-like query language. Since Phase 1 uses SQLite, we can translate SuiteQL queries to SQLite-compatible SQL and execute them directly.
3.2 Endpoint Specification
3.2.1 Request

text

POST /services/rest/query/v1/suiteql
Content-Type: application/json
Authorization: OAuth ...
Prefer: transient (optional)

Request Body:

json

{
    "q": "SELECT id, companyName, email FROM customer WHERE balance > 1000 ORDER BY companyName"
}

3.2.2 Response (Success)

json

{
    "links": [
        {
            "rel": "self",
            "href": "/services/rest/query/v1/suiteql"
        }
    ],
    "count": 3,
    "hasMore": false,
    "items": [
        {
            "id": "100",
            "companyname": "Acme Corporation",
            "email": "orders@acme.com"
        },
        {
            "id": "102",
            "companyname": "Global Industries",
            "email": "contact@global.com"
        }
    ],
    "offset": 0,
    "totalResults": 3
}

3.2.3 Response (Error)

json

{
    "type": "https://www.netsuite.com/problems/invalid-query",
    "title": "Invalid SuiteQL Query",
    "status": 400,
    "detail": "Syntax error at position 45: unexpected token 'FORM'",
    "o:errorDetails": [
        {
            "detail": "Did you mean 'FROM'?",
            "o:errorCode": "INVALID_SEARCH_QUERY"
        }
    ]
}

3.3 Component: api/suiteql_api.py

Purpose: Handle SuiteQL query requests.

python

# api/suiteql_api.py

from flask import Blueprint, request, jsonify
from auth.tba_validator import require_auth
from data.suiteql_executor import SuiteQLExecutor

suiteql_bp = Blueprint('suiteql', __name__)

@suiteql_bp.route('/suiteql', methods=['POST'])
@require_auth
def execute_suiteql():
    """
    Execute a SuiteQL query against the mock database.
    
    Request Body:
        {"q": "SELECT ... FROM ... WHERE ..."}
    
    Query Parameters:
        limit (int): Maximum rows to return (default: 1000)
        offset (int): Rows to skip (default: 0)
    
    Returns:
        JSON response with query results
    """
    data = request.get_json()
    
    if not data or 'q' not in data:
        return _error_response(
            'missing-query',
            'Missing Query',
            400,
            'Request body must contain "q" field with SuiteQL query'
        )
    
    query = data['q']
    limit = request.args.get('limit', 1000, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    executor = SuiteQLExecutor()
    
    try:
        result = executor.execute(query, limit=limit, offset=offset)
        return jsonify(result)
    except SuiteQLSyntaxError as e:
        return _error_response(
            'invalid-query',
            'Invalid SuiteQL Query',
            400,
            str(e)
        )
    except SuiteQLSecurityError as e:
        return _error_response(
            'forbidden-query',
            'Query Not Permitted',
            403,
            str(e)
        )

def _error_response(error_type, title, status, detail):
    """Format error response in NetSuite style."""
    return jsonify({
        'type': f'https://www.netsuite.com/problems/{error_type}',
        'title': title,
        'status': status,
        'detail': detail,
        'o:errorDetails': [{'detail': detail}]
    }), status

3.4 Component: data/suiteql_executor.py

Purpose: Parse, translate, and execute SuiteQL queries.

python

# data/suiteql_executor.py

import re
import sqlite3
from typing import Dict, List, Any, Optional, Tuple
from data.store import get_connection

class SuiteQLSyntaxError(Exception):
    """Raised for invalid SuiteQL syntax."""
    pass

class SuiteQLSecurityError(Exception):
    """Raised for potentially dangerous queries."""
    pass

class SuiteQLExecutor:
    """
    Executes SuiteQL queries against SQLite database.
    
    Responsibilities:
    - Parse and validate SuiteQL queries
    - Translate NetSuite table/field names to SQLite equivalents
    - Execute queries safely
    - Format results
    """
    
    # NetSuite table name -> SQLite table name
    TABLE_MAPPING = {
        'customer': 'customer',
        'vendor': 'vendor',
        'employee': 'employee',
        'item': 'item',
        'subsidiary': 'subsidiary',
        'transaction': None,  # Special handling required
        'transactionline': None,  # Special handling required
        'salesorder': 'salesorder',
        'invoice': 'invoice',
        'purchaseorder': 'purchaseorder',
        'contact': 'contact',
        'opportunity': 'opportunity',
        'entity': None,  # Union of customer/vendor/employee
    }
    
    # Transaction type mapping (for 'transaction' table queries)
    TRANSACTION_TYPE_MAPPING = {
        'SalesOrd': 'salesorder',
        'CustInvc': 'invoice',
        'PurchOrd': 'purchaseorder',
        'ItemShip': 'itemfulfillment',
        'ItemRcpt': 'itemreceipt',
        'Journal': 'journalentry',
        'CustPymt': 'customerpayment',
        'VendPymt': 'vendorpayment',
    }
    
    # Field name mapping (NetSuite camelCase -> SQLite snake_case)
    FIELD_MAPPING = {
        'companyname': 'companyname',
        'companyName': 'companyname',
        'firstname': 'firstname',
        'firstName': 'firstname',
        'lastname': 'lastname',
        'lastName': 'lastname',
        'entityid': 'entityid',
        'entityId': 'entityid',
        'tranid': 'tranid',
        'tranId': 'tranid',
        'trandate': 'trandate',
        'tranDate': 'trandate',
        'entity': 'entity_id',
        'subsidiary': 'subsidiary_id',
        'salesrep': 'salesrep_id',
        'salesRep': 'salesrep_id',
        'createdfrom': 'createdfrom_id',
        'createdFrom': 'createdfrom_id',
        'isinactive': 'isinactive',
        'isInactive': 'isinactive',
        'isperson': 'isperson',
        'isPerson': 'isperson',
        'creditlimit': 'creditlimit',
        'creditLimit': 'creditlimit',
        'baseprice': 'baseprice',
        'basePrice': 'baseprice',
    }
    
    # Dangerous SQL patterns to block
    BLOCKED_PATTERNS = [
        r'\bDROP\b',
        r'\bDELETE\b',
        r'\bINSERT\b',
        r'\bUPDATE\b',
        r'\bALTER\b',
        r'\bCREATE\b',
        r'\bTRUNCATE\b',
        r'\bEXEC\b',
        r'\bATTACH\b',
        r'\bDETACH\b',
        r';\s*\w',  # Multiple statements
    ]
    
    def __init__(self):
        self.conn = get_connection()
    
    def execute(self, query: str, limit: int = 1000, offset: int = 0) -> Dict[str, Any]:
        """
        Execute a SuiteQL query and return formatted results.
        
        Args:
            query: SuiteQL query string
            limit: Maximum rows to return
            offset: Rows to skip
            
        Returns:
            Dict with links, items, count, hasMore, offset, totalResults
        """
        # Security check
        self._validate_security(query)
        
        # Translate query
        sqlite_query = self._translate_query(query)
        
        # Apply pagination
        paginated_query = self._apply_pagination(sqlite_query, limit, offset)
        
        # Execute
        try:
            cursor = self.conn.execute(paginated_query)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
        except sqlite3.Error as e:
            raise SuiteQLSyntaxError(f"Query execution failed: {str(e)}")
        
        # Get total count (without pagination)
        total = self._get_total_count(sqlite_query)
        
        # Format results
        items = [dict(zip(columns, row)) for row in rows]
        
        return {
            'links': [{'rel': 'self', 'href': '/services/rest/query/v1/suiteql'}],
            'count': len(items),
            'hasMore': (offset + len(items)) < total,
            'items': items,
            'offset': offset,
            'totalResults': total
        }
    
    def _validate_security(self, query: str) -> None:
        """Check for dangerous SQL patterns."""
        query_upper = query.upper()
        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, query_upper, re.IGNORECASE):
                raise SuiteQLSecurityError(
                    f"Query contains blocked operation. Only SELECT queries are permitted."
                )
    
    def _translate_query(self, query: str) -> str:
        """
        Translate SuiteQL to SQLite-compatible SQL.
        
        Handles:
        - Table name mapping
        - Field name mapping (camelCase -> snake_case)
        - Transaction table special handling
        - NetSuite-specific functions
        """
        translated = query
        
        # Handle 'transaction' table queries
        translated = self._handle_transaction_table(translated)
        
        # Map table names
        translated = self._map_table_names(translated)
        
        # Map field names
        translated = self._map_field_names(translated)
        
        # Handle NetSuite-specific functions
        translated = self._translate_functions(translated)
        
        return translated
    
    def _handle_transaction_table(self, query: str) -> str:
        """
        Handle queries against the generic 'transaction' table.
        
        NetSuite's 'transaction' table contains all transaction types.
        We need to translate to specific tables or UNION queries.
        """
        # Check if query uses 'transaction' table
        if not re.search(r'\btransaction\b', query, re.IGNORECASE):
            return query
        
        # Check for type filter
        type_match = re.search(
            r"type\s*=\s*'(\w+)'", 
            query, 
            re.IGNORECASE
        )
        
        if type_match:
            trans_type = type_match.group(1)
            if trans_type in self.TRANSACTION_TYPE_MAPPING:
                table = self.TRANSACTION_TYPE_MAPPING[trans_type]
                # Replace 'transaction' with specific table
                query = re.sub(
                    r'\btransaction\b', 
                    table, 
                    query, 
                    flags=re.IGNORECASE
                )
                # Remove type filter (now implicit)
                query = re.sub(
                    r"\s*AND\s*type\s*=\s*'\w+'", 
                    '', 
                    query, 
                    flags=re.IGNORECASE
                )
                query = re.sub(
                    r"type\s*=\s*'\w+'\s*AND\s*", 
                    '', 
                    query, 
                    flags=re.IGNORECASE
                )
                query = re.sub(
                    r"\s*WHERE\s*type\s*=\s*'\w+'\s*$", 
                    '', 
                    query, 
                    flags=re.IGNORECASE
                )
        else:
            # No type filter - need UNION of all transaction tables
            # This is complex; for now, raise an error
            raise SuiteQLSyntaxError(
                "Queries on 'transaction' table require a type filter. "
                "Example: WHERE type = 'SalesOrd'"
            )
        
        return query
    
    def _map_table_names(self, query: str) -> str:
        """Map NetSuite table names to SQLite table names."""
        for ns_table, sqlite_table in self.TABLE_MAPPING.items():
            if sqlite_table:  # Skip None mappings (handled separately)
                # Use word boundary matching
                pattern = rf'\b{ns_table}\b'
                query = re.sub(pattern, sqlite_table, query, flags=re.IGNORECASE)
        return query
    
    def _map_field_names(self, query: str) -> str:
        """Map NetSuite field names to SQLite column names."""
        for ns_field, sqlite_field in self.FIELD_MAPPING.items():
            # Use word boundary matching, preserve case in output
            pattern = rf'\b{ns_field}\b'
            query = re.sub(pattern, sqlite_field, query, flags=re.IGNORECASE)
        return query
    
    def _translate_functions(self, query: str) -> str:
        """Translate NetSuite-specific functions to SQLite equivalents."""
        
        # NVL -> COALESCE (NetSuite uses NVL like Oracle)
        query = re.sub(r'\bNVL\s*\(', 'COALESCE(', query, flags=re.IGNORECASE)
        
        # TO_DATE -> DATE (simplified)
        query = re.sub(
            r"TO_DATE\s*\(\s*'([^']+)'\s*,\s*'[^']+'\s*\)",
            r"DATE('\1')",
            query,
            flags=re.IGNORECASE
        )
        
        # BUILTIN.DF -> just use the field (display field)
        query = re.sub(
            r"BUILTIN\.DF\s*\(\s*(\w+)\s*\)",
            r"\1",
            query,
            flags=re.IGNORECASE
        )
        
        # ROWNUM -> handled via LIMIT/OFFSET
        
        return query
    
    def _apply_pagination(self, query: str, limit: int, offset: int) -> str:
        """Add LIMIT and OFFSET to query if not present."""
        query_upper = query.upper()
        
        # Remove existing LIMIT/OFFSET if present
        query = re.sub(r'\bLIMIT\s+\d+', '', query, flags=re.IGNORECASE)
        query = re.sub(r'\bOFFSET\s+\d+', '', query, flags=re.IGNORECASE)
        
        # Add pagination
        query = query.strip().rstrip(';')
        query = f"{query} LIMIT {limit} OFFSET {offset}"
        
        return query
    
    def _get_total_count(self, query: str) -> int:
        """Get total count of results without pagination."""
        # Wrap query as subquery for COUNT
        count_query = f"SELECT COUNT(*) FROM ({query.replace(';', '')}) AS subq"
        
        # Remove LIMIT/OFFSET from count query
        count_query = re.sub(r'\bLIMIT\s+\d+', '', count_query, flags=re.IGNORECASE)
        count_query = re.sub(r'\bOFFSET\s+\d+', '', count_query, flags=re.IGNORECASE)
        
        try:
            cursor = self.conn.execute(count_query)
            return cursor.fetchone()[0]
        except sqlite3.Error:
            return 0  # Fallback if count fails

3.5 SuiteQL Feature Support Matrix
Feature	Support Level	Notes
SELECT	✅ Full	Basic column selection
SELECT *	✅ Full	All columns
SELECT DISTINCT	✅ Full	Unique values
WHERE	✅ Full	Basic conditions
AND/OR	✅ Full	Compound conditions
ORDER BY	✅ Full	Sorting
LIMIT/OFFSET	✅ Full	Pagination
COUNT/SUM/AVG	✅ Full	Aggregations
GROUP BY	✅ Full	Grouping
HAVING	✅ Full	Group filtering
INNER JOIN	✅ Full	Table joins
LEFT JOIN	✅ Full	Outer joins
Subqueries	✅ Full	Nested queries
CASE WHEN	✅ Full	Conditional
LIKE	✅ Full	Pattern matching
IN	✅ Full	Set membership
BETWEEN	✅ Full	Range filtering
NVL/COALESCE	✅ Full	Null handling
TO_DATE	⚠️ Partial	Basic date conversion
BUILTIN.DF	⚠️ Partial	Returns field value
Transaction table	⚠️ Partial	Requires type filter
Custom fields	❌ None	Not in Phase 2
CONNECT BY	❌ None	Hierarchical queries
3.6 Example SuiteQL Queries
3.6.1 Simple Query

sql

-- Input (SuiteQL)
SELECT id, companyName, email 
FROM customer 
WHERE balance > 1000

-- Translated (SQLite)
SELECT id, companyname, email 
FROM customer 
WHERE balance > 1000

3.6.2 Query with JOIN

sql

-- Input (SuiteQL)
SELECT 
    c.id, 
    c.companyName, 
    s.name as subsidiaryName
FROM customer c
INNER JOIN subsidiary s ON c.subsidiary = s.id
WHERE c.isInactive = 'F'

-- Translated (SQLite)
SELECT 
    c.id, 
    c.companyname, 
    s.name as subsidiaryname
FROM customer c
INNER JOIN subsidiary s ON c.subsidiary_id = s.id
WHERE c.isinactive = 0

3.6.3 Transaction Query

sql

-- Input (SuiteQL)
SELECT id, tranId, entity, total
FROM transaction
WHERE type = 'SalesOrd' AND status = 'B'

-- Translated (SQLite)
SELECT id, tranid, entity_id, total
FROM salesorder
WHERE status_id = 'B'

3.6.4 Aggregation Query

sql

-- Input (SuiteQL)
SELECT 
    subsidiary,
    COUNT(*) as customerCount,
    SUM(balance) as totalBalance
FROM customer
GROUP BY subsidiary
HAVING COUNT(*) > 5

-- Translated (SQLite)
SELECT 
    subsidiary_id,
    COUNT(*) as customercount,
    SUM(balance) as totalbalance
FROM customer
GROUP BY subsidiary_id
HAVING COUNT(*) > 5

4. Feature 2: Advanced Filtering
4.1 Overview

Extend the q query parameter on list endpoints to support more complex filtering operations beyond simple equality.
4.2 Filter Syntax
4.2.1 Current (Phase 1)

text

GET /services/rest/record/v1/customer?q=subsidiary_id=2

4.2.2 Enhanced (Phase 2)

text

# Comparison operators
GET /services/rest/record/v1/customer?q=balance GT 1000
GET /services/rest/record/v1/customer?q=creditLimit GTE 50000
GET /services/rest/record/v1/customer?q=balance LT 500

# String operators
GET /services/rest/record/v1/customer?q=companyName CONTAINS "Corp"
GET /services/rest/record/v1/customer?q=email STARTSWITH "sales@"
GET /services/rest/record/v1/customer?q=companyName IS "Acme Corporation"

# Multiple conditions
GET /services/rest/record/v1/customer?q=balance GT 1000 AND subsidiary_id IS 2
GET /services/rest/record/v1/customer?q=balance GT 1000 OR creditLimit GT 10000

# NULL checks
GET /services/rest/record/v1/customer?q=salesRep ISEMPTY
GET /services/rest/record/v1/customer?q=email ISNOTEMPTY

# IN operator
GET /services/rest/record/v1/customer?q=id IN [100,101,102]

4.3 Supported Operators
Operator	SQL Equivalent	Example
IS	=	status IS "Active"
ISNOT	!=	status ISNOT "Inactive"
GT	>	balance GT 1000
GTE	>=	balance GTE 1000
LT	<	balance LT 500
LTE	<=	balance LTE 500
CONTAINS	LIKE '%x%'	name CONTAINS "Corp"
STARTSWITH	LIKE 'x%'	name STARTSWITH "Acme"
ENDSWITH	LIKE '%x'	email ENDSWITH ".com"
ISEMPTY	IS NULL	salesRep ISEMPTY
ISNOTEMPTY	IS NOT NULL	salesRep ISNOTEMPTY
IN	IN (...)	id IN [1,2,3]
AND	AND	Combine conditions
OR	OR	Alternate conditions
4.4 Component: data/filter_parser.py

python

# data/filter_parser.py

import re
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from enum import Enum

class FilterOperator(Enum):
    IS = "IS"
    ISNOT = "ISNOT"
    GT = "GT"
    GTE = "GTE"
    LT = "LT"
    LTE = "LTE"
    CONTAINS = "CONTAINS"
    STARTSWITH = "STARTSWITH"
    ENDSWITH = "ENDSWITH"
    ISEMPTY = "ISEMPTY"
    ISNOTEMPTY = "ISNOTEMPTY"
    IN = "IN"

class LogicalOperator(Enum):
    AND = "AND"
    OR = "OR"

@dataclass
class FilterCondition:
    """Represents a single filter condition."""
    field: str
    operator: FilterOperator
    value: Any
    
@dataclass
class FilterExpression:
    """Represents a complete filter expression."""
    conditions: List[FilterCondition]
    logical_operators: List[LogicalOperator]  # Between conditions

class FilterParser:
    """
    Parses NetSuite-style filter expressions into SQL WHERE clauses.
    """
    
    # Operator mapping to SQL
    OPERATOR_SQL = {
        FilterOperator.IS: "=",
        FilterOperator.ISNOT: "!=",
        FilterOperator.GT: ">",
        FilterOperator.GTE: ">=",
        FilterOperator.LT: "<",
        FilterOperator.LTE: "<=",
        FilterOperator.CONTAINS: "LIKE",
        FilterOperator.STARTSWITH: "LIKE",
        FilterOperator.ENDSWITH: "LIKE",
        FilterOperator.ISEMPTY: "IS NULL",
        FilterOperator.ISNOTEMPTY: "IS NOT NULL",
        FilterOperator.IN: "IN",
    }
    
    # Pattern for parsing conditions
    CONDITION_PATTERN = re.compile(
        r'(\w+)\s+'  # Field name
        r'(IS|ISNOT|GT|GTE|LT|LTE|CONTAINS|STARTSWITH|ENDSWITH|ISEMPTY|ISNOTEMPTY|IN)\s*'  # Operator
        r'(.+)?',  # Value (optional for ISEMPTY/ISNOTEMPTY)
        re.IGNORECASE
    )
    
    def parse(self, expression: str) -> FilterExpression:
        """
        Parse a filter expression string.
        
        Args:
            expression: Filter string like "balance GT 1000 AND status IS Active"
            
        Returns:
            FilterExpression with conditions and logical operators
        """
        if not expression:
            return FilterExpression(conditions=[], logical_operators=[])
        
        # Split by AND/OR while preserving the operators
        parts = re.split(r'\s+(AND|OR)\s+', expression, flags=re.IGNORECASE)
        
        conditions = []
        logical_operators = []
        
        for i, part in enumerate(parts):
            if part.upper() in ('AND', 'OR'):
                logical_operators.append(LogicalOperator[part.upper()])
            else:
                condition = self._parse_condition(part.strip())
                if condition:
                    conditions.append(condition)
        
        return FilterExpression(
            conditions=conditions,
            logical_operators=logical_operators
        )
    
    def _parse_condition(self, condition_str: str) -> Optional[FilterCondition]:
        """Parse a single condition."""
        # Handle legacy format: field=value
        if '=' in condition_str and not any(
            op in condition_str.upper() 
            for op in ['IS ', 'ISNOT ', 'GT ', 'GTE ', 'LT ', 'LTE ']
        ):
            field, value = condition_str.split('=', 1)
            return FilterCondition(
                field=field.strip(),
                operator=FilterOperator.IS,
                value=value.strip().strip('"\'')
            )
        
        # Parse new format
        match = self.CONDITION_PATTERN.match(condition_str)
        if not match:
            return None
        
        field = match.group(1)
        operator = FilterOperator[match.group(2).upper()]
        value_str = match.group(3)
        
        # Parse value based on operator
        value = self._parse_value(value_str, operator)
        
        return FilterCondition(
            field=field,
            operator=operator,
            value=value
        )
    
    def _parse_value(self, value_str: str, operator: FilterOperator) -> Any:
        """Parse a value string into appropriate type."""
        if value_str is None:
            return None
        
        value_str = value_str.strip()
        
        # IN operator expects list
        if operator == FilterOperator.IN:
            # Parse [1,2,3] or (1,2,3)
            match = re.match(r'[$$\(](.+)[$$\)]', value_str)
            if match:
                items = match.group(1).split(',')
                return [self._parse_scalar(item.strip()) for item in items]
            return [self._parse_scalar(value_str)]
        
        # Strip quotes for string values
        if value_str.startswith('"') and value_str.endswith('"'):
            return value_str[1:-1]
        if value_str.startswith("'") and value_str.endswith("'"):
            return value_str[1:-1]
        
        return self._parse_scalar(value_str)
    
    def _parse_scalar(self, value_str: str) -> Any:
        """Parse a scalar value."""
        value_str = value_str.strip().strip('"\'')
        
        # Try integer
        try:
            return int(value_str)
        except ValueError:
            pass
        
        # Try float
        try:
            return float(value_str)
        except ValueError:
            pass
        
        # Boolean
        if value_str.lower() in ('true', 'false'):
            return value_str.lower() == 'true'
        
        # String
        return value_str
    
    def to_sql(self, expression: FilterExpression, table_alias: str = '') -> Tuple[str, List[Any]]:
        """
        Convert FilterExpression to SQL WHERE clause.
        
        Args:
            expression: Parsed filter expression
            table_alias: Optional table alias prefix
            
        Returns:
            Tuple of (WHERE clause string, parameter values list)
        """
        if not expression.conditions:
            return '', []
        
        clauses = []
        params = []
        prefix = f"{table_alias}." if table_alias else ""
        
        for i, condition in enumerate(expression.conditions):
            clause, clause_params = self._condition_to_sql(condition, prefix)
            clauses.append(clause)
            params.extend(clause_params)
            
            # Add logical operator between conditions
            if i < len(expression.logical_operators):
                clauses.append(expression.logical_operators[i].value)
        
        where_clause = ' '.join(clauses)
        return where_clause, params
    
    def _condition_to_sql(self, condition: FilterCondition, prefix: str) -> Tuple[str, List[Any]]:
        """Convert a single condition to SQL."""
        field = f"{prefix}{condition.field}"
        
        if condition.operator == FilterOperator.ISEMPTY:
            return f"{field} IS NULL", []
        
        if condition.operator == FilterOperator.ISNOTEMPTY:
            return f"{field} IS NOT NULL", []
        
        if condition.operator == FilterOperator.CONTAINS:
            return f"{field} LIKE ?", [f"%{condition.value}%"]
        
        if condition.operator == FilterOperator.STARTSWITH:
            return f"{field} LIKE ?", [f"{condition.value}%"]
        
        if condition.operator == FilterOperator.ENDSWITH:
            return f"{field} LIKE ?", [f"%{condition.value}"]
        
        if condition.operator == FilterOperator.IN:
            placeholders = ','.join(['?' for _ in condition.value])
            return f"{field} IN ({placeholders})", condition.value
        
        sql_op = self.OPERATOR_SQL[condition.operator]
        return f"{field} {sql_op} ?", [condition.value]

4.5 Integration with Record API

Update api/record_api.py to use the new filter parser:

python

# Updated list_records function in api/record_api.py

from data.filter_parser import FilterParser

@record_bp.route('/<record_type>', methods=['GET'])
@require_auth
def list_records(record_type: str):
    """List records with advanced filtering."""
    store = get_store()
    
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    filter_expr = request.args.get('q', '')
    
    # Parse filter expression
    parser = FilterParser()
    parsed_filter = parser.parse(filter_expr)
    
    # Query with parsed filter
    records = store.query(
        record_type, 
        parsed_filter=parsed_filter,
        limit=limit, 
        offset=offset
    )
    total = store.get_record_count(record_type, parsed_filter=parsed_filter)
    
    return jsonify({
        'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{record_type}'}],
        'count': len(records),
        'hasMore': (offset + len(records)) < total,
        'items': records,
        'offset': offset,
        'totalResults': total
    })

5. Feature 3: Additional Record Types
5.1 Record Type Priorities
Priority	Record Type	Description	Dependencies
High	Contact	Customer/vendor contacts	customer, vendor
High	Opportunity	Sales opportunities	customer, employee
Medium	Item Fulfillment	Shipment records	salesorder, item
Medium	Item Receipt	Receipt records	purchaseorder, item
Medium	Journal Entry	Accounting entries	subsidiary
Medium	Customer Payment	AR payments	customer, invoice
Medium	Vendor Payment	AP payments	vendor, purchaseorder
Low	Credit Memo	Customer credits	customer
Low	Vendor Credit	Vendor credits	vendor
5.2 Contact Record
5.2.1 Schema Addition

sql

-- Add to data/schema.sql

CREATE TABLE IF NOT EXISTS contact (
    id INTEGER PRIMARY KEY,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    title TEXT,
    company_id INTEGER,           -- FK to customer or vendor
    company_type TEXT,            -- 'customer' or 'vendor'
    subsidiary_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    isprimary INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX idx_contact_company ON contact(company_id, company_type);
CREATE INDEX idx_contact_email ON contact(email);

5.2.2 Seed Data Format

json

// data/seed/contact.json
[
    {
        "id": "200",
        "firstName": "Alice",
        "lastName": "Johnson",
        "email": "alice.johnson@acme.com",
        "phone": "555-1001",
        "title": "Purchasing Manager",
        "company": {"id": "100"},
        "companyType": "customer",
        "subsidiary": {"id": "2"},
        "isPrimary": true,
        "isInactive": false
    },
    {
        "id": "201",
        "firstName": "Bob",
        "lastName": "Williams",
        "email": "bob.williams@acme.com",
        "phone": "555-1002",
        "title": "Accounts Payable",
        "company": {"id": "100"},
        "companyType": "customer",
        "subsidiary": {"id": "2"},
        "isPrimary": false,
        "isInactive": false
    }
]

5.2.3 Response Format

json

{
    "links": [
        {"rel": "self", "href": "/services/rest/record/v1/contact/200"}
    ],
    "id": "200",
    "firstName": "Alice",
    "lastName": "Johnson",
    "email": "alice.johnson@acme.com",
    "phone": "555-1001",
    "title": "Purchasing Manager",
    "company": {
        "id": "100",
        "refName": "Acme Corporation"
    },
    "companyType": "customer",
    "subsidiary": {
        "id": "2",
        "refName": "US Operations"
    },
    "isPrimary": true,
    "isInactive": false
}

5.3 Opportunity Record
5.3.1 Schema Addition

sql

-- Add to data/schema.sql

CREATE TABLE IF NOT EXISTS opportunity (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,      -- e.g., "OPTY-1001"
    title TEXT,
    entity_id INTEGER NOT NULL,        -- Customer
    subsidiary_id INTEGER,
    salesrep_id INTEGER,               -- Employee
    status_id TEXT,
    status_refname TEXT,
    probability REAL DEFAULT 0,        -- 0-100
    projectedtotal REAL DEFAULT 0,
    expectedclosedate TEXT,
    winlossreason_id TEXT,
    winlossreason_refname TEXT,
    memo TEXT,
    trandate TEXT,                     -- Created date
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (salesrep_id) REFERENCES employee(id)
);

-- Opportunity line items (products being quoted)
CREATE TABLE IF NOT EXISTS opportunityline (
    id INTEGER PRIMARY KEY,
    opportunity_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (opportunity_id) REFERENCES opportunity(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(opportunity_id, line)
);

CREATE INDEX idx_opportunity_entity ON opportunity(entity_id);
CREATE INDEX idx_opportunity_status ON opportunity(status_id);
CREATE INDEX idx_opportunity_salesrep ON opportunity(salesrep_id);

5.3.2 Seed Data Format

json

// data/seed/opportunity.json
[
    {
        "id": "3001",
        "tranId": "OPTY-3001",
        "title": "Acme Corp - Q2 Expansion",
        "entity": {"id": "100"},
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "1"},
        "status": {"id": "A", "refName": "In Progress"},
        "probability": 75.0,
        "projectedTotal": 15000.00,
        "expectedCloseDate": "2024-06-30",
        "memo": "Customer interested in expanding widget order",
        "tranDate": "2024-03-15",
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 100,
                    "rate": 99.99,
                    "amount": 9999.00,
                    "description": "Standard Widgets"
                },
                {
                    "line": 2,
                    "item": {"id": "501"},
                    "quantity": 50,
                    "rate": 100.02,
                    "amount": 5001.00,
                    "description": "Premium Widgets"
                }
            ]
        }
    }
]

5.4 Item Fulfillment Record
5.4.1 Schema Addition

sql

CREATE TABLE IF NOT EXISTS itemfulfillment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,       -- e.g., "IF-1001"
    createdfrom_id INTEGER NOT NULL,   -- Sales Order
    entity_id INTEGER NOT NULL,        -- Customer
    subsidiary_id INTEGER,
    trandate TEXT,
    shipdate TEXT,
    status_id TEXT,
    status_refname TEXT,
    shippingmethod_id TEXT,
    shippingmethod_refname TEXT,
    trackingnumber TEXT,
    memo TEXT,
    
    FOREIGN KEY (createdfrom_id) REFERENCES salesorder(id),
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS itemfulfillmentline (
    id INTEGER PRIMARY KEY,
    itemfulfillment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    orderline INTEGER,                 -- Reference to original SO line
    location_id INTEGER,
    
    FOREIGN KEY (itemfulfillment_id) REFERENCES itemfulfillment(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(itemfulfillment_id, line)
);

5.5 Payment Records
5.5.1 Customer Payment Schema

sql

CREATE TABLE IF NOT EXISTS customerpayment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,       -- e.g., "PYMT-1001"
    entity_id INTEGER NOT NULL,        -- Customer
    subsidiary_id INTEGER,
    trandate TEXT,
    paymentmethod_id TEXT,
    paymentmethod_refname TEXT,
    account_id INTEGER,                -- Bank account
    payment REAL DEFAULT 0,            -- Amount paid
    memo TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

-- Applied payments (which invoices this payment applies to)
CREATE TABLE IF NOT EXISTS customerpaymentapply (
    id INTEGER PRIMARY KEY,
    customerpayment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    invoice_id INTEGER NOT NULL,
    amount REAL DEFAULT 0,             -- Amount applied to this invoice
    
    FOREIGN KEY (customerpayment_id) REFERENCES customerpayment(id) ON DELETE CASCADE,
    FOREIGN KEY (invoice_id) REFERENCES invoice(id),
    UNIQUE(customerpayment_id, line)
);

5.6 Journal Entry Schema

sql

CREATE TABLE IF NOT EXISTS journalentry (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,       -- e.g., "JE-1001"
    subsidiary_id INTEGER,
    trandate TEXT,
    memo TEXT,
    approved INTEGER DEFAULT 1,
    reversaldate TEXT,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS journalentryline (
    id INTEGER PRIMARY KEY,
    journalentry_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    account_id INTEGER,
    account_refname TEXT,
    debit REAL DEFAULT 0,
    credit REAL DEFAULT 0,
    memo TEXT,
    entity_id INTEGER,
    entity_type TEXT,                  -- 'customer', 'vendor', 'employee'
    
    FOREIGN KEY (journalentry_id) REFERENCES journalentry(id) ON DELETE CASCADE,
    UNIQUE(journalentry_id, line)
);

5.7 Record Type Configuration

Add a configuration class to manage record type metadata:

python

# data/record_types.py

from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class SublistConfig:
    """Configuration for a record sublist."""
    name: str                      # API name (e.g., "item")
    table: str                     # SQLite table name
    foreign_key: str               # FK column name
    item_join_field: str = 'item_id'  # Field to join to item table

@dataclass
class ReferenceField:
    """Configuration for a reference field."""
    name: str                      # Field name in response
    db_field: str                  # Database column (without _id)
    target_table: str              # Target table name
    refname_fields: List[str]      # Fields to build refName

@dataclass
class RecordTypeConfig:
    """Configuration for a record type."""
    name: str                      # API name (e.g., "customer")
    table: str                     # SQLite table name
    references: List[ReferenceField] = field(default_factory=list)
    sublists: List[SublistConfig] = field(default_factory=list)
    id_prefix: str = ''            # For auto-generated tranId

# Record type registry
RECORD_TYPES: Dict[str, RecordTypeConfig] = {
    'customer': RecordTypeConfig(
        name='customer',
        table='customer',
        references=[
            ReferenceField('subsidiary', 'subsidiary', 'subsidiary', ['name']),
            ReferenceField('salesRep', 'salesrep', 'employee', ['firstname', 'lastname']),
            ReferenceField('parent', 'parent', 'customer', ['companyname']),
        ]
    ),
    'contact': RecordTypeConfig(
        name='contact',
        table='contact',
        references=[
            ReferenceField('company', 'company', None, ['companyname']),  # Dynamic table
            ReferenceField('subsidiary', 'subsidiary', 'subsidiary', ['name']),
        ]
    ),
    'opportunity': RecordTypeConfig(
        name='opportunity',
        table='opportunity',
        id_prefix='OPTY-',
        references=[
            ReferenceField('entity', 'entity', 'customer', ['companyname']),
            ReferenceField('subsidiary', 'subsidiary', 'subsidiary', ['name']),
            ReferenceField('salesRep', 'salesrep', 'employee', ['firstname', 'lastname']),
        ],
        sublists=[
            SublistConfig('item', 'opportunityline', 'opportunity_id'),
        ]
    ),
    'salesOrder': RecordTypeConfig(
        name='salesOrder',
        table='salesorder',
        id_prefix='SO-',
        references=[
            ReferenceField('entity', 'entity', 'customer', ['companyname']),
            ReferenceField('subsidiary', 'subsidiary', 'subsidiary', ['name']),
        ],
        sublists=[
            SublistConfig('item', 'salesorderline', 'salesorder_id'),
        ]
    ),
    'itemFulfillment': RecordTypeConfig(
        name='itemFulfillment',
        table='itemfulfillment',
        id_prefix='IF-',
        references=[
            ReferenceField('createdFrom', 'createdfrom', 'salesorder', ['tranid']),
            ReferenceField('entity', 'entity', 'customer', ['companyname']),
            ReferenceField('subsidiary', 'subsidiary', 'subsidiary', ['name']),
        ],
        sublists=[
            SublistConfig('item', 'itemfulfillmentline', 'itemfulfillment_id'),
        ]
    ),
    # ... additional record types
}

def get_record_config(record_type: str) -> Optional[RecordTypeConfig]:
    """Get configuration for a record type."""
    # Handle case variations
    normalized = record_type.lower()
    for key, config in RECORD_TYPES.items():
        if key.lower() == normalized:
            return config
    return None

6. Feature 4: Saved Search Simulation
6.1 Overview

Saved searches in NetSuite are pre-defined queries that can be executed via API. The mock server will support:

    Listing available saved searches
    Executing saved searches
    Configurable search definitions via JSON

6.2 Endpoints
6.2.1 List Saved Searches

text

GET /services/rest/query/v1/savedsearch

Response:
{
    "links": [{"rel": "self", "href": "/services/rest/query/v1/savedsearch"}],
    "count": 3,
    "items": [
        {
            "id": "customsearch_active_customers",
            "title": "Active Customers",
            "recordType": "customer"
        },
        {
            "id": "customsearch_open_orders",
            "title": "Open Sales Orders",
            "recordType": "salesOrder"
        }
    ]
}

6.2.2 Execute Saved Search

text

GET /services/rest/query/v1/savedsearch/{searchId}/run

Response:
{
    "links": [{"rel": "self", "href": "/services/rest/query/v1/savedsearch/customsearch_active_customers/run"}],
    "count": 25,
    "hasMore": false,
    "items": [
        {"id": "100", "companyName": "Acme Corp", ...},
        ...
    ],
    "offset": 0,
    "totalResults": 25
}

6.3 Saved Search Configuration

json

// data/seed/savedSearches.json
[
    {
        "id": "customsearch_active_customers",
        "title": "Active Customers",
        "recordType": "customer",
        "filters": [
            {"field": "isInactive", "operator": "IS", "value": false}
        ],
        "columns": ["id", "companyName", "email", "phone", "balance"],
        "sortBy": "companyName",
        "sortOrder": "ASC"
    },
    {
        "id": "customsearch_open_orders",
        "title": "Open Sales Orders",
        "recordType": "salesOrder",
        "filters": [
            {"field": "status", "operator": "IN", "value": ["A", "B"]}
        ],
        "columns": ["id", "tranId", "entity", "total", "tranDate"],
        "sortBy": "tranDate",
        "sortOrder": "DESC"
    },
    {
        "id": "customsearch_high_value_customers",
        "title": "High Value Customers",
        "recordType": "customer",
        "filters": [
            {"field": "balance", "operator": "GT", "value": 10000}
        ],
        "columns": ["id", "companyName", "balance", "creditLimit", "salesRep"],
        "sortBy": "balance",
        "sortOrder": "DESC"
    },
    {
        "id": "customsearch_overdue_invoices",
        "title": "Overdue Invoices",
        "recordType": "invoice",
        "query": "SELECT id, tranId, entity_id, total, dueDate FROM invoice WHERE dueDate < DATE('now') AND amountRemaining > 0",
        "columns": ["id", "tranId", "entity", "total", "dueDate"]
    }
]

6.4 Component: api/search_api.py

python

# api/search_api.py

from flask import Blueprint, request, jsonify
from auth.tba_validator import require_auth
from data.saved_search import SavedSearchManager

search_bp = Blueprint('search', __name__)

@search_bp.route('/savedsearch', methods=['GET'])
@require_auth
def list_saved_searches():
    """List all available saved searches."""
    manager = SavedSearchManager()
    searches = manager.list_searches()
    
    return jsonify({
        'links': [{'rel': 'self', 'href': '/services/rest/query/v1/savedsearch'}],
        'count': len(searches),
        'items': searches
    })

@search_bp.route('/savedsearch/<search_id>', methods=['GET'])
@require_auth
def get_saved_search(search_id: str):
    """Get saved search metadata."""
    manager = SavedSearchManager()
    search = manager.get_search(search_id)
    
    if not search:
        return jsonify({
            'type': 'https://www.netsuite.com/problems/search-not-found',
            'title': 'Saved Search Not Found',
            'status': 404,
            'detail': f'Saved search {search_id} not found'
        }), 404
    
    return jsonify(search)

@search_bp.route('/savedsearch/<search_id>/run', methods=['GET'])
@require_auth
def run_saved_search(search_id: str):
    """Execute a saved search and return results."""
    manager = SavedSearchManager()
    
    limit = request.args.get('limit', 1000, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    try:
        result = manager.execute_search(search_id, limit=limit, offset=offset)
        return jsonify(result)
    except SearchNotFoundError:
        return jsonify({
            'type': 'https://www.netsuite.com/problems/search-not-found',
            'title': 'Saved Search Not Found',
            'status': 404,
            'detail': f'Saved search {search_id} not found'
        }), 404

6.5 Component: data/saved_search.py

python

# data/saved_search.py

import json
import os
from typing import Dict, List, Any, Optional
from data.store import get_store, get_connection
from data.filter_parser import FilterParser, FilterExpression, FilterCondition, FilterOperator

class SearchNotFoundError(Exception):
    pass

class SavedSearchManager:
    """
    Manages saved search definitions and execution.
    """
    
    def __init__(self, config_path: str = 'data/seed/savedSearches.json'):
        self.config_path = config_path
        self._searches = None
    
    @property
    def searches(self) -> Dict[str, Dict]:
        """Load and cache search definitions."""
        if self._searches is None:
            self._searches = self._load_searches()
        return self._searches
    
    def _load_searches(self) -> Dict[str, Dict]:
        """Load search definitions from JSON file."""
        if not os.path.exists(self.config_path):
            return {}
        
        with open(self.config_path, 'r') as f:
            search_list = json.load(f)
        
        return {s['id']: s for s in search_list}
    
    def list_searches(self) -> List[Dict]:
        """List all saved search summaries."""
        return [
            {
                'id': s['id'],
                'title': s.get('title', s['id']),
                'recordType': s.get('recordType')
            }
            for s in self.searches.values()
        ]
    
    def get_search(self, search_id: str) -> Optional[Dict]:
        """Get a saved search definition."""
        return self.searches.get(search_id)
    
    def execute_search(self, search_id: str, limit: int = 1000, offset: int = 0) -> Dict:
        """
        Execute a saved search and return results.
        
        Args:
            search_id: Saved search ID
            limit: Max results
            offset: Results to skip
            
        Returns:
            Dict with links, items, count, hasMore, offset, totalResults
        """
        search = self.searches.get(search_id)
        if not search:
            raise SearchNotFoundError(f"Search {search_id} not found")
        
        # Check if search has raw SQL query
        if 'query' in search:
            return self._execute_sql_search(search, limit, offset)
        
        # Otherwise, use filter-based search
        return self._execute_filter_search(search, limit, offset)
    
    def _execute_sql_search(self, search: Dict, limit: int, offset: int) -> Dict:
        """Execute a search defined with raw SQL."""
        from data.suiteql_executor import SuiteQLExecutor
        
        executor = SuiteQLExecutor()
        return executor.execute(search['query'], limit=limit, offset=offset)
    
    def _execute_filter_search(self, search: Dict, limit: int, offset: int) -> Dict:
        """Execute a search defined with filters."""
        store = get_store()
        record_type = search.get('recordType')
        
        # Build filter expression from search definition
        filter_expr = self._build_filter_expression(search.get('filters', []))
        
        # Get sort configuration
        sort_by = search.get('sortBy')
        sort_order = search.get('sortOrder', 'ASC')
        
        # Execute query
        records = store.query(
            record_type,
            parsed_filter=filter_expr,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        # Filter to requested columns if specified
        columns = search.get('columns')
        if columns:
            records = self._select_columns(records, columns)
        
        total = store.get_record_count(record_type, parsed_filter=filter_expr)
        
        return {
            'links': [{'rel': 'self', 'href': f'/services/rest/query/v1/savedsearch/{search["id"]}/run'}],
            'count': len(records),
            'hasMore': (offset + len(records)) < total,
            'items': records,
            'offset': offset,
            'totalResults': total
        }
    
    def _build_filter_expression(self, filters: List[Dict]) -> FilterExpression:
        """Convert search filter definitions to FilterExpression."""
        conditions = []
        
        for f in filters:
            operator = FilterOperator[f['operator'].upper()]
            conditions.append(FilterCondition(
                field=f['field'],
                operator=operator,
                value=f['value']
            ))
        
        # Default to AND

Claude Opus 4.5

continue
NetSuite Mock Server - Phase 2 Build Plan (Continued)
6. Feature 4: Saved Search Simulation (Continued)
6.5 Component: data/saved_search.py (Continued)

python

# data/saved_search.py (continued)

    def _build_filter_expression(self, filters: List[Dict]) -> FilterExpression:
        """Convert search filter definitions to FilterExpression."""
        conditions = []
        
        for f in filters:
            operator = FilterOperator[f['operator'].upper()]
            conditions.append(FilterCondition(
                field=f['field'],
                operator=operator,
                value=f['value']
            ))
        
        # Default to AND between all conditions
        logical_operators = [LogicalOperator.AND] * (len(conditions) - 1) if len(conditions) > 1 else []
        
        return FilterExpression(
            conditions=conditions,
            logical_operators=logical_operators
        )
    
    def _select_columns(self, records: List[Dict], columns: List[str]) -> List[Dict]:
        """Filter record fields to only requested columns."""
        result = []
        for record in records:
            filtered = {'id': record.get('id')}  # Always include ID
            filtered['links'] = record.get('links', [])  # Always include links
            
            for col in columns:
                if col in record:
                    filtered[col] = record[col]
                # Handle camelCase variations
                elif self._to_camel_case(col) in record:
                    filtered[col] = record[self._to_camel_case(col)]
            
            result.append(filtered)
        
        return result
    
    def _to_camel_case(self, snake_str: str) -> str:
        """Convert snake_case to camelCase."""
        components = snake_str.split('_')
        return components[0] + ''.join(x.title() for x in components[1:])
    
    def reload_searches(self) -> None:
        """Reload search definitions from file."""
        self._searches = None

7. Implementation Phases
7.1 Phase Overview

text

┌─────────────────────────────────────────────────────────────────────┐
│                    Phase 2 Implementation Timeline                   │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Sprint 1 (Week 1-2): SuiteQL Foundation                            │
│  ├── SuiteQL endpoint skeleton                                       │
│  ├── Query parser and translator                                     │
│  ├── Security validation                                             │
│  └── Basic query execution                                           │
│                                                                      │
│  Sprint 2 (Week 3-4): SuiteQL Advanced + Filtering                  │
│  ├── JOIN support                                                    │
│  ├── Aggregation functions                                           │
│  ├── Transaction table handling                                      │
│  ├── Advanced filter parser                                          │
│  └── Filter integration with Record API                              │
│                                                                      │
│  Sprint 3 (Week 5-6): Additional Record Types                       │
│  ├── Contact record type                                             │
│  ├── Opportunity record type                                         │
│  ├── Item Fulfillment record type                                    │
│  ├── Payment record types                                            │
│  └── Schema and seed data updates                                    │
│                                                                      │
│  Sprint 4 (Week 7-8): Saved Searches + Polish                       │
│  ├── Saved search configuration                                      │
│  ├── Search execution engine                                         │
│  ├── Integration testing                                             │
│  ├── Documentation updates                                           │
│  └── Performance optimization                                        │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘

7.2 Sprint 1: SuiteQL Foundation (Week 1-2)
7.2.1 Goals

    SuiteQL endpoint accepting POST requests
    Basic query parsing and validation
    Security checks (block non-SELECT queries)
    Simple SELECT queries working

7.2.2 Tasks
Task	Description	Estimate	Dependencies
1.1	Create api/suiteql_api.py with endpoint skeleton	2h	None
1.2	Create data/suiteql_executor.py base class	2h	None
1.3	Implement security validation (blocked patterns)	2h	1.2
1.4	Implement basic table name mapping	3h	1.2
1.5	Implement field name mapping (camelCase → snake_case)	3h	1.4
1.6	Implement pagination (LIMIT/OFFSET)	2h	1.4
1.7	Implement result formatting	2h	1.4
1.8	Register blueprint in server.py	1h	1.1
1.9	Write unit tests for query translator	4h	1.4, 1.5
1.10	Write API tests for SuiteQL endpoint	4h	1.1-1.8
1.11	Update error handlers for SuiteQL errors	2h	1.1

Sprint 1 Deliverables:

    Working /services/rest/query/v1/suiteql endpoint
    Basic SELECT queries execute correctly
    Security validation prevents dangerous queries
    Test coverage for basic functionality

7.2.3 Sprint 1 Test Cases

python

# tests/test_suiteql.py

class TestSuiteQLBasic:
    """Basic SuiteQL functionality tests."""
    
    def test_simple_select(self, client, auth_headers):
        """Simple SELECT should work."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyname FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data
        assert 'count' in data
        assert 'totalResults' in data
    
    def test_select_with_where(self, client, auth_headers):
        """SELECT with WHERE clause."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer WHERE balance > 0'}
        )
        assert response.status_code == 200
    
    def test_missing_query_returns_400(self, client, auth_headers):
        """Missing query should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={}
        )
        assert response.status_code == 400
    
    def test_delete_query_blocked(self, client, auth_headers):
        """DELETE queries should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'DELETE FROM customer WHERE id = 1'}
        )
        assert response.status_code == 403
    
    def test_drop_table_blocked(self, client, auth_headers):
        """DROP TABLE should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'DROP TABLE customer'}
        )
        assert response.status_code == 403


class TestSuiteQLFieldMapping:
    """Test field name translation."""
    
    def test_camel_case_field_mapped(self, client, auth_headers):
        """camelCase fields should be mapped to snake_case."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyName FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        # Should have results (field was correctly mapped)
        assert data['totalResults'] >= 0
    
    def test_reference_field_mapped(self, client, auth_headers):
        """Reference fields should map to _id columns."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, subsidiary FROM customer WHERE subsidiary = 2'}
        )
        assert response.status_code == 200

7.3 Sprint 2: SuiteQL Advanced + Filtering (Week 3-4)
7.3.1 Goals

    JOIN support in SuiteQL
    Aggregation functions (COUNT, SUM, AVG)
    Transaction table special handling
    NetSuite function translation (NVL, TO_DATE)
    Advanced filter parser complete
    Filter integration with Record API

7.3.2 Tasks
Task	Description	Estimate	Dependencies
2.1	Implement JOIN translation	4h	Sprint 1
2.2	Implement aggregation support	2h	Sprint 1
2.3	Implement GROUP BY / HAVING	2h	2.2
2.4	Implement transaction table handling	4h	Sprint 1
2.5	Implement NVL → COALESCE translation	1h	Sprint 1
2.6	Implement TO_DATE translation	2h	Sprint 1
2.7	Implement BUILTIN.DF handling	2h	Sprint 1
2.8	Create data/filter_parser.py	4h	None
2.9	Implement all filter operators	4h	2.8
2.10	Implement AND/OR logical operators	2h	2.8
2.11	Integrate filter parser with Record API	3h	2.8-2.10
2.12	Update data/store.py for parsed filters	3h	2.11
2.13	Write tests for advanced SuiteQL	4h	2.1-2.7
2.14	Write tests for filter parser	4h	2.8-2.10
2.15	Write integration tests	3h	2.11-2.12

Sprint 2 Deliverables:

    Complex SuiteQL queries with JOINs work
    Aggregation queries return correct results
    Advanced filtering on Record API endpoints
    Comprehensive test coverage

7.3.3 Sprint 2 Test Cases

python

# tests/test_suiteql_advanced.py

class TestSuiteQLJoins:
    """Test JOIN functionality."""
    
    def test_inner_join(self, client, auth_headers):
        """INNER JOIN should work."""
        query = """
            SELECT c.id, c.companyname, s.name as subsidiary_name
            FROM customer c
            INNER JOIN subsidiary s ON c.subsidiary_id = s.id
        """
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': query}
        )
        assert response.status_code == 200
        data = response.get_json()
        if data['items']:
            assert 'subsidiary_name' in data['items'][0]
    
    def test_left_join(self, client, auth_headers):
        """LEFT JOIN should work."""
        query = """
            SELECT c.id, c.companyname, e.firstname as salesrep_name
            FROM customer c
            LEFT JOIN employee e ON c.salesrep_id = e.id
        """
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': query}
        )
        assert response.status_code == 200


class TestSuiteQLAggregation:
    """Test aggregation functions."""
    
    def test_count(self, client, auth_headers):
        """COUNT should work."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT COUNT(*) as total FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['items']) == 1
        assert 'total' in data['items'][0]
    
    def test_sum_with_group_by(self, client, auth_headers):
        """SUM with GROUP BY should work."""
        query = """
            SELECT subsidiary_id, SUM(balance) as total_balance
            FROM customer
            GROUP BY subsidiary_id
        """
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': query}
        )
        assert response.status_code == 200


class TestSuiteQLTransactions:
    """Test transaction table handling."""
    
    def test_transaction_with_type_filter(self, client, auth_headers):
        """Transaction query with type filter should work."""
        query = """
            SELECT id, tranid, total
            FROM transaction
            WHERE type = 'SalesOrd'
        """
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': query}
        )
        assert response.status_code == 200
    
    def test_transaction_without_type_fails(self, client, auth_headers):
        """Transaction query without type should fail."""
        query = "SELECT id FROM transaction"
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': query}
        )
        assert response.status_code == 400


# tests/test_filter_parser.py

class TestFilterParser:
    """Test filter expression parsing."""
    
    def test_simple_equality(self):
        """Simple field=value should work."""
        parser = FilterParser()
        expr = parser.parse('subsidiary_id=2')
        
        assert len(expr.conditions) == 1
        assert expr.conditions[0].field == 'subsidiary_id'
        assert expr.conditions[0].operator == FilterOperator.IS
        assert expr.conditions[0].value == 2
    
    def test_gt_operator(self):
        """GT operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000')
        
        assert expr.conditions[0].operator == FilterOperator.GT
        assert expr.conditions[0].value == 1000
    
    def test_contains_operator(self):
        """CONTAINS operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('companyName CONTAINS "Corp"')
        
        assert expr.conditions[0].operator == FilterOperator.CONTAINS
        assert expr.conditions[0].value == 'Corp'
    
    def test_and_conditions(self):
        """AND between conditions should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000 AND subsidiary_id IS 2')
        
        assert len(expr.conditions) == 2
        assert len(expr.logical_operators) == 1
        assert expr.logical_operators[0] == LogicalOperator.AND
    
    def test_in_operator(self):
        """IN operator should parse list correctly."""
        parser = FilterParser()
        expr = parser.parse('id IN [100,101,102]')
        
        assert expr.conditions[0].operator == FilterOperator.IN
        assert expr.conditions[0].value == [100, 101, 102]
    
    def test_to_sql_gt(self):
        """GT should convert to SQL correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000')
        sql, params = parser.to_sql(expr)
        
        assert 'balance > ?' in sql
        assert params == [1000]
    
    def test_to_sql_contains(self):
        """CONTAINS should convert to LIKE correctly."""
        parser = FilterParser()
        expr = parser.parse('name CONTAINS "test"')
        sql, params = parser.to_sql(expr)
        
        assert 'name LIKE ?' in sql
        assert params == ['%test%']


class TestFilterIntegration:
    """Test filter integration with Record API."""
    
    def test_gt_filter_on_list(self, client, auth_headers):
        """GT filter should work on list endpoint."""
        response = client.get(
            '/services/rest/record/v1/customer?q=balance GT 0',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        # All returned records should have balance > 0
        for item in data['items']:
            assert item.get('balance', 0) > 0
    
    def test_contains_filter(self, client, auth_headers):
        """CONTAINS filter should work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=companyName CONTAINS "Corp"',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        for item in data['items']:
            assert 'Corp' in item.get('companyName', '')
    
    def test_combined_filters(self, client, auth_headers):
        """Combined AND filters should work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=balance GT 0 AND subsidiary_id IS 2',
            headers=auth_headers
        )
        assert response.status_code == 200

7.4 Sprint 3: Additional Record Types (Week 5-6)
7.4.1 Goals

    Contact record type fully implemented
    Opportunity record type with line items
    Item Fulfillment record type
    Payment record types (Customer Payment, Vendor Payment)
    Journal Entry record type
    All seed data created

7.4.2 Tasks
Task	Description	Estimate	Dependencies
3.1	Update data/schema.sql with new tables	3h	None
3.2	Create data/record_types.py configuration	3h	None
3.3	Update data/store.py to use record type config	4h	3.2
3.4	Create data/seed/contact.json	1h	3.1
3.5	Create data/seed/opportunity.json	2h	3.1
3.6	Create data/seed/itemFulfillment.json	2h	3.1
3.7	Create data/seed/customerPayment.json	1h	3.1
3.8	Create data/seed/vendorPayment.json	1h	3.1
3.9	Create data/seed/journalEntry.json	2h	3.1
3.10	Update data/seed_loader.py for new types	3h	3.4-3.9
3.11	Update SuiteQL table mappings	2h	3.1
3.12	Write tests for Contact record	2h	3.3, 3.4
3.13	Write tests for Opportunity record	3h	3.3, 3.5
3.14	Write tests for Item Fulfillment	2h	3.3, 3.6
3.15	Write tests for Payment records	2h	3.3, 3.7, 3.8
3.16	Write tests for Journal Entry	2h	3.3, 3.9
3.17	Integration tests for new record types	4h	3.12-3.16

Sprint 3 Deliverables:

    All new record types working via Record API
    All new record types queryable via SuiteQL
    Comprehensive seed data for testing
    Full test coverage for new types

7.4.3 Updated Schema File

sql

-- data/schema.sql (Phase 2 additions)

-- ============================================================
-- PHASE 2: Additional Record Types
-- ============================================================

-- Contact (related to Customer or Vendor)
CREATE TABLE IF NOT EXISTS contact (
    id INTEGER PRIMARY KEY,
    entityid TEXT,                    -- Display name
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    mobilephone TEXT,
    fax TEXT,
    title TEXT,
    company_id INTEGER,               -- FK to customer or vendor
    company_type TEXT,                -- 'customer' or 'vendor'
    subsidiary_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    isprimary INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_contact_company ON contact(company_id, company_type);
CREATE INDEX IF NOT EXISTS idx_contact_email ON contact(email);

-- Opportunity (Sales Pipeline)
CREATE TABLE IF NOT EXISTS opportunity (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    title TEXT,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    salesrep_id INTEGER,
    status_id TEXT,
    status_refname TEXT,
    probability REAL DEFAULT 0,
    projectedtotal REAL DEFAULT 0,
    weightedtotal REAL DEFAULT 0,     -- probability * projectedtotal
    expectedclosedate TEXT,
    actualclosedate TEXT,
    winlossreason_id TEXT,
    winlossreason_refname TEXT,
    memo TEXT,
    trandate TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (salesrep_id) REFERENCES employee(id)
);

CREATE TABLE IF NOT EXISTS opportunityline (
    id INTEGER PRIMARY KEY,
    opportunity_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (opportunity_id) REFERENCES opportunity(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(opportunity_id, line)
);

CREATE INDEX IF NOT EXISTS idx_opportunity_entity ON opportunity(entity_id);
CREATE INDEX IF NOT EXISTS idx_opportunity_status ON opportunity(status_id);
CREATE INDEX IF NOT EXISTS idx_opportunity_salesrep ON opportunity(salesrep_id);

-- Item Fulfillment (Shipping)
CREATE TABLE IF NOT EXISTS itemfulfillment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    createdfrom_id INTEGER NOT NULL,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    shipdate TEXT,
    status_id TEXT,
    status_refname TEXT,
    shipmethod_id TEXT,
    shipmethod_refname TEXT,
    shipaddress TEXT,
    trackingnumbers TEXT,             -- Comma-separated
    memo TEXT,
    
    FOREIGN KEY (createdfrom_id) REFERENCES salesorder(id),
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS itemfulfillmentline (
    id INTEGER PRIMARY KEY,
    itemfulfillment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    orderline INTEGER,
    serialnumbers TEXT,
    location_id INTEGER,
    
    FOREIGN KEY (itemfulfillment_id) REFERENCES itemfulfillment(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(itemfulfillment_id, line)
);

CREATE INDEX IF NOT EXISTS idx_itemfulfillment_createdfrom ON itemfulfillment(createdfrom_id);
CREATE INDEX IF NOT EXISTS idx_itemfulfillment_entity ON itemfulfillment(entity_id);

-- Item Receipt (Receiving)
CREATE TABLE IF NOT EXISTS itemreceipt (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    createdfrom_id INTEGER NOT NULL,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    
    FOREIGN KEY (createdfrom_id) REFERENCES purchaseorder(id),
    FOREIGN KEY (entity_id) REFERENCES vendor(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS itemreceiptline (
    id INTEGER PRIMARY KEY,
    itemreceipt_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    orderline INTEGER,
    serialnumbers TEXT,
    location_id INTEGER,
    
    FOREIGN KEY (itemreceipt_id) REFERENCES itemreceipt(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(itemreceipt_id, line)
);

-- Customer Payment
CREATE TABLE IF NOT EXISTS customerpayment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    paymentmethod_id TEXT,
    paymentmethod_refname TEXT,
    account_id INTEGER,
    checknum TEXT,
    payment REAL DEFAULT 0,
    unapplied REAL DEFAULT 0,
    memo TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS customerpaymentapply (
    id INTEGER PRIMARY KEY,
    customerpayment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    doc_id INTEGER NOT NULL,          -- Invoice ID
    apply INTEGER DEFAULT 0,          -- Boolean: is this line applied?
    amount REAL DEFAULT 0,
    
    FOREIGN KEY (customerpayment_id) REFERENCES customerpayment(id) ON DELETE CASCADE,
    FOREIGN KEY (doc_id) REFERENCES invoice(id),
    UNIQUE(customerpayment_id, line)
);

CREATE INDEX IF NOT EXISTS idx_customerpayment_entity ON customerpayment(entity_id);

-- Vendor Payment
CREATE TABLE IF NOT EXISTS vendorpayment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    paymentmethod_id TEXT,
    paymentmethod_refname TEXT,
    account_id INTEGER,
    checknum TEXT,
    payment REAL DEFAULT 0,
    unapplied REAL DEFAULT 0,
    memo TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES vendor(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS vendorpaymentapply (
    id INTEGER PRIMARY KEY,
    vendorpayment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    doc_id INTEGER NOT NULL,          -- Vendor Bill ID (not in Phase 1)
    apply INTEGER DEFAULT 0,
    amount REAL DEFAULT 0,
    
    FOREIGN KEY (vendorpayment_id) REFERENCES vendorpayment(id) ON DELETE CASCADE,
    UNIQUE(vendorpayment_id, line)
);

CREATE INDEX IF NOT EXISTS idx_vendorpayment_entity ON vendorpayment(entity_id);

-- Journal Entry
CREATE TABLE IF NOT EXISTS journalentry (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    subsidiary_id INTEGER,
    trandate TEXT,
    memo TEXT,
    approved INTEGER DEFAULT 1,
    reversaldate TEXT,
    reversaldefer INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS journalentryline (
    id INTEGER PRIMARY KEY,
    journalentry_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    account_id INTEGER,
    account_refname TEXT,
    debit REAL DEFAULT 0,
    credit REAL DEFAULT 0,
    memo TEXT,
    entity_id INTEGER,
    entity_type TEXT,
    department_id INTEGER,
    class_id INTEGER,
    location_id INTEGER,
    
    FOREIGN KEY (journalentry_id) REFERENCES journalentry(id) ON DELETE CASCADE,
    UNIQUE(journalentry_id, line)
);

CREATE INDEX IF NOT EXISTS idx_journalentry_trandate ON journalentry(trandate);

7.4.4 Seed Data Examples

json

// data/seed/contact.json
[
    {
        "id": "200",
        "entityId": "Alice Johnson",
        "firstName": "Alice",
        "lastName": "Johnson",
        "email": "alice.johnson@acme.com",
        "phone": "555-1001",
        "mobilePhone": "555-1001-M",
        "title": "Purchasing Manager",
        "company": {"id": "100"},
        "companyType": "customer",
        "subsidiary": {"id": "2"},
        "isPrimary": true,
        "isInactive": false
    },
    {
        "id": "201",
        "entityId": "Bob Williams",
        "firstName": "Bob",
        "lastName": "Williams",
        "email": "bob.williams@acme.com",
        "phone": "555-1002",
        "title": "Accounts Payable",
        "company": {"id": "100"},
        "companyType": "customer",
        "subsidiary": {"id": "2"},
        "isPrimary": false,
        "isInactive": false
    },
    {
        "id": "202",
        "entityId": "Carol Davis",
        "firstName": "Carol",
        "lastName": "Davis",
        "email": "carol.davis@globex.com",
        "phone": "555-2001",
        "title": "Procurement Director",
        "company": {"id": "101"},
        "companyType": "customer",
        "subsidiary": {"id": "2"},
        "isPrimary": true,
        "isInactive": false
    }
]

json

// data/seed/opportunity.json
[
    {
        "id": "3001",
        "tranId": "OPTY-3001",
        "title": "Acme Corp - Q2 Widget Expansion",
        "entity": {"id": "100"},
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "1"},
        "status": {"id": "A", "refName": "In Progress"},
        "probability": 75.0,
        "projectedTotal": 15000.00,
        "weightedTotal": 11250.00,
        "expectedCloseDate": "2024-06-30",
        "memo": "Customer interested in expanding widget order for Q2",
        "tranDate": "2024-03-15",
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 100,
                    "rate": 99.99,
                    "amount": 9999.00,
                    "description": "Standard Widgets"
                },
                {
                    "line": 2,
                    "item": {"id": "501"},
                    "quantity": 50,
                    "rate": 100.02,
                    "amount": 5001.00,
                    "description": "Premium Widgets"
                }
            ]
        }
    },
    {
        "id": "3002",
        "tranId": "OPTY-3002",
        "title": "Globex - New Account Setup",
        "entity": {"id": "101"},
        "subsidiary": {"id": "2"},
        "salesRep": {"id": "2"},
        "status": {"id": "B", "refName": "Proposal"},
        "probability": 50.0,
        "projectedTotal": 25000.00,
        "weightedTotal": 12500.00,
        "expectedCloseDate": "2024-05-15",
        "memo": "Initial engagement with new prospect",
        "tranDate": "2024-02-20",
        "item": {
            "items": [
                {
                    "line": 1,
                    "item": {"id": "500"},
                    "quantity": 200,
                    "rate": 99.99,
                    "amount": 19998.00,
                    "description": "Standard Widgets - Bulk Order"
                },
                {
                    "line": 2,
                    "item": {"id": "502"},
                    "quantity": 1,
                    "rate": 5002.00,
                    "amount": 5002.00,
                    "description": "Implementation Services"
                }
            ]
        }
    }
]

json

// data/seed/customerPayment.json
[
    {
        "id": "4001",
        "tranId": "PYMT-4001",
        "entity": {"id": "100"},
        "subsidiary": {"id": "2"},
        "tranDate": "2024-02-01",
        "paymentMethod": {"id": "1", "refName": "Check"},
        "checkNum": "10045",
        "payment": 1500.00,
        "unapplied": 0.00,
        "memo": "Payment for January invoices",
        "apply": {
            "items": [
                {
                    "line": 1,
                    "doc": {"id": "2001"},
                    "apply": true,
                    "amount": 1500.00
                }
            ]
        }
    }
]

7.5 Sprint 4: Saved Searches + Polish (Week 7-8)
7.5.1 Goals

    Saved search list endpoint
    Saved search execution
    Pre-defined saved searches in configuration
    Integration testing complete
    Documentation updated
    Performance review and optimization

7.5.2 Tasks
Task	Description	Estimate	Dependencies
4.1	Create api/search_api.py	3h	None
4.2	Create data/saved_search.py	4h	4.1
4.3	Create data/seed/savedSearches.json	2h	4.2
4.4	Implement search listing endpoint	2h	4.1
4.5	Implement search execution	4h	4.2
4.6	Register search blueprint	1h	4.1
4.7	Write tests for saved search API	4h	4.1-4.6
4.8	End-to-end integration tests	6h	All
4.9	Performance profiling	3h	All
4.10	Performance optimization	4h	4.9
4.11	Update README.md	2h	All
4.12	Update design document	2h	All
4.13	Create Phase 2 API documentation	3h	All
4.14	Create example scripts	2h	All
4.15	Final testing and bug fixes	4h	All

Sprint 4 Deliverables:

    Complete saved search functionality
    Full integration test suite passing
    Updated documentation
    Performance benchmarks

7.5.3 Saved Search Test Cases

python

# tests/test_saved_search.py

class TestSavedSearchList:
    """Test saved search listing."""
    
    def test_list_searches(self, client, auth_headers):
        """Should return list of saved searches."""
        response = client.get(
            '/services/rest/query/v1/savedsearch',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data
        assert 'count' in data
        
        # Verify search structure
        for search in data['items']:
            assert 'id' in search
            assert 'title' in search
    
    def test_get_search_metadata(self, client, auth_headers):
        """Should return search metadata."""
        response = client.get(
            '/services/rest/query/v1/savedsearch/customsearch_active_customers',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == 'customsearch_active_customers'
        assert 'recordType' in data
    
    def test_get_nonexistent_search(self, client, auth_headers):
        """Should return 404 for nonexistent search."""
        response = client.get(
            '/services/rest/query/v1/savedsearch/nonexistent_search',
            headers=auth_headers
        )
        assert response.status_code == 404


class TestSavedSearchExecution:
    """Test saved search execution."""
    
    def test_run_filter_based_search(self, client, auth_headers):
        """Should execute filter-based search."""
        response = client.get(
            '/services/rest/query/v1/savedsearch/customsearch_active_customers/run',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data
        assert 'totalResults' in data
        
        # Verify filter was applied (all should be active)
        for item in data['items']:
            assert item.get('isInactive', False) == False
    
    def test_run_sql_based_search(self, client, auth_headers):
        """Should execute SQL-based search."""
        response = client.get(
            '/services/rest/query/v1/savedsearch/customsearch_overdue_invoices/run',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data
    
    def test_run_search_with_pagination(self, client, auth_headers):
        """Should support pagination on search results."""
        response = client.get(
            '/services/rest/query/v1/savedsearch/customsearch_active_customers/run?limit=2&offset=0',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['count'] <= 2
        assert 'hasMore' in data
    
    def test_run_nonexistent_search(self, client, auth_headers):
        """Should return 404 for nonexistent search."""
        response = client.get(
            '/services/rest/query/v1/savedsearch/nonexistent_search/run',
            headers=auth_headers
        )
        assert response.status_code == 404


class TestSavedSearchIntegration:
    """Integration tests for saved searches."""
    
    def test_search_results_match_direct_query(self, client, auth_headers):
        """Saved search results should match equivalent direct query."""
        # Run saved search
        search_response = client.get(
            '/services/rest/query/v1/savedsearch/customsearch_active_customers/run',
            headers=auth_headers
        )
        search_data = search_response.get_json()
        
        # Run equivalent direct query
        query_response = client.get(
            '/services/rest/record/v1/customer?q=isInactive IS false',
            headers=auth_headers
        )
        query_data = query_response.get_json()
        
        # Results should have same count
        assert search_data['totalResults'] == query_data['totalResults']

8. File Structure Changes
8.1 New Files (Phase 2)

text

netsuite-mock/
├── api/
│   ├── suiteql_api.py          # NEW: SuiteQL endpoint
│   └── search_api.py           # NEW: Saved search endpoints
│
├── data/
│   ├── suiteql_executor.py     # NEW: SuiteQL query execution
│   ├── filter_parser.py        # NEW: Advanced filter parsing
│   ├── saved_search.py         # NEW: Saved search management
│   ├── record_types.py         # NEW: Record type configuration
│   └── seed/
│       ├── contact.json        # NEW: Contact seed data
│       ├── opportunity.json    # NEW: Opportunity seed data
│       ├── itemFulfillment.json    # NEW
│       ├── itemReceipt.json        # NEW
│       ├── customerPayment.json    # NEW
│       ├── vendorPayment.json      # NEW
│       ├── journalEntry.json       # NEW
│       └── savedSearches.json      # NEW: Search definitions
│
└── tests/
    ├── test_suiteql.py             # NEW: SuiteQL tests
    ├── test_suiteql_advanced.py    # NEW: Advanced SuiteQL tests
    ├── test_filter_parser.py       # NEW: Filter parser tests
    ├── test_saved_search.py        # NEW: Saved search tests
    ├── test_contact.py             # NEW: Contact record tests
    ├── test_opportunity.py         # NEW: Opportunity record tests
    └── test_phase2_integration.py  # NEW: Phase 2 integration tests

8.2 Modified Files
File	Modifications
server.py	Register new blueprints (suiteql_bp, search_bp)
config.py	Add Phase 2 configuration options
data/schema.sql	Add new table definitions
data/store.py	Support parsed filters, sorting, new record types
data/seed_loader.py	Load new seed files, handle new record types
api/record_api.py	Integrate advanced filter parser
tests/conftest.py	Add fixtures for Phase 2 testing
8.3 Updated server.py

python

# server.py (Phase 2 updates)

from flask import Flask
from config import Config
from auth.tba_validator import TBAValidator
from api.record_api import record_bp
from api.suiteql_api import suiteql_bp      # NEW
from api.search_api import search_bp         # NEW
from data.store import init_db

def create_app(config_class=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    
    if config_class:
        app.config.from_object(config_class)
    else:
        app.config.from_object(Config)
    
    # Initialize database
    init_db(
        app.config['DATABASE_PATH'],
        app.config['SCHEMA_PATH'],
        app.config['SEED_DATA_DIR'],
        app.config.get('RESET_DB_ON_STARTUP', False)
    )
    
    # Initialize authentication
    auth = TBAValidator(strict_mode=app.config.get('STRICT_AUTH', False))
    app.auth = auth
    
    # Register blueprints
    app.register_blueprint(record_bp, url_prefix='/services/rest/record/v1')
    app.register_blueprint(suiteql_bp, url_prefix='/services/rest/query/v1')  # NEW
    app.register_blueprint(search_bp, url_prefix='/services/rest/query/v1')   # NEW
    
    # Register error handlers
    register_error_handlers(app)
    
    # Utility endpoints
    register_utility_endpoints(app)
    
    return app

9. Testing Strategy
9.1 Test Categories (Phase 2)
Category	Purpose	Files	Coverage Target
Unit Tests	Test individual components	test_filter_parser.py, test_suiteql_executor.py	90%
API Tests	Test endpoint behavior	test_suiteql.py, test_saved_search.py	85%
Record Type Tests	Test new record types	test_contact.py, test_opportunity.py	80%
Integration Tests	End-to-end workflows	test_phase2_integration.py	75%
Regression Tests	Ensure Phase 1 still works	test_records.py, test_compatibility.py	100% pass
9.2 Test Data Strategy

python

# tests/conftest.py (Phase 2 additions)

import pytest

@pytest.fixture
def phase2_seed_data():
    """Additional seed data for Phase 2 tests."""
    return {
        'contacts': [
            {'id': '200', 'firstName': 'Test', 'lastName': 'Contact', 'company': {'id': '100'}},
        ],
        'opportunities': [
            {'id': '3001', 'tranId': 'OPTY-TEST', 'entity': {'id': '100'}, 'probability': 50},
        ],
        'savedSearches': [
            {'id': 'test_search', 'recordType': 'customer', 'filters': []},
        ]
    }

@pytest.fixture
def suiteql_test_cases():
    """Test cases for SuiteQL translation."""
    return [
        {
            'input': 'SELECT id, companyName FROM customer',
            'expected_contains': 'companyname',  # Should be lowercase
            'should_succeed': True
        },
        {
            'input': 'DELETE FROM customer',
            'should_succeed': False,
            'expected_status': 403
        },
        # ... more test cases
    ]

9.3 Integration Test Scenarios

python

# tests/test_phase2_integration.py

class TestPhase2Integration:
    """End-to-end integration tests for Phase 2 features."""
    
    def test_create_opportunity_to_sales_order_workflow(self, client, auth_headers):
        """
        Test workflow: Create opportunity -> Convert to sales order.
        """
        # 1. Create opportunity
        opty_data = {
            'tranId': 'OPTY-INT-001',
            'title': 'Integration Test Opportunity',
            'entity': {'id': '100'},
            'subsidiary': {'id': '2'},
            'probability': 80,
            'projectedTotal': 5000.00,
            'item': {
                'items': [
                    {'line': 1, 'item': {'id': '500'}, 'quantity': 10, 'rate': 500}
                ]
            }
        }
        
        opty_response = client.post(
            '/services/rest/record/v1/opportunity',
            headers=auth_headers,
            json=opty_data
        )
        assert opty_response.status_code == 201
        opty = opty_response.get_json()
        
        # 2. Query opportunity via SuiteQL
        query_response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': f"SELECT id, title, probability FROM opportunity WHERE tranid = 'OPTY-INT-001'"}
        )
        assert query_response.status_code == 200
        query_data = query_response.get_json()
        assert query_data['totalResults'] == 1
        
        # 3. Create sales order (simulating conversion)
        so_data = {
            'tranId': 'SO-INT-001',
            'entity': {'id': '100'},
            'subsidiary': {'id': '2'},
            'memo': f"Created from opportunity {opty['id']}",
            'item': opty_data['item']
        }
        
        so_response = client.post(
            '/services/rest/record/v1/salesOrder',
            headers=auth_headers,
            json=so_data
        )
        assert so_response.status_code == 201
    
    def test_suiteql_and_record_api_consistency(self, client, auth_headers):
        """
        Verify SuiteQL and Record API return consistent data.
        """
        # Get customer via Record API
        record_response = client.get(
            '/services/rest/record/v1/customer/100',
            headers=auth_headers
        )
        record_data = record_response.get_json()
        
        # Get same customer via SuiteQL
        query_response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyname, balance FROM customer WHERE id = 100'}
        )
        query_data = query_response.get_json()
        
        # Compare key fields
        assert query_data['items'][0]['id'] == int(record_data['id'])
        assert query_data['items'][0]['balance'] == record_data['balance']
    
    def test_saved_search_matches_suiteql(self, client, auth_headers):
        """
        Verify saved search results match equivalent SuiteQL query.
        """
        # Execute saved search
        search_response = client.get(
            '/services/rest/query/v1/savedsearch/customsearch_high_value_customers/run',
            headers=auth_headers
        )
        search_data = search_response.get_json()
        
        # Execute equivalent SuiteQL
        query_response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyname, balance FROM customer WHERE balance > 10000 ORDER BY balance DESC'}
        )
        query_data = query_response.get_json()
        
        # Should have same total results
        assert search_data['totalResults'] == query_data['totalResults']
    
    def test_contact_customer_relationship(self, client, auth_headers):
        """
        Test contact and customer relationship integrity.
        """
        # Get customer
        customer_response = client.get(
            '/services/rest/record/v1/customer/100',
            headers=auth_headers
        )
        customer = customer_response.get_json()
        
        # Query contacts for this customer
        query_response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': f"SELECT id, firstname, lastname, email FROM contact WHERE company_id = 100 AND company_type = 'customer'"}
        )
        contacts = query_response.get_json()
        
        # Should find contacts
        assert contacts['totalResults'] > 0
        
        # Get primary contact
        primary_contacts = [c for c in contacts['items'] if c.get('isprimary')]
        assert len(primary_contacts) <= 1  # Should have at most one primary

9.4 Performance Tests

python

# tests/test_performance.py

import time
import pytest

class TestPerformance:
    """Performance benchmarks for Phase 2."""
    
    @pytest.mark.performance
    def test_suiteql_simple_query_performance(self, client, auth_headers):
        """Simple SuiteQL query should complete in < 100ms."""
        start = time.time()
        
        for _ in range(10):
            response = client.post(
                '/services/rest/query/v1/suiteql',
                headers=auth_headers,
                json={'q': 'SELECT id, companyname FROM customer LIMIT 100'}
            )
            assert response.status_code == 200
        
        elapsed = (time.time() - start) / 10
        assert elapsed < 0.1, f"Average query time {elapsed:.3f}s exceeds 100ms"
    
    @pytest.mark.performance
    def test_suiteql_join_query_performance(self, client, auth_headers):
        """JOIN query should complete in < 200ms."""
        query = """
            SELECT c.id, c.companyname, s.name
            FROM customer c
            INNER JOIN subsidiary s ON c.subsidiary_id = s.id
            LIMIT 100
        """
        
        start = time.time()
        
        for _ in range(10):
            response = client.post(
                '/services/rest/query/v1/suiteql',
                headers=auth_headers,
                json={'q': query}
            )
            assert response.status_code == 200
        
        elapsed = (time.time() - start) / 10
        assert elapsed < 0.2, f"Average query time {elapsed:.3f}s exceeds 200ms"
    
    @pytest.mark.performance
    def test_advanced_filter_performance(self, client, auth_headers):
        """Advanced filter should complete in < 100ms."""
        start = time.time()
        
        for _ in range(10):
            response = client.get(
                '/services/rest/record/v1/customer?q=balance GT 0 AND subsidiary_id IS 2',
                headers=auth_headers
            )
            assert response.status_code == 200
        
        elapsed = (time.time() - start) / 10
        assert elapsed < 0.1, f"Average query time {elapsed:.3f}s exceeds 100ms"

10. Risk Assessment & Mitigations
10.1 Technical Risks
Risk	Probability	Impact	Mitigation
SuiteQL translation incomplete	Medium	High	Focus on common patterns; document limitations
SQL injection in SuiteQL	Low	Critical	Strict security validation; parameterized queries
Performance degradation with JOINs	Medium	Medium	Add database indexes; query optimization
Breaking changes to Phase 1	Low	High	Comprehensive regression tests
Complex transaction table queries	High	Medium	Require type filter; document limitation
10.2 Schedule Risks
Risk	Probability	Impact	Mitigation
Underestimated complexity	Medium	Medium	Buffer time in each sprint
Scope creep	Medium	Medium	Strict prioritization; defer to Phase 3
Testing takes longer than expected	Medium	Low	Parallel test development
10.3 Mitigation Strategies
10.3.1 SuiteQL Translation Limitations

python

# Document supported vs unsupported features clearly

SUITEQL_SUPPORTED = """
Supported SuiteQL Features:
- SELECT with column list or *
- WHERE with comparison operators
- AND, OR logical operators
- ORDER BY
- LIMIT, OFFSET (pagination)
- INNER JOIN, LEFT JOIN
- COUNT, SUM, AVG, MIN, MAX
- GROUP BY, HAVING
- LIKE for pattern matching
- IN for set membership
- Subqueries in WHERE clause
"""

SUITEQL_UNSUPPORTED = """
Unsupported SuiteQL Features (Phase 2):
- CONNECT BY (hierarchical queries)
- Custom fields (custbody_*, custcol_*)
- Formula fields
- BUILTIN.RELATIVE_RANGES
- Multi-currency conversions
- Saved search joins
"""

10.3.2 Security Validation

python

# Comprehensive security checks in suiteql_executor.py

def _validate_security(self, query: str) -> None:
    """Multi-layer security validation."""
    
    # Layer 1: Block dangerous keywords
    for pattern in self.BLOCKED_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            raise SuiteQLSecurityError(f"Blocked operation detected")
    
    # Layer 2: Must start with SELECT
    if not query.strip().upper().startswith('SELECT'):
        raise SuiteQLSecurityError("Only SELECT queries are permitted")
    
    # Layer 3: Check for multiple statements
    if ';' in query[:-1]:  # Allow trailing semicolon
        raise SuiteQLSecurityError("Multiple statements not permitted")
    
    # Layer 4: Limit query complexity
    if query.count('SELECT') > 5:  # Limit subquery depth
        raise SuiteQLSecurityError("Query too complex")

10.4 Rollback Plan

If Phase 2 features cause issues:

    Feature Flags: Add configuration to disable Phase 2 features

    python

    # config.py
    ENABLE_SUITEQL = os.environ.get('ENABLE_SUITEQL', 'true').lower() == 'true'
    ENABLE_SAVED_SEARCH = os.environ.get('ENABLE_SAVED_SEARCH', 'true').lower() == 'true'
    ENABLE_ADVANCED_FILTERS = os.environ.get('ENABLE_ADVANCED_FILTERS', 'true').lower() == 'true'

    Versioned Endpoints: Keep Phase 1 endpoints unchanged

    text

    /services/rest/record/v1/...  # Phase 1 (unchanged)
    /services/rest/query/v1/...   # Phase 2 (new)

    Database Migrations: Schema changes are additive only
        New tables added, existing tables unchanged
        Easy to roll back by ignoring new tables

Appendices
Appendix A: Phase 2 API Quick Reference

text

# SuiteQL
POST /services/rest/query/v1/suiteql
Body: {"q": "SELECT ... FROM ... WHERE ..."}

# Saved Searches
GET  /services/rest/query/v1/savedsearch
GET  /services/rest/query/v1/savedsearch/{id}
GET  /services/rest/query/v1/savedsearch/{id}/run

# New Record Types (via Record API)
GET/POST/PATCH/DELETE /services/rest/record/v1/contact/{id}
GET/POST/PATCH/DELETE /services/rest/record/v1/opportunity/{id}
GET/POST/PATCH/DELETE /services/rest/record/v1/itemFulfillment/{id}
GET/POST/PATCH/DELETE /services/rest/record/v1/customerPayment/{id}
GET/POST/PATCH/DELETE /services/rest/record/v1/vendorPayment/{id}
GET/POST/PATCH/DELETE /services/rest/record/v1/journalEntry/{id}

# Advanced Filtering (on all list endpoints)
GET /services/rest/record/v1/{type}?q=field GT value AND field2 CONTAINS "text"

Appendix B: SuiteQL to SQLite Translation Examples
SuiteQL	SQLite
companyName	companyname
salesRep	salesrep_id
subsidiary.name	JOIN to subsidiary table
NVL(field, 'default')	COALESCE(field, 'default')
TO_DATE('2024-01-01', 'YYYY-MM-DD')	DATE('2024-01-01')
BUILTIN.DF(subsidiary)	subsidiary_id (or JOIN for name)
transaction WHERE type='SalesOrd'	salesorder
Appendix C: Filter Operator Reference
Operator	Example	SQL Equivalent
IS	status IS "Active"	status = 'Active'
ISNOT	status ISNOT "Inactive"	status != 'Inactive'
GT	balance GT 1000	balance > 1000
GTE	balance GTE 1000	balance >= 1000
LT	balance LT 500	balance < 500
LTE	balance LTE 500	balance <= 500
CONTAINS	name CONTAINS "Corp"	name LIKE '%Corp%'
STARTSWITH	name STARTSWITH "Acme"	name LIKE 'Acme%'
ENDSWITH	email ENDSWITH ".com"	email LIKE '%.com'
ISEMPTY	salesRep ISEMPTY	salesrep_id IS NULL
ISNOTEMPTY	email ISNOTEMPTY	email IS NOT NULL
IN	id IN [1,2,3]	id IN (1,2,3)

End of Phase 2 Build Plan
Claude Opus 4.5
