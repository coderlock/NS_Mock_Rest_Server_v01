# NetSuite Mock Server - Parking Lot  

**Future Enhancements and Deferred Features**

This document tracks features and improvements that were identified during Phase 1 development but deferred to future phases to maintain MVP scope.

---

## Phase 2 - Planned Enhancements

### 1. **SuiteQL Query Endpoint** 
**Priority:** HIGH  
**Estimated Effort:** 5-7 days

**Description:**  
Implement the `/services/rest/query/v1/suiteql` endpoint to support SQL-like queries against the mock database.

**Benefits:**
- Enables complex queries without multiple API calls
- Closer parity with production NetSuite
- Leverages existing SQLite backend

**Technical Notes:**
- Parse SuiteQL syntax
- Map to SQLite queries
- Handle joins, aggregations, subqueries
- Support pagination

**Dependencies:**
- None (SQLite already in place)

---

### 2. **Input Validation Enhancement**
**Priority:** MEDIUM  
**Estimated Effort:** 2-3 days

**Description:**  
Add field-level validation with friendly error messages before database operations.

**Benefits:**
- Better error messages for developers
- Catch issues before database constraints
- Clearer API documentation

**Examples:**
```python
# Validate required fields
if record_type == 'customer':
    if not data.get('companyName') and not (data.get('firstName') and data.get('lastName')):
        return error('Customer requires companyName or firstName + lastName')

# Validate reference fields
if 'subsidiary' in data:
    if not store.get('subsidiary', data['subsidiary']['id']):
        return error(f"Subsidiary {data['subsidiary']['id']} not found")
```

**Technical Notes:**
- Create validation module
- Add record-type-specific validators
- Return NetSuite-formatted validation errors

---

### 3. **Explicit Transaction Handling**
**Priority:** MEDIUM  
**Estimated Effort:** 1-2 days

**Description:**  
Wrap multi-step operations (especially creates with line items) in explicit database transactions.

**Benefits:**
- Prevents partial creates on failures
- Improves data consistency
- Better error recovery

**Technical Implementation:**
```python
def create(self, record_type: str, data: Dict) -> Dict:
    conn = get_connection()
    try:
        conn.execute('BEGIN TRANSACTION')
        # Create header
        # Create line items
        conn.execute('COMMIT')
    except Exception:
        conn.execute('ROLLBACK')
        raise
    finally:
        conn.close()
```

---

### 4. **Health Check Enhancement**
**Priority:** LOW  
**Estimated Effort:** 0.5 days

**Description:**  
Add database connectivity and data integrity checks to `/health` endpoint.

**Example Response:**
```json
{
    "status": "healthy",
    "checks": {
        "database": {
            "status": "healthy",
            "path": "data/mock.db",
            "size_mb": 0.5,
            "tables": 11,
            "seed_data_loaded": true
        },
        "api": {
            "status": "healthy",
            "endpoints_registered": 6
        }
    }
}
```

---

## Phase 3 - Advanced Features

### 5. **Additional Record Types**
**Priority:** MEDIUM  
**Estimated Effort:** 3-5 days per batch

**Description:**  
Add support for more NetSuite record types beyond the core 8.

**Candidates:**
- Contact
- Location
- Department
- Classification
- Payment
- Credit Memo
- Journal Entry
- Bin Transfer

**Technical Notes:**
- Update schema.sql
- Create seed data files
- Add formatters to store.py

---

### 6. **Saved Search Simulation**
**Priority:** MEDIUM  
**Estimated Effort:** 4-6 days

**Description:**  
Mock saved searches that agents may depend on.

**Features:**
- Define saved searches in JSON
- Execute via `/services/rest/search/{id}`
- Support filters and columns
- Return paginated results

---

### 7. **Custom Fields Support**
**Priority:** LOW  
**Estimated Effort:** 5-7 days

**Description:**  
Allow defining and using custom fields on records.

**Implementation:**
- Dynamic column creation
- Custom field definitions in JSON
- Validation for custom field types
- Include in API responses

---

## Docker & Deployment

### 8. **Docker Support**
**Priority:** MEDIUM (after Phase 2)  
**Estimated Effort:** 1-2 days

**Description:**  
Complete Docker implementation from Appendix E of build plan.

**Deliverables:**
- Dockerfile
- docker-compose.yml
- Docker Hub image
- Kubernetes deployment config (optional)

**Benefits:**
- Easier deployment
- Consistent environment
- CI/CD integration

---

## Performance & Scalability

### 9. **Connection Pooling**
**Priority:** LOW  
**Estimated Effort:** 1 day

**Description:**  
Implement SQLite connection pooling for better performance under load.

**Technical Notes:**
- SQLite handles concurrency well for testing scale
- Only needed if serving multiple concurrent agents

---

### 10. **Query Performance Optimization**
**Priority:** LOW  
**Estimated Effort:** 2-3 days

**Description:**  
Optimize slow queries and add caching.

**Features:**
- Index analysis
- Query plan optimization
- Optional Redis caching for frequent queries
- Lazy loading for relationships

---

## Developer Experience

### 11. **Admin UI**
**Priority:** LOW  
**Estimated Effort:** 7-10 days

**Description:**  
Web-based admin interface for managing mock data.

**Features:**
- Browse records
- Edit seed data
- View logs
- Reset database
- Import/export data

---

### 12. **Webhook Simulation**
**Priority:** LOW  
**Estimated Effort:** 3-4 days

**Description:**  
Mock NetSuite's webhook functionality for testing event-driven agents.

**Features:**
- Register webhook URLs
- Trigger on record changes
- Configurable event types
- Replay webhooks

---

## Testing & Quality

### 13. **Load Testing Suite**
**Priority:** LOW  
**Estimated Effort:** 2-3 days

**Description:**  
Performance and load testing infrastructure.

**Tools:**
- Locust or JMeter
- Test scenarios
- Performance baselines
- Regression detection

---

### 14. **Compatible Types Testing**
**Priority:** MEDIUM  
**Estimated Effort:** 2 days

**Description:**  
Comprehensive tests comparing mock responses to real NetSuite.

**Features:**
- Record real NetSuite responses
- Compare against mock
- Identify format differences
- Auto-generate compatibility reports

---

## Security

### 15. **Full OAuth Signature Verification**
**Priority:** LOW (only if needed for production-like testing)  
**Estimated Effort:** 3-4 days

**Description:**  
Implement complete OAuth 1.0 signature verification.

**Technical Notes:**
- Currently validates structure only
- Full verification requires:
  - Signature base string generation
  - HMAC-SHA256 computation
  - Timestamp nonce tracking

---

## Documentation

### 16. **Interactive API Documentation**
**Priority:** LOW  
**Estimated Effort:** 2 days

**Description:**  
Swagger/OpenAPI documentation with try-it-out functionality.

**Features:**
- Auto-generated from code
- Interactive request builder
- Example responses
- Authentication helper

---

## Integration & Compatibility

### 17. **NetSuite SDK Compatibility Layer**
**Priority:** MEDIUM  
**Estimated Effort:** 5-7 days

**Description:**  
Support for NetSuite's official Python SDK.

**Features:**
- Drop-in replacement
- Same API surface
- Configuration shim
- Migration guide

---

### 18. **SuiteTalk (SOAP) Support**
**Priority:** LOW  
**Estimated Effort:** 10-15 days

**Description:**  
Mock the legacy SOAP API for older integrations.

**Technical Notes:**
- WSDL generation
- SOAP envelope parsing
- XML response formatting
- Complex type support

---

## Monitoring & Observability

### 19. **Request/Response Logging**
**Priority:** MEDIUM  
**Estimated Effort:** 1-2 days

**Description:**  
Detailed logging of all API requests and responses.

**Features:**
- Structured JSON logs
- Request/response correlation IDs
- Performance metrics
- Error tracking

---

### 20. **Metrics Export**
**Priority:** LOW  
**Estimated Effort:** 2 days

**Description:**  
Export metrics for monitoring systems.

**Features:**
- Prometheus endpoint
- Request counts
- Response times
- Error rates
- Database statistics

---

## Items Considered and Rejected

### ❌ Multi-tenant Support
**Reason:** Out of scope for testing mock server. Single-tenant is sufficient.

### ❌ Real-time Synchronization with NetSuite
**Reason:** Defeats purpose of offline testing environment.

### ❌ GraphQL API
**Reason:** NetSuite doesn't provide GraphQL. Would reduce compatibility.

---

## How to Propose New Items

To add items to this parking lot:

1. Create an issue with the enhancement proposal
2. Include:
   - Description
   - Use case
   - Estimated effort
   - Priority justification
3. Label as `enhancement` and `parking-lot`
4. Team will review and add to this document

---

## Priority Definitions

- **HIGH**: Needed for primary use cases
- **MEDIUM**: Valuable but not critical
- **LOW**: Nice to have, future consideration

---

**Last Updated:** February 13, 2026  
**Document Version:** 1.0
