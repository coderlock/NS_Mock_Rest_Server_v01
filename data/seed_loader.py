"""
Seed data loader for NetSuite Mock Server.

Loads JSON seed files and imports them into SQLite database.
"""

import json
import logging
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional


logger = logging.getLogger(__name__)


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
        logger.info(f"SeedLoader initialized with directory: {self.seed_dir}")
    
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
            logger.info(f"Loaded {count} {record_type} records")
        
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
            logger.warning(f"Seed file not found: {file_path}")
            return 0
        
        with open(file_path, 'r') as f:
            records = json.load(f)
        
        if not isinstance(records, list):
            logger.error(f"Seed file {file_name} does not contain a list")
            return 0
        
        count = 0
        for record in records:
            try:
                self._insert_record(record_type, record)
                count += 1
            except sqlite3.Error as e:
                logger.error(f"Could not insert {record_type} {record.get('id')}: {e}")
        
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
