"""
SQLite-based data store for NetSuite Mock Server.

Provides CRUD operations with automatic relationship resolution
using SQL JOINs.
"""

import sqlite3
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

from data.seed_loader import SeedLoader
from data.filter_parser import FilterExpression, FilterParser


logger = logging.getLogger(__name__)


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
    
    logger.info(f"Initializing database at {db_path}")
    
    # Create directory if needed
    if db_path != ':memory:':
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        if reset and Path(db_path).exists():
            logger.info(f"Resetting database: removing {db_path}")
            Path(db_path).unlink()
    
    conn = sqlite3.connect(db_path)
    
    # Load and execute schema
    schema_file = Path(schema_path)
    if schema_file.exists():
        logger.info(f"Loading schema from {schema_path}")
        with open(schema_file, 'r') as f:
            conn.executescript(f.read())
    else:
        logger.error(f"Schema file not found: {schema_path}")
    
    # Check if data needs to be seeded
    cursor = conn.execute("SELECT COUNT(*) FROM subsidiary")
    count = cursor.fetchone()[0]
    
    if count == 0:
        logger.info("Loading seed data...")
        loader = SeedLoader(conn, seed_dir)
        results = loader.load_all()
        logger.info(f"Seed data loaded: {results}")
    else:
        logger.info(f"Database already contains data ({count} subsidiaries)")
    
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
        'purchaseorder': 'purchaseorder',
        # Phase 2 record types
        'contact': 'contact',
        'opportunity': 'opportunity',
        'itemFulfillment': 'itemfulfillment',
        'itemfulfillment': 'itemfulfillment',
        'itemReceipt': 'itemreceipt',
        'itemreceipt': 'itemreceipt',
        'customerPayment': 'customerpayment',
        'customerpayment': 'customerpayment',
        'vendorPayment': 'vendorpayment',
        'vendorpayment': 'vendorpayment',
        'journalEntry': 'journalentry',
        'journalentry': 'journalentry'
    }
    
    # Line item table mapping
    LINE_TABLES = {
        'salesorder': 'salesorderline',
        'invoice': 'invoiceline',
        'purchaseorder': 'purchaseorderline',
        # Phase 2 with line items
        'opportunity': 'opportunityline',
        'itemfulfillment': 'itemfulfillmentline',
        'itemreceipt': 'itemreceiptline',
        'customerpayment': 'customerpaymentapply',
        'vendorpayment': 'vendorpaymentapply',
        'journalentry': 'journalentryline'
    }
    
    # Foreign key column for line tables
    LINE_FK = {
        'salesorderline': 'salesorder_id',
        'invoiceline': 'invoice_id',
        'purchaseorderline': 'purchaseorder_id',
        # Phase 2 line tables
        'opportunityline': 'opportunity_id',
        'itemfulfillmentline': 'itemfulfillment_id',
        'itemreceiptline': 'itemreceipt_id',
        'customerpaymentapply': 'customerpayment_id',
        'vendorpaymentapply': 'vendorpayment_id',
        'journalentryline': 'journalentry_id'
    }
    
    # Sublist name for each record type (what field in JSON response)
    SUBLIST_NAMES = {
        'salesorder': 'item',
        'invoice': 'item',
        'purchaseorder': 'item',
        'opportunity': 'item',
        'itemfulfillment': 'item',
        'itemreceipt': 'item',
        'customerpayment': 'apply',
        'vendorpayment': 'apply',
        'journalentry': 'line'
    }

    
    def __init__(self):
        """Initialize the data store."""
        logger.debug("DataStore instance created")
    
    def _get_table_name(self, record_type: str) -> str:
        """Get the table name for a record type."""
        return self.TABLE_NAMES.get(record_type, record_type.lower())
    
    def _normalize_record_type(self, record_type: str) -> str:
        """Normalize record type to standard form."""
        mapping = {
            'salesorder': 'salesOrder',
            'purchaseorder': 'purchaseOrder',
            'itemfulfillment': 'itemFulfillment',
            'itemreceipt': 'itemReceipt',
            'customerpayment': 'customerPayment',
            'vendorpayment': 'vendorPayment',
            'journalentry': 'journalEntry'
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
                logger.debug(f"Record not found: {record_type}/{record_id}")
                return None
            
            record = self._format_record(normalized_type, dict(row))
            
            # Add line items for transaction types
            if table in self.LINE_TABLES:
                sublist_name = self.SUBLIST_NAMES.get(table, 'item')
                record[sublist_name] = {
                    'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{normalized_type}/{record_id}/{sublist_name}'}],
                    'items': self.get_sublist(normalized_type, record_id, sublist_name)
                }
            
            logger.debug(f"Retrieved record: {record_type}/{record_id}")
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
              parsed_filter: FilterExpression = None,
              limit: int = 100, offset: int = 0,
              sort_by: str = None, sort_order: str = 'ASC') -> List[Dict]:
        """
        Query records with optional filtering.
        
        Args:
            record_type: Type of record
            filters: Field-value filter pairs (legacy, for backward compatibility)
            parsed_filter: Parsed FilterExpression for advanced filtering
            limit: Maximum records to return
            offset: Records to skip
            sort_by: Field to sort by (default: id)
            sort_order: Sort order ASC or DESC (default: ASC)
        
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
            
            # Handle filters (legacy dict or new parsed filter)
            if parsed_filter and parsed_filter.conditions:
                parser = FilterParser()
                where_clause, where_params = parser.to_sql(parsed_filter)
                sql += f' WHERE {where_clause}'
                params.extend(where_params)
            elif filters:
                # Legacy dict-based filters for backward compatibility
                conditions = []
                for field, value in filters.items():
                    # Map camelCase to lowercase (Phase 1 compatibility)
                    db_field = field.lower()
                    conditions.append(f'{db_field} = ?')
                    params.append(value)
                sql += ' WHERE ' + ' AND '.join(conditions)
            
            # Add sorting
            sort_field = sort_by.lower() if sort_by else 'id'
            sort_direction = sort_order.upper() if sort_order in ['ASC', 'DESC'] else 'ASC'
            sql += f' ORDER BY {sort_field} {sort_direction}'
            
            # Add pagination
            sql += f' LIMIT ? OFFSET ?'
            params.extend([limit, offset])
            
            logger.debug(f"Query: {sql} with params {params}")
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            
            # Fetch full records
            records = []
            for row in rows:
                record = self.get(record_type, str(row['id']))
                if record:
                    records.append(record)
            
            logger.debug(f"Query returned {len(records)} records")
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
            sublist_id: Sublist identifier (e.g., 'item', 'apply', 'line')
        
        Returns:
            List of formatted line items
        """
        conn = get_connection()
        table = self._get_table_name(record_type)
        line_table = self.LINE_TABLES.get(table)
        
        if not line_table:
            conn.close()
            return []
        
        try:
            fk_column = self.LINE_FK[line_table]
            
            # Different query based on sublist type
            if sublist_id == 'item':
                # Item-based sublists: opportunity, itemfulfillment, itemreceipt, salesOrder, etc.
                cursor = conn.execute(f'''
                    SELECT l.*, i.displayname as item_name
                    FROM {line_table} l
                    LEFT JOIN item i ON l.item_id = i.id
                    WHERE l.{fk_column} = ?
                    ORDER BY l.line
                ''', (record_id,))
            elif sublist_id == 'apply':
                # Apply sublists: customerPayment, vendorPayment
                if line_table == 'customerpaymentapply':
                    cursor = conn.execute(f'''
                        SELECT a.*, i.tranid as invoice_tranid
                        FROM {line_table} a
                        LEFT JOIN invoice i ON a.doc_id = i.id
                        WHERE a.{fk_column} = ?
                        ORDER BY a.line
                    ''', (record_id,))
                else:
                    # vendorPaymentApply doesn't have bill reference
                    cursor = conn.execute(f'''
                        SELECT *
                        FROM {line_table}
                        WHERE {fk_column} = ?
                        ORDER BY line
                    ''', (record_id,))
            elif sublist_id == 'line':
                # Line sublists: journalEntry
                cursor = conn.execute(f'''
                    SELECT *
                    FROM {line_table}
                    WHERE {fk_column} = ?
                    ORDER BY line
                ''', (record_id,))
            else:
                return []
            
            rows = cursor.fetchall()
            
            return [self._format_line_item(sublist_id, dict(row)) for row in rows]
            
        finally:
            conn.close()
    
    def get_record_count(self, record_type: str, 
                        filters: Dict = None,
                        parsed_filter: FilterExpression = None) -> int:
        """Get total count of records of a type with optional filtering."""
        conn = get_connection()
        table = self._get_table_name(record_type)
        
        try:
            sql = f'SELECT COUNT(*) as cnt FROM {table}'
            params = []
            
            # Handle filters (legacy dict or new parsed filter)
            if parsed_filter and parsed_filter.conditions:
                parser = FilterParser()
                where_clause, where_params = parser.to_sql(parsed_filter)
                sql += f' WHERE {where_clause}'
                params.extend(where_params)
            elif filters:
                # Legacy dict-based filters
                conditions = []
                for field, value in filters.items():
                    db_field = field.lower()
                    conditions.append(f'{db_field} = ?')
                    params.append(value)
                sql += ' WHERE ' + ' AND '.join(conditions)
            
            cursor = conn.execute(sql, params)
            return cursor.fetchone()['cnt']
        finally:
            conn.close()
    
    def get_record_types(self) -> List[str]:
        """Get list of available record types."""
        return ['subsidiary', 'employee', 'customer', 'vendor', 'item',
                'salesOrder', 'invoice', 'purchaseOrder',
                # Phase 2 types
                'contact', 'opportunity', 'itemFulfillment', 'itemReceipt',
                'customerPayment', 'vendorPayment', 'journalEntry']
    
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
            flat_data = self._flatten_for_insert(data, normalized_type)
            
            # Build INSERT statement
            columns = ', '.join(flat_data.keys())
            placeholders = ', '.join(['?' for _ in flat_data])
            
            cursor = conn.execute(
                f'INSERT INTO {table} ({columns}) VALUES ({placeholders})',
                list(flat_data.values())
            )
            
            new_id = cursor.lastrowid
            logger.info(f"Created {record_type} with ID {new_id}")
            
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
                logger.debug(f"Created {len(line_items)} line items")
            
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
                logger.warning(f"Update failed: {record_type}/{record_id} not found")
                return None
            
            # Flatten and update
            normalized_type = self._normalize_record_type(record_type)
            flat_data = self._flatten_for_insert(data, normalized_type)
            
            if not flat_data:
                return self.get(record_type, record_id)
            
            set_clause = ', '.join([f'{k} = ?' for k in flat_data.keys()])
            params = list(flat_data.values()) + [record_id]
            
            conn.execute(f'UPDATE {table} SET {set_clause} WHERE id = ?', params)
            conn.commit()
            
            logger.info(f"Updated {record_type}/{record_id}")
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
            deleted = cursor.rowcount > 0
            
            if deleted:
                logger.info(f"Deleted {record_type}/{record_id}")
            else:
                logger.warning(f"Delete failed: {record_type}/{record_id} not found")
            
            return deleted
            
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
                'phone': row.get('phone'),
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
        
        # Phase 2 record types
        elif record_type == 'contact':
            record.update({
                'entityId': row.get('entityid'),
                'firstName': row.get('firstname'),
                'lastName': row.get('lastname'),
                'email': row.get('email'),
                'phone': row.get('phone'),
                'title': row.get('title'),
                'isInactive': bool(row.get('isinactive'))
            })
            if row.get('company_id'):
                company_type = row.get('company_type', 'customer')
                record['company'] = {
                    'id': str(row['company_id']),
                    'refName': row.get('company_name', '')
                }
        
        elif record_type == 'opportunity':
            record.update({
                'tranId': row.get('tranid'),
                'title': row.get('title'),
                'tranDate': row.get('trandate'),
                'probability': row.get('probability'),
                'projectedTotal': row.get('projectedtotal'),
                'weightedTotal': row.get('weightedtotal'),
                'expectedCloseDate': row.get('expectedclosedate'),
                'memo': row.get('memo')
            })
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('salesrep_id'):
                salesrep_name = f"{row.get('salesrep_firstname', '')} {row.get('salesrep_lastname', '')}".strip()
                record['salesRep'] = {
                    'id': str(row['salesrep_id']),
                    'refName': salesrep_name
                }
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
        
        elif record_type == 'itemFulfillment':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'shipDate': row.get('shipdate'),
                'memo': row.get('memo'),
                'trackingNumbers': row.get('trackingnumbers')
            })
            if row.get('createdfrom_id'):
                record['createdFrom'] = {
                    'id': str(row['createdfrom_id']),
                    'refName': row.get('createdfrom_tranid', '')
                }
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('status_id'):
                record['status'] = {
                    'id': row['status_id'],
                    'refName': row.get('status_refname', '')
                }
            if row.get('shipmethod_id'):
                record['shipMethod'] = {
                    'id': row['shipmethod_id'],
                    'refName': row.get('shipmethod_refname', '')
                }
        
        elif record_type == 'itemReceipt':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'memo': row.get('memo')
            })
            if row.get('createdfrom_id'):
                record['createdFrom'] = {
                    'id': str(row['createdfrom_id']),
                    'refName': row.get('createdfrom_tranid', '')
                }
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
        
        elif record_type == 'customerPayment':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'payment': row.get('payment'),
                'unapplied': row.get('unapplied'),
                'checkNum': row.get('checknum'),
                'memo': row.get('memo')
            })
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('paymentmethod_id'):
                record['paymentMethod'] = {
                    'id': row['paymentmethod_id'],
                    'refName': row.get('paymentmethod_refname', '')
                }
        
        elif record_type == 'vendorPayment':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'payment': row.get('payment'),
                'unapplied': row.get('unapplied'),
                'checkNum': row.get('checknum'),
                'memo': row.get('memo')
            })
            if row.get('entity_id'):
                record['entity'] = {
                    'id': str(row['entity_id']),
                    'refName': row.get('entity_name', '')
                }
            if row.get('paymentmethod_id'):
                record['paymentMethod'] = {
                    'id': row['paymentmethod_id'],
                    'refName': row.get('paymentmethod_refname', '')
                }
        
        elif record_type == 'journalEntry':
            record.update({
                'tranId': row.get('tranid'),
                'tranDate': row.get('trandate'),
                'approved': bool(row.get('approved')),
                'memo': row.get('memo')
            })
            if row.get('subsidiary_id'):
                record['subsidiary'] = {
                    'id': str(row['subsidiary_id']),
                    'refName': row.get('subsidiary_name', '')
                }
        
        # Remove None values
        return {k: v for k, v in record.items() if v is not None}
    
    def _format_line_item(self, sublist_id: str, row: Dict) -> Dict:
        """Format a line item row based on sublist type."""
        if sublist_id == 'item':
            # Item-based line items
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
        
        elif sublist_id == 'apply':
            # Apply sublists for payments
            line = {
                'line': row.get('line'),
                'amount': row.get('amount')
            }
            
            if row.get('doc_id'):
                line['invoice'] = {
                    'id': str(row['doc_id']),
                    'refName': row.get('invoice_tranid', '')
                }
            
            return {k: v for k, v in line.items() if v is not None}
        
        elif sublist_id == 'line':
            # Journal entry lines
            line = {
                'line': row.get('line'),
                'account': row.get('account'),
                'debit': row.get('debit'),
                'credit': row.get('credit'),
                'memo': row.get('memo')
            }
            
            return {k: v for k, v in line.items() if v is not None}
        
        return {}
    
    def _flatten_for_insert(self, data: Dict, record_type: str = None) -> Dict:
        """Flatten nested references for database insert."""
        flat = {}
        
        # Special field mappings for Phase 2 record types
        field_mappings = {
            'contact': {
                'customer': 'company_id',
                'company': 'company_id'
            },
            'opportunity': {
                'customer': 'entity_id',
                'entity': 'entity_id',
                'employee': 'salesrep_id',
                'salesRep': 'salesrep_id'
            },
            'itemFulfillment': {
                'customer': 'entity_id',
                'entity': 'entity_id',
                'salesOrder': 'createdfrom_id',
                'createdFrom': 'createdfrom_id'
            },
            'itemReceipt': {
                'vendor': 'entity_id',
                'entity': 'entity_id',
                'purchaseOrder': 'createdfrom_id',
                'createdFrom': 'createdfrom_id'
            },
            'customerPayment': {
                'customer': 'entity_id',
                'entity': 'entity_id'
            },
            'vendorPayment': {
                'vendor': 'entity_id',
                'entity': 'entity_id'
            }
        }
        
        type_mappings = field_mappings.get(record_type, {})
        
        for key, value in data.items():
            # Skip these fields
            if key in ('id', 'links', 'item', 'apply', 'line'):
                continue
            
            # Check for special field mapping first
            if record_type and key in type_mappings:
                if isinstance(value, dict) and 'id' in value:
                    flat[type_mappings[key]] = value['id']
                continue
            
            # Convert camelCase to lowercase
            db_key = self._to_snake_case(key)
            
            if isinstance(value, dict) and 'id' in value:
                # Reference field - store just the ID
                # For Phase 2 types with special naming
                if record_type in ['customerPayment', 'vendorPayment'] and key == 'paymentMethod':
                    flat['paymentmethod_id'] = value.get('id')
                    flat['paymentmethod_refname'] = value.get('refName')
                elif record_type in ['itemFulfillment'] and key == 'shipMethod':
                    flat['shipmethod_id'] = value.get('id')
                    flat['shipmethod_refname'] = value.get('refName')
                else:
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
        """Convert camelCase to lowercase (matching database schema)."""
        # Database columns are all lowercase without underscores
        # e.g., companyName -> companyname, firstName -> firstname
        return name.lower()
    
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
