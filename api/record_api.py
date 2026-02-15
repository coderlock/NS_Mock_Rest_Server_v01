"""
Record API endpoints for NetSuite Mock Server.

Implements REST API for CRUD operations on records.
"""

import logging
from flask import Blueprint, jsonify, request
from data.store import get_store
from data.filter_parser import FilterParser
from auth import require_auth


logger = logging.getLogger(__name__)

record_bp = Blueprint('record', __name__)


@record_bp.route('/<record_type>', methods=['GET'])
@require_auth
def list_records(record_type: str):
    """
    List records of a given type.
    
    Query Parameters:
        limit: Maximum records (default: 100)
        offset: Records to skip (default: 0)
        q: Filter expression (supports operators like GT, CONTAINS, etc.)
           Examples:
           - balance GT 1000
           - companyName CONTAINS "Corp"
           - balance GT 1000 AND subsidiary_id IS 2
    """
    store = get_store()
    
    limit = request.args.get('limit', 100, type=int)
    offset = request.args.get('offset', 0, type=int)
    filter_expr = request.args.get('q', '')
    
    logger.info(f"Listing {record_type} with limit={limit}, offset={offset}, filter={filter_expr}")
    
    # Parse filter expression if provided
    parsed_filter = None
    if filter_expr:
        parser = FilterParser()
        parsed_filter = parser.parse(filter_expr)
    
    records = store.query(record_type, parsed_filter=parsed_filter, limit=limit, offset=offset)
    total = store.get_record_count(record_type, parsed_filter=parsed_filter)
    
    return jsonify({
        'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{record_type}'}],
        'count': len(records),
        'hasMore': (offset + len(records)) < total,
        'items': records,
        'offset': offset,
        'totalResults': total
    })


@record_bp.route('/<record_type>/<record_id>', methods=['GET'])
@require_auth
def get_record(record_type: str, record_id: str):
    """Get a single record by ID."""
    store = get_store()
    
    logger.info(f"Getting {record_type}/{record_id}")
    record = store.get(record_type, record_id)
    
    if record is None:
        return _not_found_response(record_type, record_id)
    
    return jsonify(record)


@record_bp.route('/<record_type>', methods=['POST'])
@require_auth
def create_record(record_type: str):
    """Create a new record."""
    store = get_store()
    
    data = request.get_json()
    if not data:
        return _bad_request_response('Request body is required')
    
    logger.info(f"Creating {record_type}")
    
    try:
        record = store.create(record_type, data)
    except Exception as e:
        logger.error(f"Create failed: {e}")
        return _bad_request_response(str(e))
    
    response = jsonify(record)
    response.status_code = 201
    response.headers['Location'] = f"/services/rest/record/v1/{record_type}/{record['id']}"
    
    return response


@record_bp.route('/<record_type>/<record_id>', methods=['PATCH'])
@require_auth
def update_record(record_type: str, record_id: str):
    """Update an existing record."""
    store = get_store()
    
    data = request.get_json()
    if not data:
        return _bad_request_response('Request body is required')
    
    logger.info(f"Updating {record_type}/{record_id}")
    record = store.update(record_type, record_id, data)
    
    if record is None:
        return _not_found_response(record_type, record_id)
    
    return jsonify(record)


@record_bp.route('/<record_type>/<record_id>', methods=['DELETE'])
@require_auth
def delete_record(record_type: str, record_id: str):
    """Delete a record."""
    store = get_store()
    
    logger.info(f"Deleting {record_type}/{record_id}")
    success = store.delete(record_type, record_id)
    
    if not success:
        return _not_found_response(record_type, record_id)
    
    return '', 204


@record_bp.route('/<record_type>/<record_id>/<sublist_id>', methods=['GET'])
@require_auth
def get_sublist(record_type: str, record_id: str, sublist_id: str):
    """Get a sublist from a record."""
    store = get_store()
    
    # Verify parent record exists
    record = store.get(record_type, record_id)
    if record is None:
        return _not_found_response(record_type, record_id)
    
    # Get sublist
    logger.info(f"Getting {record_type}/{record_id}/{sublist_id}")
    items = store.get_sublist(record_type, record_id, sublist_id)
    
    if items is None:
        return jsonify({
            'type': 'https://www.netsuite.com/problems/sublist-not-found',
            'title': 'Sublist Not Found',
            'status': 404,
            'detail': f"Sublist '{sublist_id}' not found",
            'o:errorDetails': [{'detail': f"Sublist '{sublist_id}' not found"}]
        }), 404
    
    return jsonify({
        'links': [{'rel': 'self', 'href': f'/services/rest/record/v1/{record_type}/{record_id}/{sublist_id}'}],
        'items': items,
        'totalResults': len(items)
    })


def _parse_filter_expression(expression: str) -> dict:
    """Parse filter expression (field=value AND field2=value2)."""
    if not expression:
        return {}
    
    filters = {}
    parts = expression.split(' AND ')
    
    for part in parts:
        part = part.strip()
        if '=' in part:
            field, value = part.split('=', 1)
            filters[field.strip()] = value.strip().strip('"\'')
    
    return filters


def _not_found_response(record_type: str, record_id: str):
    """Generate 404 response."""
    return jsonify({
        'type': 'https://www.netsuite.com/problems/record-not-found',
        'title': 'Record Not Found',
        'status': 404,
        'detail': f'{record_type} with ID {record_id} not found',
        'o:errorDetails': [{'detail': f'Record not found: {record_type} {record_id}'}]
    }), 404


def _bad_request_response(message: str):
    """Generate 400 response."""
    return jsonify({
        'type': 'https://www.netsuite.com/problems/invalid-request',
        'title': 'Invalid Request',
        'status': 400,
        'detail': message,
        'o:errorDetails': [{'detail': message}]
    }), 400
