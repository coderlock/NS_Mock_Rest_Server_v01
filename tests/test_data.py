"""
Tests for the SQLite data layer.
"""

import pytest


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
