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
