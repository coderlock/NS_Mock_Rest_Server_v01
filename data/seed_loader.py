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
        'purchaseOrder',
        # Phase 2 record types
        'contact',
        'opportunity',
        'itemFulfillment',
        'itemReceipt',
        'customerPayment',
        'vendorPayment',
        'journalEntry'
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
        # Phase 2 record types
        elif record_type == 'contact':
            self._insert_contact(record)
        elif record_type == 'opportunity':
            self._insert_opportunity(record)
        elif record_type == 'itemFulfillment':
            self._insert_item_fulfillment(record)
        elif record_type == 'itemReceipt':
            self._insert_item_receipt(record)
        elif record_type == 'customerPayment':
            self._insert_customer_payment(record)
        elif record_type == 'vendorPayment':
            self._insert_vendor_payment(record)
        elif record_type == 'journalEntry':
            self._insert_journal_entry(record)
    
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
    
    def _insert_contact(self, record: Dict) -> None:
        """Insert a contact record."""
        self.conn.execute('''
            INSERT INTO contact (id, firstname, lastname, email, phone, 
                                company_id, title, isinactive)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('firstName'),
            record.get('lastName'),
            record.get('email'),
            record.get('phone'),
            self._get_ref_id(record.get('customer') or record.get('company')),
            record.get('title'),
            1 if record.get('isInactive') else 0
        ))
    
    def _insert_opportunity(self, record: Dict) -> None:
        """Insert an opportunity record."""
        self.conn.execute('''
            INSERT INTO opportunity (id, tranid, title, entity_id, salesrep_id,
                                    projectedtotal, expectedclosedate, 
                                    probability, status_id, subsidiary_id, trandate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('title'),
            self._get_ref_id(record.get('entity') or record.get('customer')),
            self._get_ref_id(record.get('salesRep') or record.get('employee')),
            record.get('projectedTotal', 0),
            record.get('projectedEnd') or record.get('expectedCloseDate'),
            record.get('probability', 0),
            record.get('status'),
            self._get_ref_id(record.get('subsidiary')),
            record.get('tranDate')
        ))
        
        # Insert line items
        self._insert_lines('opportunityline', 'opportunity_id', record['id'],
                          record.get('item', {}).get('items', []))
    
    def _insert_item_fulfillment(self, record: Dict) -> None:
        """Insert an item fulfillment record."""
        self.conn.execute('''
            INSERT INTO itemfulfillment (id, tranid, trandate, createdfrom_id,
                                        entity_id, subsidiary_id, status_id,
                                        shipmethod_id, trackingnumbers, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('createdFrom')),
            self._get_ref_id(record.get('entity') or record.get('customer')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('shipStatus'),
            record.get('shipMethod'),
            record.get('trackingNumber') or record.get('trackingNumbers'),
            record.get('memo')
        ))
        
        # Insert line items
        self._insert_lines('itemfulfillmentline', 'itemfulfillment_id', record['id'],
                          record.get('item', {}).get('items', []))
    
    def _insert_item_receipt(self, record: Dict) -> None:
        """Insert an item receipt record."""
        self.conn.execute('''
            INSERT INTO itemreceipt (id, tranid, trandate, createdfrom_id,
                                    entity_id, subsidiary_id, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('createdFrom')),
            self._get_ref_id(record.get('entity') or record.get('vendor')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('memo')
        ))
        
        # Insert line items
        self._insert_lines('itemreceiptline', 'itemreceipt_id', record['id'],
                          record.get('item', {}).get('items', []))
    
    def _insert_customer_payment(self, record: Dict) -> None:
        """Insert a customer payment record."""
        self.conn.execute('''
            INSERT INTO customerpayment (id, tranid, trandate, entity_id,
                                        subsidiary_id, payment, paymentmethod_id,
                                        checknum, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('entity') or record.get('customer')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('payment', 0),
            record.get('paymentMethod'),
            record.get('checkNum'),
            record.get('memo')
        ))
        
        # Insert apply lines
        for apply_line in record.get('apply', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO customerpaymentapply (customerpayment_id, line,
                                                  doc_id, amount)
                VALUES (?, ?, ?, ?)
            ''', (
                record['id'],
                apply_line.get('line'),
                self._get_ref_id(apply_line.get('doc')),
                apply_line.get('amount', 0)
            ))
    
    def _insert_vendor_payment(self, record: Dict) -> None:
        """Insert a vendor payment record."""
        self.conn.execute('''
            INSERT INTO vendorpayment (id, tranid, trandate, entity_id,
                                      subsidiary_id, payment, paymentmethod_id,
                                      checknum, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('entity') or record.get('vendor')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('payment', 0),
            record.get('paymentMethod'),
            record.get('checkNum'),
            record.get('memo')
        ))
        
        # Insert apply lines
        for apply_line in record.get('apply', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO vendorpaymentapply (vendorpayment_id, line,
                                               amount)
                VALUES (?, ?, ?)
            ''', (
                record['id'],
                apply_line.get('line'),
                apply_line.get('amount', 0)
            ))
    
    def _insert_journal_entry(self, record: Dict) -> None:
        """Insert a journal entry record."""
        self.conn.execute('''
            INSERT INTO journalentry (id, tranid, trandate, subsidiary_id, memo)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('subsidiary')),
            record.get('memo')
        ))
        
        # Insert line items
        for line in record.get('line', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO journalentryline (journalentry_id, line, account,
                                             debit, credit, memo)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                record['id'],
                line.get('line'),
                line.get('account'),
                line.get('debit', 0),
                line.get('credit', 0),
                line.get('memo')
            ))
    
    def _get_ref_id(self, ref: Any) -> Optional[str]:
        """Extract ID from a reference field."""
        if ref is None:
            return None
        if isinstance(ref, dict):
            return ref.get('id')
        return ref
    
    # Phase 2 insert methods
    
    def _insert_contact(self, record: Dict) -> None:
        """Insert a contact record."""
        self.conn.execute('''
            INSERT INTO contact (id, entityid, firstname, lastname, email, phone,
                                mobilephone, fax, title, company_id, company_type,
                                subsidiary_id, isinactive, isprimary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('entityId'),
            record.get('firstName'),
            record.get('lastName'),
            record.get('email'),
            record.get('phone'),
            record.get('mobilePhone'),
            record.get('fax'),
            record.get('title'),
            self._get_ref_id(record.get('company')),
            record.get('companyType'),
            self._get_ref_id(record.get('subsidiary')),
            1 if record.get('isInactive') else 0,
            1 if record.get('isPrimary') else 0
        ))
    
    def _insert_opportunity(self, record: Dict) -> None:
        """Insert an opportunity record with lines."""
        status = record.get('status', {})
        self.conn.execute('''
            INSERT INTO opportunity (id, tranid, title, entity_id, subsidiary_id,
                                    salesrep_id, status_id, status_refname,
                                    probability, projectedtotal, weightedtotal,
                                    expectedclosedate, actualclosedate, memo, trandate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('title'),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            self._get_ref_id(record.get('salesRep')),
            status.get('id'),
            status.get('refName'),
            record.get('probability', 0),
            record.get('projectedTotal', 0),
            record.get('weightedTotal', 0),
            record.get('expectedCloseDate'),
            record.get('actualCloseDate'),
            record.get('memo'),
            record.get('tranDate')
        ))
        
        # Insert line items
        for line in record.get('item', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO opportunityline (opportunity_id, line, item_id,
                                            quantity, rate, amount, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                record['id'],
                line.get('line'),
                self._get_ref_id(line.get('item')),
                line.get('quantity', 0),
                line.get('rate', 0),
                line.get('amount', 0),
                line.get('description')
            ))
    
    def _insert_item_fulfillment(self, record: Dict) -> None:
        """Insert an item fulfillment record with lines."""
        status = record.get('status', {})
        shipmethod = record.get('shipMethod', {})
        self.conn.execute('''
            INSERT INTO itemfulfillment (id, tranid, trandate, createdfrom_id,
                                        entity_id, subsidiary_id, shipdate,
                                        status_id, status_refname,
                                        shipmethod_id, shipmethod_refname,
                                        shipaddress, trackingnumbers, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('createdFrom')),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            record.get('shipDate'),
            status.get('id'),
            status.get('refName'),
            shipmethod.get('id'),
            shipmethod.get('refName'),
            record.get('shipAddress'),
            record.get('trackingNumbers'),
            record.get('memo')
        ))
        
        # Insert line items
        for line in record.get('item', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO itemfulfillmentline (itemfulfillment_id, line,
                                                item_id, quantity, orderline,
                                                serialnumbers, location_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                record['id'],
                line.get('line'),
                self._get_ref_id(line.get('item')),
                line.get('quantity', 0),
                line.get('orderLine'),
                line.get('serialNumbers'),
                self._get_ref_id(line.get('location'))
            ))
    
    def _insert_item_receipt(self, record: Dict) -> None:
        """Insert an item receipt record with lines."""
        status = record.get('status', {})
        self.conn.execute('''
            INSERT INTO itemreceipt (id, tranid, trandate, createdfrom_id,
                                    entity_id, subsidiary_id, status_id,
                                    status_refname, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('createdFrom')),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            status.get('id'),
            status.get('refName'),
            record.get('memo')
        ))
        
        # Insert line items
        for line in record.get('item', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO itemreceiptline (itemreceipt_id, line, item_id,
                                            quantity, orderline, serialnumbers,
                                            location_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                record['id'],
                line.get('line'),
                self._get_ref_id(line.get('item')),
                line.get('quantity', 0),
                line.get('orderLine'),
                line.get('serialNumbers'),
                self._get_ref_id(line.get('location'))
            ))
    
    def _insert_customer_payment(self, record: Dict) -> None:
        """Insert a customer payment record with applied items."""
        paymentmethod = record.get('paymentMethod', {})
        self.conn.execute('''
            INSERT INTO customerpayment (id, tranid, trandate, entity_id,
                                        subsidiary_id, paymentmethod_id,
                                        paymentmethod_refname, account_id,
                                        checknum, payment, unapplied, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            paymentmethod.get('id'),
            paymentmethod.get('refName'),
            self._get_ref_id(record.get('account')),
            record.get('checkNum'),
            record.get('payment', 0),
            record.get('unapplied', 0),
            record.get('memo')
        ))
        
        # Insert apply items
        for apply in record.get('apply', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO customerpaymentapply (customerpayment_id, line,
                                                  doc_id, amount, apply)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                record['id'],
                apply.get('line'),
                self._get_ref_id(apply.get('doc')),
                apply.get('amount', 0),
                1 if apply.get('apply') else 0
            ))
    
    def _insert_vendor_payment(self, record: Dict) -> None:
        """Insert a vendor payment record with applied items."""
        paymentmethod = record.get('paymentMethod', {})
        self.conn.execute('''
            INSERT INTO vendorpayment (id, tranid, trandate, entity_id,
                                      subsidiary_id, paymentmethod_id,
                                      paymentmethod_refname, account_id,
                                      checknum, payment, unapplied, memo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('entity')),
            self._get_ref_id(record.get('subsidiary')),
            paymentmethod.get('id'),
            paymentmethod.get('refName'),
            self._get_ref_id(record.get('account')),
            record.get('checkNum'),
            record.get('payment', 0),
            record.get('unapplied', 0),
            record.get('memo')
        ))
        
        # Insert apply items
        for apply in record.get('apply', {}).get('items', []):
            self.conn.execute('''
                INSERT INTO vendorpaymentapply (vendorpayment_id, line,
                                               doc_id, amount, apply)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                record['id'],
                apply.get('line'),
                self._get_ref_id(apply.get('doc')),
                apply.get('amount', 0),
                1 if apply.get('apply') else 0
            ))
    
    def _insert_journal_entry(self, record: Dict) -> None:
        """Insert a journal entry record with lines."""
        self.conn.execute('''
            INSERT INTO journalentry (id, tranid, trandate, subsidiary_id, memo,
                                     approved, reversaldate, reversaldefer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['id'],
            record.get('tranId'),
            record.get('tranDate'),
            self._get_ref_id(record.get('subsidiary')),
            record.get('memo'),
            1 if record.get('approved', True) else 0,
            record.get('reversalDate'),
            1 if record.get('reversalDefer') else 0
        ))
        
        # Insert line items
        for line in record.get('line', {}).get('items', []):
            account = line.get('account', {})
            entity = line.get('entity', {})
            self.conn.execute('''
                INSERT INTO journalentryline (journalentry_id, line, account_id,
                                             account_refname, debit, credit, memo,
                                             entity_id, entity_type, department_id,
                                             class_id, location_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                record['id'],
                line.get('line'),
                account.get('id'),
                account.get('refName'),
                line.get('debit', 0),
                line.get('credit', 0),
                line.get('memo'),
                entity.get('id'),
                entity.get('type'),
                self._get_ref_id(line.get('department')),
                self._get_ref_id(line.get('class')),
                self._get_ref_id(line.get('location'))
            ))
