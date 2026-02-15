"""
SuiteQL API Blueprint

Provides POST /suiteql endpoint for executing SuiteQL queries.
"""

import logging
from flask import Blueprint, request, jsonify

from auth.tba_validator import require_auth
from data.suiteql_executor import SuiteQLExecutor, SuiteQLSyntaxError, SuiteQLSecurityError


logger = logging.getLogger(__name__)

suiteql_bp = Blueprint('suiteql', __name__)


@suiteql_bp.route('/suiteql', methods=['POST'])
@require_auth
def execute_suiteql():
    """
    Execute a SuiteQL query against the mock database.
    
    Request Body:
        {"q": "SELECT ... FROM ... WHERE ..."}
    
    Query Parameters:
        limit (int): Maximum rows to return (default: 1000)
        offset (int): Rows to skip (default: 0)
    
    Returns:
        JSON response with query results
    """
    data = request.get_json()
    
    if not data or 'q' not in data:
        return _error_response(
            'missing-query',
            'Missing Query',
            400,
            'Request body must contain "q" field with SuiteQL query'
        )
    
    query = data['q']
    limit = request.args.get('limit', 1000, type=int)
    offset = request.args.get('offset', 0, type=int)
    
    # Validate limits
    if limit < 1 or limit > 10000:
        return _error_response(
            'invalid-limit',
            'Invalid Limit',
            400,
            'Limit must be between 1 and 10000'
        )
    
    if offset < 0:
        return _error_response(
            'invalid-offset',
            'Invalid Offset',
            400,
            'Offset must be non-negative'
        )
    
    executor = SuiteQLExecutor()
    
    try:
        result = executor.execute(query, limit=limit, offset=offset)
        return jsonify(result)
    except SuiteQLSecurityError as e:
        logger.warning(f"Security error: {str(e)}")
        return _error_response(
            'forbidden-query',
            'Query Not Permitted',
            403,
            str(e)
        )
    except SuiteQLSyntaxError as e:
        logger.warning(f"Syntax error: {str(e)}")
        return _error_response(
            'invalid-query',
            'Invalid SuiteQL Query',
            400,
            str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return _error_response(
            'internal-error',
            'Internal Server Error',
            500,
            'An unexpected error occurred while executing the query'
        )


def _error_response(error_type: str, title: str, status: int, detail: str):
    """Format error response in NetSuite style."""
    return jsonify({
        'type': f'https://www.netsuite.com/problems/{error_type}',
        'title': title,
        'status': status,
        'detail': detail,
        'o:errorDetails': [{'detail': detail, 'o:errorCode': error_type.upper().replace('-', '_')}]
    }), status
