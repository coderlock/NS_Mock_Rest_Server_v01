"""
Tests for Phase 2 record types:
- contact
- opportunity
- itemFulfillment
- itemReceipt
- customerPayment
- vendorPayment
- journalEntry
"""

import pytest


class TestContactRecords:
    """Tests for contact record type."""
    
    def test_list_contacts(self, client, auth_headers):
        """Should retrieve all contacts via API."""
        response = client.get(
            '/services/rest/record/v1/contact',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 3
        assert data['items'][0]['firstName'] == 'Alice'
        assert data['items'][1]['lastName'] == 'Williams'
    
    def test_get_contact_by_id(self, client, auth_headers):
        """Should retrieve specific contact."""
        response = client.get(
            '/services/rest/record/v1/contact/1001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['firstName'] == 'Alice'
        assert data['email'] == 'alice.johnson@email.com'
        assert data['company']['id'] == '100'
    
    def test_create_contact(self, client, auth_headers):
        """Should create new contact."""
        contact = {
            'firstName': 'David',
            'lastName': 'Smith',
            'email': 'david.smith@email.com',
            'phone': '555-9876',
            'company': {'id': '100'}
        }
        response = client.post(
            '/services/rest/record/v1/contact',
            json=contact,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        assert 'Location' in response.headers
        
        # Verify created record
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/contact/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['firstName'] == 'David'
        assert created['email'] == 'david.smith@email.com'
    
    def test_update_contact(self, client, auth_headers):
        """Should update existing contact."""
        updates = {'phone': '555-1111', 'email': 'new.email@example.com'}
        response = client.patch(
            '/services/rest/record/v1/contact/1001',
            json=updates,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        # Verify update
        updated = response.get_json()
        assert updated['phone'] == '555-1111'
        assert updated['email'] == 'new.email@example.com'
        assert updated['firstName'] == 'Alice'  # unchanged
    
    def test_delete_contact(self, client, auth_headers):
        """Should delete contact."""
        response = client.delete(
            '/services/rest/record/v1/contact/1003',
            headers=auth_headers
        )
        
        assert response.status_code == 204
        
        # Verify deletion
        get_response = client.get(
            '/services/rest/record/v1/contact/1003',
            headers=auth_headers
        )
        assert get_response.status_code == 404


class TestOpportunityRecords:
    """Tests for opportunity record type."""
    
    def test_list_opportunities(self, client, auth_headers):
        """Should retrieve all opportunities."""
        response = client.get(
            '/services/rest/record/v1/opportunity',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 2
        assert data['items'][0]['title'] == 'Q2 Widget Expansion'
    
    def test_get_opportunity_with_lines(self, client, auth_headers):
        """Should retrieve opportunity with line items."""
        response = client.get(
            '/services/rest/record/v1/opportunity/3001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['title'] == 'Q2 Widget Expansion'
        assert data['probability'] == 75
        assert data['projectedTotal'] == 15000.00
        
        # Check line items
        assert 'item' in data
        assert 'items' in data['item']
        assert len(data['item']['items']) == 2
        assert data['item']['items'][0]['item']['id'] == '500'
        assert data['item']['items'][0]['quantity'] == 100
    
    def test_create_opportunity(self, client, auth_headers):
        """Should create new opportunity."""
        opportunity = {
            'tranId': 'OPTY-TEST-001',
            'title': 'New Hardware Deal',
            'entity': {'id': '101'},
            'projectedTotal': 50000.00,
            'probability': 60,
            'expectedCloseDate': '2025-06-30',
            'salesRep': {'id': '1'}
        }
        response = client.post(
            '/services/rest/record/v1/opportunity',
            json=opportunity,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/opportunity/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['title'] == 'New Hardware Deal'
        assert created['projectedTotal'] == 50000.00
    
    def test_update_opportunity_probability(self, client, auth_headers):
        """Should update opportunity probability."""
        response = client.patch(
            '/services/rest/record/v1/opportunity/3001',
            json={'probability': 90},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        updated = response.get_json()
        assert updated['probability'] == 90


class TestItemFulfillmentRecords:
    """Tests for itemFulfillment record type."""
    
    def test_list_fulfillments(self, client, auth_headers):
        """Should retrieve all item fulfillments."""
        response = client.get(
            '/services/rest/record/v1/itemFulfillment',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 1
        assert data['items'][0]['tranId'] == 'IF-4001'
    
    def test_get_fulfillment_with_details(self, client, auth_headers):
        """Should retrieve fulfillment with shipping details."""
        response = client.get(
            '/services/rest/record/v1/itemFulfillment/4001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['tranId'] == 'IF-4001'
        assert data['status']['refName'] == 'Shipped'
        assert data['shipMethod']['refName'] == 'FedEx Ground'
        assert data['trackingNumbers'] == '1234567890'
        assert data['createdFrom']['id'] == '1000'
        
        # Check line items
        assert 'item' in data
        assert 'items' in data['item']
        assert len(data['item']['items']) == 1
        assert data['item']['items'][0]['item']['id'] == '500'
        assert data['item']['items'][0]['quantity'] == 50
    
    def test_create_fulfillment(self, client, auth_headers):
        """Should create new item fulfillment."""
        fulfillment = {
            'tranId': 'IF-4002',
            'tranDate': '2025-02-02',
            'createdFrom': {'id': '1001'},
            'entity': {'id': '100'},
            'status': {'id': 'B'},
            'shipMethod': {'id': 'UPS'}
        }
        response = client.post(
            '/services/rest/record/v1/itemFulfillment',
            json=fulfillment,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/itemFulfillment/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['tranId'] == 'IF-4002'
        assert created['status']['id'] == 'B'


class TestItemReceiptRecords:
    """Tests for itemReceipt record type."""
    
    def test_list_receipts(self, client, auth_headers):
        """Should retrieve all item receipts."""
        response = client.get(
            '/services/rest/record/v1/itemReceipt',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 1
        assert data['items'][0]['tranId'] == 'IR-5001'
    
    def test_get_receipt_with_lines(self, client, auth_headers):
        """Should retrieve receipt with line items."""
        response = client.get(
            '/services/rest/record/v1/itemReceipt/5001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['tranId'] == 'IR-5001'
        assert data['createdFrom']['id'] == '3000'
        
        # Check line items
        assert 'item' in data
        assert 'items' in data['item']
        assert len(data['item']['items']) == 1
        assert data['item']['items'][0]['item']['id'] == '500'
        assert data['item']['items'][0]['quantity'] == 100
    
    def test_create_receipt(self, client, auth_headers):
        """Should create new item receipt."""
        receipt = {
            'tranId': 'IR-5002',
            'tranDate': '2025-02-03',
            'createdFrom': {'id': '3001'},
            'entity': {'id': '200'}
        }
        response = client.post(
            '/services/rest/record/v1/itemReceipt',
            json=receipt,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/itemReceipt/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['tranId'] == 'IR-5002'


class TestCustomerPaymentRecords:
    """Tests for customerPayment record type."""
    
    def test_list_customer_payments(self, client, auth_headers):
        """Should retrieve all customer payments."""
        response = client.get(
            '/services/rest/record/v1/customerPayment',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 2
        assert data['items'][0]['tranId'] == 'PMT-6001'
    
    def test_get_payment_with_applies(self, client, auth_headers):
        """Should retrieve payment with applied invoices."""
        response = client.get(
            '/services/rest/record/v1/customerPayment/6001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['tranId'] == 'PMT-6001'
        assert data['payment'] == 1500.00
        assert data['paymentMethod']['refName'] == 'Check'
        assert data['entity']['id'] == '100'
        
        # Check applied transactions
        assert 'apply' in data
        assert 'items' in data['apply']
        assert len(data['apply']['items']) == 1
        assert data['apply']['items'][0]['invoice']['id'] == '2001'
        assert data['apply']['items'][0]['amount'] == 1500.00
    
    def test_create_customer_payment(self, client, auth_headers):
        """Should create new customer payment."""
        payment = {
            'tranId': 'PMT-6003',
            'tranDate': '2025-02-04',
            'entity': {'id': '101'},
            'payment': 3000.00,
            'paymentMethod': {'id': '1'},
            'checkNum': 'CC12345'
        }
        response = client.post(
            '/services/rest/record/v1/customerPayment',
            json=payment,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/customerPayment/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['tranId'] == 'PMT-6003'
        assert created['payment'] == 3000.00


class TestVendorPaymentRecords:
    """Tests for vendorPayment record type."""
    
    def test_list_vendor_payments(self, client, auth_headers):
        """Should retrieve all vendor payments."""
        response = client.get(
            '/services/rest/record/v1/vendorPayment',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 1
        assert data['items'][0]['tranId'] == 'VPMT-7001'
    
    def test_get_vendor_payment(self, client, auth_headers):
        """Should retrieve vendor payment details."""
        response = client.get(
            '/services/rest/record/v1/vendorPayment/7001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['tranId'] == 'VPMT-7001'
        assert data['payment'] == 2500.00
        assert data['entity']['id'] == '300'
    
    def test_create_vendor_payment(self, client, auth_headers):
        """Should create new vendor payment."""
        payment = {
            'tranId': 'VPMT-7002',
            'tranDate': '2025-02-05',
            'entity': {'id': '200'},
            'payment': 5000.00,
            'paymentMethod': {'id': '1'}
        }
        response = client.post(
            '/services/rest/record/v1/vendorPayment',
            json=payment,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/vendorPayment/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['payment'] == 5000.00


class TestJournalEntryRecords:
    """Tests for journalEntry record type."""
    
    def test_list_journal_entries(self, client, auth_headers):
        """Should retrieve all journal entries."""
        response = client.get(
            '/services/rest/record/v1/journalEntry',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 1
        assert data['items'][0]['tranId'] == 'JE-8001'
    
    def test_get_journal_entry_with_lines(self, client, auth_headers):
        """Should retrieve journal entry with balanced lines."""
        response = client.get(
            '/services/rest/record/v1/journalEntry/8001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['tranId'] == 'JE-8001'
        assert data['memo'] == 'Month-end adjustment'
        
        # Check lines are balanced
        assert 'line' in data
        assert 'items' in data['line']
        lines = data['line']['items']
        assert len(lines) == 2
        
        total_debit = sum(line['debit'] for line in lines)
        total_credit = sum(line['credit'] for line in lines)
        assert total_debit == total_credit
        assert total_debit == 1000.00
    
    def test_create_journal_entry(self, client, auth_headers):
        """Should create new journal entry."""
        entry = {
            'tranId': 'JE-8002',
            'tranDate': '2025-02-06',
            'subsidiary': {'id': '1'},
            'memo': 'Test entry'
        }
        response = client.post(
            '/services/rest/record/v1/journalEntry',
            json=entry,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        
        record_id = response.headers['Location'].split('/')[-1]
        get_response = client.get(
            f'/services/rest/record/v1/journalEntry/{record_id}',
            headers=auth_headers
        )
        created = get_response.get_json()
        assert created['tranId'] == 'JE-8002'


class TestPhase2Integration:
    """Integration tests for Phase 2 record types."""
    
    def test_all_phase2_types_have_records(self, client, auth_headers):
        """Should have seed data for all Phase 2 types."""
        types_and_counts = {
            'contact': 3,
            'opportunity': 2,
            'itemFulfillment': 1,
            'itemReceipt': 1,
            'customerPayment': 2,
            'vendorPayment': 1,
            'journalEntry': 1
        }
        
        for record_type, expected_count in types_and_counts.items():
            response = client.get(
                f'/services/rest/record/v1/{record_type}',
                headers=auth_headers
            )
            data = response.get_json()
            assert data['totalResults'] == expected_count, f"Expected {expected_count} {record_type} records, got {data['totalResults']}"
    
    def test_phase2_suiteql_queries(self, client, auth_headers):
        """Should support SuiteQL queries on Phase 2 tables."""
        # Test contact query
        response = client.post(
            '/services/rest/query/v1/suiteql',
            json={'q': 'SELECT id, firstname, lastname FROM contact WHERE id = 1001'},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['items']) == 1
        assert data['items'][0]['firstname'] == 'Alice'
    
    def test_phase2_advanced_filtering(self, client, auth_headers):
        """Should support advanced filtering on Phase 2 records."""
        # Filter opportunities by probability > 50
        response = client.get(
            '/services/rest/record/v1/opportunity?q=probability GT 50',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['totalResults'] == 1
        for item in data['items']:
            assert item['probability'] > 50
    
    def test_phase2_relationships_via_api(self, client, auth_headers):
        """Should maintain referential integrity for Phase 2 records."""
        # Get contact with company reference
        response = client.get(
            '/services/rest/record/v1/contact/1001',
            headers=auth_headers
        )
        data = response.get_json()
        assert 'company' in data
        company_id = data['company']['id']
        
        # Verify customer exists
        cust_response = client.get(
            f'/services/rest/record/v1/customer/{company_id}',
            headers=auth_headers
        )
        assert cust_response.status_code == 200

