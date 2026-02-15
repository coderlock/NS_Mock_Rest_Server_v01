"""
Tests for Advanced Filter Parser

Tests the FilterParser class including:
- Operator parsing (GT, LT, CONTAINS, etc.)
- Logical operators (AND, OR)
- SQL generation
- Integration with Record API
"""

import pytest
from data.filter_parser import FilterParser, FilterOperator, LogicalOperator, FilterExpression


class TestFilterParserBasic:
    """Test basic filter parsing."""
    
    def test_simple_equality_legacy_format(self):
        """Simple field=value should work (backward compatibility)."""
        parser = FilterParser()
        expr = parser.parse('subsidiary_id=2')
        
        assert len(expr.conditions) == 1
        assert expr.conditions[0].field == 'subsidiary_id'
        assert expr.conditions[0].operator == FilterOperator.IS
        assert expr.conditions[0].value == 2
    
    def test_is_operator(self):
        """IS operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('status IS "Active"')
        
        assert len(expr.conditions) == 1
        assert expr.conditions[0].operator == FilterOperator.IS
        assert expr.conditions[0].value == 'Active'
    
    def test_isnot_operator(self):
        """ISNOT operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('status ISNOT "Inactive"')
        
        assert expr.conditions[0].operator == FilterOperator.ISNOT
        assert expr.conditions[0].value == 'Inactive'
    
    def test_gt_operator(self):
        """GT operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000')
        
        assert expr.conditions[0].operator == FilterOperator.GT
        assert expr.conditions[0].value == 1000
    
    def test_gte_operator(self):
        """GTE operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GTE 1000')
        
        assert expr.conditions[0].operator == FilterOperator.GTE
        assert expr.conditions[0].value == 1000
    
    def test_lt_operator(self):
        """LT operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance LT 500')
        
        assert expr.conditions[0].operator == FilterOperator.LT
        assert expr.conditions[0].value == 500
    
    def test_lte_operator(self):
        """LTE operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance LTE 500')
        
        assert expr.conditions[0].operator == FilterOperator.LTE
        assert expr.conditions[0].value == 500
    
    def test_contains_operator(self):
        """CONTAINS operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('companyName CONTAINS "Corp"')
        
        assert expr.conditions[0].operator == FilterOperator.CONTAINS
        assert expr.conditions[0].value == 'Corp'
    
    def test_startswith_operator(self):
        """STARTSWITH operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('name STARTSWITH "Acme"')
        
        assert expr.conditions[0].operator == FilterOperator.STARTSWITH
        assert expr.conditions[0].value == 'Acme'
    
    def test_endswith_operator(self):
        """ENDSWITH operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('email ENDSWITH ".com"')
        
        assert expr.conditions[0].operator == FilterOperator.ENDSWITH
        assert expr.conditions[0].value == '.com'
    
    def test_isempty_operator(self):
        """ISEMPTY operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('salesRep ISEMPTY')
        
        assert expr.conditions[0].operator == FilterOperator.ISEMPTY
        assert expr.conditions[0].value is None
    
    def test_isnotempty_operator(self):
        """ISNOTEMPTY operator should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('email ISNOTEMPTY')
        
        assert expr.conditions[0].operator == FilterOperator.ISNOTEMPTY
        assert expr.conditions[0].value is None
    
    def test_in_operator(self):
        """IN operator should parse list correctly."""
        parser = FilterParser()
        expr = parser.parse('id IN [100,101,102]')
        
        assert expr.conditions[0].operator == FilterOperator.IN
        assert expr.conditions[0].value == [100, 101, 102]
    
    def test_in_operator_with_parentheses(self):
        """IN operator with parentheses should work."""
        parser = FilterParser()
        expr = parser.parse('id IN (100,101,102)')
        
        assert expr.conditions[0].operator == FilterOperator.IN
        assert expr.conditions[0].value == [100, 101, 102]


class TestFilterParserLogical:
    """Test logical operators."""
    
    def test_and_conditions(self):
        """AND between conditions should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000 AND subsidiary_id IS 2')
        
        assert len(expr.conditions) == 2
        assert len(expr.logical_operators) == 1
        assert expr.logical_operators[0] == LogicalOperator.AND
        assert expr.conditions[0].field == 'balance'
        assert expr.conditions[1].field == 'subsidiary_id'
    
    def test_or_conditions(self):
        """OR between conditions should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000 OR creditlimit GT 5000')
        
        assert len(expr.conditions) == 2
        assert len(expr.logical_operators) == 1
        assert expr.logical_operators[0] == LogicalOperator.OR
    
    def test_multiple_and_conditions(self):
        """Multiple AND conditions should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 0 AND subsidiary_id IS 2 AND isinactive IS false')
        
        assert len(expr.conditions) == 3
        assert len(expr.logical_operators) == 2
        assert all(op == LogicalOperator.AND for op in expr.logical_operators)
    
    def test_mixed_and_or_conditions(self):
        """Mixed AND/OR conditions should parse correctly."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000 AND subsidiary_id IS 2 OR creditlimit GT 10000')
        
        assert len(expr.conditions) == 3
        assert len(expr.logical_operators) == 2
        assert expr.logical_operators[0] == LogicalOperator.AND
        assert expr.logical_operators[1] == LogicalOperator.OR


class TestFilterParserSQL:
    """Test SQL generation."""
    
    def test_to_sql_equality(self):
        """IS should convert to = in SQL."""
        parser = FilterParser()
        expr = parser.parse('subsidiary_id IS 2')
        sql, params = parser.to_sql(expr)
        
        assert 'subsidiary_id = ?' in sql
        assert params == [2]
    
    def test_to_sql_gt(self):
        """GT should convert to > in SQL."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000')
        sql, params = parser.to_sql(expr)
        
        assert 'balance > ?' in sql
        assert params == [1000]
    
    def test_to_sql_contains(self):
        """CONTAINS should convert to LIKE with % wildcard."""
        parser = FilterParser()
        expr = parser.parse('name CONTAINS "test"')
        sql, params = parser.to_sql(expr)
        
        assert 'name LIKE ?' in sql
        assert params == ['%test%']
    
    def test_to_sql_startswith(self):
        """STARTSWITH should convert to LIKE with trailing %."""
        parser = FilterParser()
        expr = parser.parse('name STARTSWITH "Acme"')
        sql, params = parser.to_sql(expr)
        
        assert 'name LIKE ?' in sql
        assert params == ['Acme%']
    
    def test_to_sql_endswith(self):
        """ENDSWITH should convert to LIKE with leading %."""
        parser = FilterParser()
        expr = parser.parse('email ENDSWITH ".com"')
        sql, params = parser.to_sql(expr)
        
        assert 'email LIKE ?' in sql
        assert params == ['%.com']
    
    def test_to_sql_isempty(self):
        """ISEMPTY should convert to IS NULL."""
        parser = FilterParser()
        expr = parser.parse('salesrep_id ISEMPTY')
        sql, params = parser.to_sql(expr)
        
        assert 'salesrep_id IS NULL' in sql
        assert params == []
    
    def test_to_sql_isnotempty(self):
        """ISNOTEMPTY should convert to IS NOT NULL."""
        parser = FilterParser()
        expr = parser.parse('email ISNOTEMPTY')
        sql, params = parser.to_sql(expr)
        
        assert 'email IS NOT NULL' in sql
        assert params == []
    
    def test_to_sql_in(self):
        """IN should convert to IN with placeholders."""
        parser = FilterParser()
        expr = parser.parse('id IN [1,2,3]')
        sql, params = parser.to_sql(expr)
        
        assert 'id IN (?,?,?)' in sql
        assert params == [1, 2, 3]
    
    def test_to_sql_and_conditions(self):
        """AND conditions should join with AND."""
        parser = FilterParser()
        expr = parser.parse('balance GT 0 AND subsidiary_id IS 2')
        sql, params = parser.to_sql(expr)
        
        assert 'balance > ?' in sql
        assert 'AND' in sql
        assert 'subsidiary_id = ?' in sql
        assert params == [0, 2]
    
    def test_to_sql_or_conditions(self):
        """OR conditions should join with OR."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000 OR creditlimit GT 5000')
        sql, params = parser.to_sql(expr)
        
        assert 'balance > ?' in sql
        assert 'OR' in sql
        assert 'creditlimit > ?' in sql
        assert params == [1000, 5000]
    
    def test_to_sql_with_table_alias(self):
        """SQL with table alias should prefix fields."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000')
        sql, params = parser.to_sql(expr, table_alias='c')
        
        assert 'c.balance > ?' in sql
        assert params == [1000]


class TestFilterParserEdgeCases:
    """Test edge cases."""
    
    def test_empty_expression(self):
        """Empty expression should return no conditions."""
        parser = FilterParser()
        expr = parser.parse('')
        
        assert len(expr.conditions) == 0
        assert len(expr.logical_operators) == 0
    
    def test_None_expression(self):
        """None expression should return no conditions."""
        parser = FilterParser()
        expr = parser.parse(None)
        
        assert len(expr.conditions) == 0
    
    def test_whitespace_only_expression(self):
        """Whitespace-only expression should return no conditions."""
        parser = FilterParser()
        expr = parser.parse('   ')
        
        assert len(expr.conditions) == 0
    
    def test_case_insensitive_operators(self):
        """Operators should be case-insensitive."""
        parser = FilterParser()
        
        expr = parser.parse('balance gt 1000')
        assert expr.conditions[0].operator == FilterOperator.GT
        
        expr = parser.parse('name contains "test"')
        assert expr.conditions[0].operator == FilterOperator.CONTAINS
        
        expr = parser.parse('balance GT 1000 and subsidiary_id IS 2')
        assert len(expr.logical_operators) == 1
        assert expr.logical_operators[0] == LogicalOperator.AND
    
    def test_integer_value_parsing(self):
        """Integer values should parse as int."""
        parser = FilterParser()
        expr = parser.parse('id IS 100')
        
        assert isinstance(expr.conditions[0].value, int)
        assert expr.conditions[0].value == 100
    
    def test_float_value_parsing(self):
        """Float values should parse as float."""
        parser = FilterParser()
        expr = parser.parse('balance GT 1000.50')
        
        assert isinstance(expr.conditions[0].value, float)
        assert expr.conditions[0].value == 1000.50
    
    def test_boolean_value_parsing(self):
        """Boolean values should parse as 0/1."""
        parser = FilterParser()
        expr = parser.parse('isinactive IS true')
        
        assert expr.conditions[0].value == 1
        
        expr = parser.parse('isinactive IS false')
        assert expr.conditions[0].value == 0
    
    def test_quoted_string_value(self):
        """Quoted strings should have quotes removed."""
        parser = FilterParser()
        
        expr = parser.parse('name IS "Test Company"')
        assert expr.conditions[0].value == 'Test Company'
        
        expr = parser.parse("name IS 'Test Company'")
        assert expr.conditions[0].value == 'Test Company'
    
    def test_unquoted_string_value(self):
        """Unquoted strings should work."""
        parser = FilterParser()
        expr = parser.parse('name IS TestCompany')
        
        assert expr.conditions[0].value == 'TestCompany'


class TestFilterIntegrationWithRecordAPI:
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
    
    def test_gte_filter(self, client, auth_headers):
        """GTE filter should work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=balance GTE 0',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        for item in data['items']:
            assert item.get('balance', 0) >= 0
    
    def test_lt_filter(self, client, auth_headers):
        """LT filter should work."""
        response = client.get(
            '/services/rest/record/v1/item?q=baseprice LT 200',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        for item in data['items']:
            assert item.get('baseprice', 0) < 200
    
    def test_contains_filter(self, client, auth_headers):
        """CONTAINS filter should work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=companyname CONTAINS "Corp"',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        for item in data['items']:
            company_name = item.get('companyName', '')
            assert 'Corp' in company_name or 'corp' in company_name.lower()
    
    def test_combined_filters(self, client, auth_headers):
        """Combined AND filters should work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=balance GT 0 AND subsidiary_id IS 2',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        for item in data['items']:
            assert item.get('balance', 0) > 0
            assert item.get('subsidiary', {}).get('id') == '2'
    
    def test_or_filter(self, client, auth_headers):
        """OR filter should work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=id IS 100 OR id IS 101',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        # Should return customers with id 100 or 101
        returned_ids = [item['id'] for item in data['items']]
        assert '100' in returned_ids or '101' in returned_ids
    
    def test_legacy_filter_still_works(self, client, auth_headers):
        """Legacy field=value format should still work."""
        response = client.get(
            '/services/rest/record/v1/customer?q=subsidiary_id=2',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        # Should return customers in subsidiary 2
        for item in data['items']:
            assert item.get('subsidiary', {}).get('id') == '2'
    
    def test_total_results_with_filter(self, client, auth_headers):
        """totalResults should reflect filtered count."""
        # Get all customers
        response_all = client.get(
            '/services/rest/record/v1/customer',
            headers=auth_headers
        )
        total_all = response_all.get_json()['totalResults']
        
        # Get filtered customers
        response_filtered = client.get(
            '/services/rest/record/v1/customer?q=balance GT 0',
            headers=auth_headers
        )
        total_filtered = response_filtered.get_json()['totalResults']
        
        # Filtered should be less than or equal to all
        assert total_filtered <= total_all
    
    def test_pagination_with_filter(self, client, auth_headers):
        """Pagination should work with filters."""
        response = client.get(
            '/services/rest/record/v1/customer?q=balance GTE 0&limit=2',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['count'] <= 2
        
        if data['hasMore']:
            # Get next page
            response2 = client.get(
                '/services/rest/record/v1/customer?q=balance GTE 0&limit=2&offset=2',
                headers=auth_headers
            )
            assert response2.status_code == 200
