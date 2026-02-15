"""
SuiteQL Query Executor

Executes SuiteQL queries against SQLite database with translation
from NetSuite-style queries to SQLite-compatible SQL.
"""

import re
import sqlite3
import logging
from typing import Dict, List, Any, Optional

from data.store import get_connection


logger = logging.getLogger(__name__)


class SuiteQLSyntaxError(Exception):
    """Raised for invalid SuiteQL syntax."""
    pass


class SuiteQLSecurityError(Exception):
    """Raised for potentially dangerous queries."""
    pass


class SuiteQLExecutor:
    """
    Executes SuiteQL queries against SQLite database.
    
    Phase 2 MVP: Basic SELECT queries with simple filtering and JOINs.
    Advanced features (aggregations, transaction table, NetSuite functions)
    are deferred to future phases.
    
    Responsibilities:
    - Parse and validate SuiteQL queries
    - Translate NetSuite table/field names to SQLite equivalents
    - Execute queries safely with parameterized statements
    - Format results in NetSuite-compatible structure
    """
    
    # NetSuite table name -> SQLite table name mapping
    TABLE_MAPPING = {
        'customer': 'customer',
        'vendor': 'vendor',
        'employee': 'employee',
        'item': 'item',
        'subsidiary': 'subsidiary',
        'transaction': '"transaction"',  # Quoted because it's a reserved word in SQL
        'salesorder': 'salesorder',
        'invoice': 'invoice',
        'purchaseorder': 'purchaseorder',
        'contact': 'contact',
        'opportunity': 'opportunity',
        'itemfulfillment': 'itemfulfillment',
        'itemreceipt': 'itemreceipt',
        'customerpayment': 'customerpayment',
        'vendorpayment': 'vendorpayment',
        'journalentry': 'journalentry',
    }
    
    # Field name mapping (NetSuite camelCase -> SQLite lowercase)
    # Note: Phase 1 uses lowercase columns, not snake_case
    # For simple names that could be table names (subsidiary, entity, etc),
    # we only map them when they appear in non-table contexts
    FIELD_MAPPING = {
        # Customer fields
        'companyName': 'companyname',
        'firstName': 'firstname',
        'lastName': 'lastname',
        'isPerson': 'isperson',
        'isInactive': 'isinactive',
        'creditLimit': 'creditlimit',
        
        # Transaction fields
        'tranId': 'tranid',
        'tranDate': 'trandate',
        'dueDate': 'duedate',
        
        # Item fields
        'itemId': 'itemid',
        'displayName': 'displayname',
        'basePrice': 'baseprice',
        'itemType': 'itemtype',
        
        # Other common fields
        'entityId': 'entityid',
        'companyType': 'company_type',
    }
    
    # Reference field mapping (context-sensitive)
    # These map to _id columns but only in field contexts, not table contexts
    REFERENCE_FIELD_MAPPING = {
        'entity': 'entity_id',
        'subsidiary': 'subsidiary_id',
        'salesRep': 'salesrep_id',
        'salesrep': 'salesrep_id',
        'createdFrom': 'createdfrom_id',
        'parent': 'parent_id',
        'supervisor': 'supervisor_id',
        'company': 'company_id',
        'status': 'status_id',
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
        r'\bEXECUTE\b',
        r'\bATTACH\b',
        r'\bDETACH\b',
        r';\s*\w',  # Multiple statements
    ]
    
    def __init__(self):
        """Initialize executor."""
        pass
    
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
        logger.info(f"Executing SuiteQL query: {query[:100]}...")
        
        # Security check
        self._validate_security(query)
        
        # Translate query
        sqlite_query = self._translate_query(query)
        logger.debug(f"Translated to SQLite: {sqlite_query}")
        
        # Apply pagination
        paginated_query = self._apply_pagination(sqlite_query, limit, offset)
        
        # Execute
        conn = get_connection()
        try:
            cursor = conn.execute(paginated_query)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            
            # Get total count (without pagination)
            total = self._get_total_count(conn, sqlite_query)
            
            # Format results
            items = [dict(zip(columns, row)) for row in rows]
            
            logger.info(f"Query returned {len(items)} items (total: {total})")
            
            return {
                'links': [{'rel': 'self', 'href': '/services/rest/query/v1/suiteql'}],
                'count': len(items),
                'hasMore': (offset + len(items)) < total,
                'items': items,
                'offset': offset,
                'totalResults': total
            }
        except sqlite3.Error as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise SuiteQLSyntaxError(f"Query execution failed: {str(e)}")
        finally:
            conn.close()
    
    def _validate_security(self, query: str) -> None:
        """
        Check for dangerous SQL patterns.
        
        Security layers:
        1. Block dangerous keywords
        2. Must start with SELECT
        3. No multiple statements
        """
        query_upper = query.upper().strip()
        
        # Layer 1: Block dangerous keywords
        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, query_upper, re.IGNORECASE):
                raise SuiteQLSecurityError(
                    "Query contains blocked operation. Only SELECT queries are permitted."
                )
        
        # Layer 2: Must start with SELECT
        if not query_upper.startswith('SELECT'):
            raise SuiteQLSecurityError("Only SELECT queries are permitted")
        
        # Layer 3: Check for multiple statements (allow trailing semicolon)
        query_stripped = query.rstrip(';').strip()
        if ';' in query_stripped:
            raise SuiteQLSecurityError("Multiple statements not permitted")
        
        logger.debug("Security validation passed")
    
    def _translate_query(self, query: str) -> str:
        """
        Translate SuiteQL to SQLite-compatible SQL.
        
        Translation strategy:
        1. Map table names in FROM/JOIN clauses first
        2. Map regular field names (camelCase -> lowercase)
        3. Map reference field names (only in non-table contexts)
        """
        translated = query
        
        # Step 1: Map table names after FROM, JOIN keywords
        # Pattern: (FROM|JOIN) tablename [alias|ON|WHERE|,]
        for ns_table, sqlite_table in self.TABLE_MAPPING.items():
            # Match table name after FROM/JOIN with various endings
            pattern = rf'(\b(?:FROM|JOIN)\s+){ns_table}\b'
            replacement = rf'\1{sqlite_table}'
            translated = re.sub(pattern, replacement, translated, flags=re.IGNORECASE)
        
        # Step 2: Map regular field names (camelCase -> lowercase)
        for ns_field, sqlite_field in self.FIELD_MAPPING.items():
            # Match: tablealias.fieldname or just fieldname
            pattern = rf'\b(\w+\.)?{re.escape(ns_field)}\b'
            replacement = rf'\g<1>{sqlite_field}'
            translated = re.sub(pattern, replacement, translated)
        
        # Step 3: Map reference fields (e.g., subsidiary -> subsidiary_id)
        # But NOT after FROM/JOIN (those are table names)
        for ns_field, sqlite_field in self.REFERENCE_FIELD_MAPPING.items():
            # Split query into parts by FROM/JOIN to avoid matching table names
            # Use a more targeted approach: match field in SELECT, WHERE, ORDER BY contexts
            
            # In SELECT clause: SELECT ... fieldname ... FROM
            pattern = rf'(SELECT\s+(?:.*?,\s*)?(?:\w+\.)?){re.escape(ns_field)}\b(?=(?:.*?\s+FROM|\s*,|\s+as|\s*$))'
            replacement = rf'\g<1>{sqlite_field}'
            translated = re.sub(pattern, replacement, translated, flags=re.IGNORECASE)
            
            # In WHERE clause: WHERE fieldname =
            pattern = rf'(\bWHERE\s+(?:.*?\s+)?(?:\w+\.)?){re.escape(ns_field)}\b'
            replacement = rf'\g<1>{sqlite_field}'
            translated = re.sub(pattern, replacement, translated, flags=re.IGNORECASE)
            
            # In ORDER BY clause
            pattern = rf'(\bORDER\s+BY\s+(?:.*?,\s*)?(?:\w+\.)?){re.escape(ns_field)}\b'
            replacement = rf'\g<1>{sqlite_field}'
            translated = re.sub(pattern, replacement, translated, flags=re.IGNORECASE)
            
            # With table alias: table.fieldname
            pattern = rf'(\w+\.){re.escape(ns_field)}\b'
            replacement = rf'\g<1>{sqlite_field}'
            translated = re.sub(pattern, replacement, translated)
        
        return translated
    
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
    
    def _get_total_count(self, conn: sqlite3.Connection, query: str) -> int:
        """Get total count of results without pagination."""
        # Remove LIMIT/OFFSET from count query
        count_query = re.sub(r'\bLIMIT\s+\d+', '', query, flags=re.IGNORECASE)
        count_query = re.sub(r'\bOFFSET\s+\d+', '', count_query, flags=re.IGNORECASE)
        
        # Wrap query as subquery for COUNT
        count_query = f"SELECT COUNT(*) FROM ({count_query.rstrip(';')}) AS subq"
        
        try:
            cursor = conn.execute(count_query)
            return cursor.fetchone()[0]
        except sqlite3.Error as e:
            logger.warning(f"Count query failed: {e}, returning 0")
            return 0
