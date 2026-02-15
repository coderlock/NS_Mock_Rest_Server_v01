"""
Tests for SuiteQL Query Endpoint

Tests the /services/rest/query/v1/suiteql endpoint including:
- Basic SELECT queries
- Field name translation
- Security validation
- Error handling
- Pagination
"""

import pytest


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
        assert 'hasMore' in data
        assert 'offset' in data
        assert 'links' in data
        assert data['count'] <= data['totalResults']
    
    def test_select_all_columns(self, client, auth_headers):
        """SELECT * should work."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT * FROM subsidiary'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] > 0
        # Should have all columns
        if data['items']:
            assert 'id' in data['items'][0]
            assert 'name' in data['items'][0]
    
    def test_select_with_where(self, client, auth_headers):
        """SELECT with WHERE clause."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyname FROM customer WHERE id = 100'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] >= 0
    
    def test_select_with_order_by(self, client, auth_headers):
        """SELECT with ORDER BY should work."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyname FROM customer ORDER BY companyname'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data
    
    def test_select_with_comparison_operators(self, client, auth_headers):
        """SELECT with >, <, >=, <= operators."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer WHERE balance > 0'}
        )
        assert response.status_code == 200
        
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer WHERE balance >= 0'}
        )
        assert response.status_code == 200
        
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM item WHERE baseprice < 1000'}
        )
        assert response.status_code == 200
    
    def test_select_with_like(self, client, auth_headers):
        """SELECT with LIKE operator."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': "SELECT id, companyname FROM customer WHERE companyname LIKE '%Corp%'"}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data
    
    def test_select_with_in(self, client, auth_headers):
        """SELECT with IN operator."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM subsidiary WHERE id IN (1, 2, 3)'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] >= 0
    
    def test_select_with_and_or(self, client, auth_headers):
        """SELECT with AND/OR logic."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer WHERE balance > 0 AND subsidiary_id = 2'}
        )
        assert response.status_code == 200
        
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer WHERE balance > 1000 OR creditlimit > 1000'}
        )
        assert response.status_code == 200


class TestSuiteQLFieldMapping:
    """Test field name translation."""
    
    def test_camel_case_field_mapped(self, client, auth_headers):
        """camelCase fields should be mapped to lowercase."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, companyName FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        # Should have translated companyName to companyname
        assert 'items' in data
    
    def test_reference_field_mapped(self, client, auth_headers):
        """Reference fields should map to _id columns."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, subsidiary FROM customer WHERE subsidiary = 2'}
        )
        assert response.status_code == 200
        data = response.get_json()
        # Should have translated subsidiary to subsidiary_id
        assert 'items' in data
    
    def test_multiple_camel_case_fields(self, client, auth_headers):
        """Multiple camelCase fields should all be mapped."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, firstName, lastName FROM employee'}
        )
        assert response.status_code == 200
        data = response.get_json()
        # Should have translated firstName -> firstname, lastName -> lastname
        if data['items']:
            first_item = data['items'][0]
            assert 'id' in first_item
    
    def test_table_alias_with_field(self, client, auth_headers):
        """Table aliases with fields should be mapped correctly."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT c.id, c.companyName FROM customer c'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert 'items' in data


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
        data = response.get_json()
        assert 'items' in data
    
    def test_multiple_joins(self, client, auth_headers):
        """Multiple JOINs should work."""
        query = """
            SELECT c.id, c.companyname, s.name as subsidiary_name, e.firstname as rep_name
            FROM customer c
            LEFT JOIN subsidiary s ON c.subsidiary_id = s.id
            LEFT JOIN employee e ON c.salesrep_id = e.id
        """
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': query}
        )
        assert response.status_code == 200


class TestSuiteQLPagination:
    """Test pagination functionality."""
    
    def test_limit_parameter(self, client, auth_headers):
        """Limit parameter should restrict results."""
        response = client.post(
            '/services/rest/query/v1/suiteql?limit=2',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['count'] <= 2
        assert data['offset'] == 0
    
    def test_offset_parameter(self, client, auth_headers):
        """Offset parameter should skip results."""
        response = client.post(
            '/services/rest/query/v1/suiteql?offset=1',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['offset'] == 1
    
    def test_limit_and_offset(self, client, auth_headers):
        """Both limit and offset should work together."""
        response = client.post(
            '/services/rest/query/v1/suiteql?limit=2&offset=1',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer ORDER BY id'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['count'] <= 2
        assert data['offset'] == 1
    
    def test_has_more_flag(self, client, auth_headers):
        """hasMore flag should indicate more results exist."""
        # Get first page with limit
        response = client.post(
            '/services/rest/query/v1/suiteql?limit=1',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 200
        data = response.get_json()
        
        if data['totalResults'] > 1:
            assert data['hasMore'] is True
        else:
            assert data['hasMore'] is False
    
    def test_total_results_accurate(self, client, auth_headers):
        """totalResults should match actual count."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM subsidiary'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] >= data['count']


class TestSuiteQLSecurity:
    """Test security validation."""
    
    def test_delete_query_blocked(self, client, auth_headers):
        """DELETE queries should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'DELETE FROM customer WHERE id = 1'}
        )
        assert response.status_code == 403
        data = response.get_json()
        assert 'detail' in data
        assert 'blocked' in data['detail'].lower() or 'not permitted' in data['detail'].lower()
    
    def test_drop_table_blocked(self, client, auth_headers):
        """DROP TABLE should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'DROP TABLE customer'}
        )
        assert response.status_code == 403
    
    def test_insert_blocked(self, client, auth_headers):
        """INSERT should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': "INSERT INTO customer (companyname) VALUES ('Test')"}
        )
        assert response.status_code == 403
    
    def test_update_blocked(self, client, auth_headers):
        """UPDATE should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'UPDATE customer SET balance = 0'}
        )
        assert response.status_code == 403
    
    def test_create_table_blocked(self, client, auth_headers):
        """CREATE TABLE should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'CREATE TABLE test (id INTEGER)'}
        )
        assert response.status_code == 403
    
    def test_alter_table_blocked(self, client, auth_headers):
        """ALTER TABLE should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'ALTER TABLE customer ADD COLUMN test TEXT'}
        )
        assert response.status_code == 403
    
    def test_multiple_statements_blocked(self, client, auth_headers):
        """Multiple statements should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer; DROP TABLE customer;'}
        )
        assert response.status_code == 403
    
    def test_non_select_statement_blocked(self, client, auth_headers):
        """Non-SELECT statements should be blocked."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'PRAGMA table_info(customer)'}
        )
        assert response.status_code == 403


class TestSuiteQLErrors:
    """Test error handling."""
    
    def test_missing_query_returns_400(self, client, auth_headers):
        """Missing query should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={}
        )
        assert response.status_code == 400
        data = response.get_json()
        assert 'detail' in data
    
    def test_invalid_json_returns_400(self, client, auth_headers):
        """Invalid JSON should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            data='not json',
            content_type='application/json'
        )
        assert response.status_code in [400, 500]  # Depends on Flask error handling
    
    def test_syntax_error_returns_400(self, client, auth_headers):
        """SQL syntax error should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT FROM customer'}  # Missing column list
        )
        assert response.status_code == 400
    
    def test_invalid_table_returns_400(self, client, auth_headers):
        """Invalid table name should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM nonexistent_table'}
        )
        assert response.status_code == 400
    
    def test_invalid_column_returns_400(self, client, auth_headers):
        """Invalid column name should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT nonexistent_column FROM customer'}
        )
        assert response.status_code == 400
    
    def test_invalid_limit_returns_400(self, client, auth_headers):
        """Invalid limit should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql?limit=99999',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 400
    
    def test_negative_offset_returns_400(self, client, auth_headers):
        """Negative offset should return 400."""
        response = client.post(
            '/services/rest/query/v1/suiteql?offset=-1',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 400
    
    def test_no_auth_returns_401(self, client):
        """Request without auth should return 401."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 401


class TestSuiteQLTableMapping:
    """Test table name mapping."""
    
    def test_customer_table(self, client, auth_headers):
        """Customer table should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM customer'}
        )
        assert response.status_code == 200
    
    def test_vendor_table(self, client, auth_headers):
        """Vendor table should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM vendor'}
        )
        assert response.status_code == 200
    
    def test_employee_table(self, client, auth_headers):
        """Employee table should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM employee'}
        )
        assert response.status_code == 200
    
    def test_item_table(self, client, auth_headers):
        """Item table should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM item'}
        )
        assert response.status_code == 200
    
    def test_salesorder_table(self, client, auth_headers):
        """Sales order table should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM salesorder'}
        )
        assert response.status_code == 200
    
    def test_invoice_table(self, client, auth_headers):
        """Invoice table should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM invoice'}
        )
        assert response.status_code == 200
    
    def test_case_insensitive_table_names(self, client, auth_headers):
        """Table names should be case-insensitive."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM Customer'}
        )
        assert response.status_code == 200
        
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id FROM CUSTOMER'}
        )
        assert response.status_code == 200    
    def test_transaction_table(self, client, auth_headers):
        """Transaction table (unified view) should be accessible."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': 'SELECT id, type, tranid FROM transaction LIMIT 10'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] > 0
        # Verify we got transaction records
        for item in data['items']:
            assert 'id' in item
            assert 'type' in item
            assert 'tranid' in item
    
    def test_transaction_table_with_filter(self, client, auth_headers):
        """Should be able to filter transaction table by tranid."""
        response = client.post(
            '/services/rest/query/v1/suiteql',
            headers=auth_headers,
            json={'q': "SELECT * FROM transaction WHERE tranid = 'SO-1001'"}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] >= 1
        # Verify we found the salesorder
        item = data['items'][0]
        assert item['tranid'] == 'SO-1001'
        assert item['type'] == 'SalesOrd'