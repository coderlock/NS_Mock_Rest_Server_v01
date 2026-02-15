"""
Advanced Filter Parser

Parses NetSuite-style filter expressions into SQL WHERE clauses.
Supports operators like GT, LT, CONTAINS, STARTSWITH, etc.
"""

import re
import logging
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from enum import Enum


logger = logging.getLogger(__name__)


class FilterOperator(Enum):
    """Supported filter operators."""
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
    """Logical operators for combining conditions."""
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
    """Represents a complete filter expression with multiple conditions."""
    conditions: List[FilterCondition]
    logical_operators: List[LogicalOperator]


class FilterParser:
    """
    Parses NetSuite-style filter expressions into SQL WHERE clauses.
    
    Examples:
        balance GT 1000
        companyName CONTAINS "Corp"
        balance GT 1000 AND subsidiary_id IS 2
        id IN [100,101,102]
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
    # Note: Order matters! Match longer operators first (ISNOT before IS, GTE before GT, etc.)
    CONDITION_PATTERN = re.compile(
        r'(\w+)\s+'  # Field name
        r'(ISNOTEMPTY|ISEMPTY|ISNOT|STARTSWITH|ENDSWITH|CONTAINS|GTE|LTE|IS|GT|LT|IN)\s*'  # Operator (longest first)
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
        if not expression or not expression.strip():
            return FilterExpression(conditions=[], logical_operators=[])
        
        logger.debug(f"Parsing filter expression: {expression}")
        
        # Split by AND/OR while preserving the operators
        parts = re.split(r'\s+(AND|OR)\s+', expression, flags=re.IGNORECASE)
        
        conditions = []
        logical_operators = []
        
        for i, part in enumerate(parts):
            part_upper = part.strip().upper()
            if part_upper in ('AND', 'OR'):
                logical_operators.append(LogicalOperator[part_upper])
            elif part.strip():  # Non-empty, non-operator part
                condition = self._parse_condition(part.strip())
                if condition:
                    conditions.append(condition)
        
        logger.debug(f"Parsed {len(conditions)} conditions with {len(logical_operators)} logical operators")
        
        return FilterExpression(
            conditions=conditions,
            logical_operators=logical_operators
        )
    
    def _parse_condition(self, condition_str: str) -> Optional[FilterCondition]:
        """Parse a single condition."""
        # Handle legacy format: field=value (backward compatibility)
        if '=' in condition_str and not any(
            op in condition_str.upper() 
            for op in ['IS ', 'ISNOT ', 'GT ', 'GTE ', 'LT ', 'LTE ', 'ISEMPTY', 'ISNOTEMPTY']
        ):
            field, value = condition_str.split('=', 1)
            return FilterCondition(
                field=field.strip(),
                operator=FilterOperator.IS,
                value=self._parse_scalar(value.strip().strip('"\''))  # Parse value to correct type
            )
        
        # Parse new operator format
        match = self.CONDITION_PATTERN.match(condition_str)
        if not match:
            logger.warning(f"Could not parse condition: {condition_str}")
            return None
        
        field = match.group(1)
        operator = FilterOperator[match.group(2).upper()]
        value_str = match.group(3) if match.lastindex >= 3 else None
        
        # Parse value based on operator
        value = self._parse_value(value_str, operator)
        
        return FilterCondition(
            field=field,
            operator=operator,
            value=value
        )
    
    def _parse_value(self, value_str: Optional[str], operator: FilterOperator) -> Any:
        """Parse a value string into appropriate type."""
        if value_str is None:
            return None
        
        value_str = value_str.strip()
        
        # IN operator expects list
        if operator == FilterOperator.IN:
            # Parse [1,2,3] or (1,2,3)
            match = re.match(r'[\[\(](.+)[\]\)]', value_str)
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
        """Parse a scalar value to its appropriate type."""
        value_str = value_str.strip().strip('"\'')
        
        # Try boolean first (before true/false get converted to int 1/0)
        if value_str.lower() in ('true', 'false'):
            return 1 if value_str.lower() == 'true' else 0
        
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
        logger.debug(f"Generated SQL WHERE: {where_clause} with params: {params}")
        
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
