# NetSuite Mock Server - Postman Testing Guide

Complete step-by-step guide to test the NetSuite Mock REST Server using Postman.

---

## Prerequisites

1. **Postman installed** (Desktop app or web version)
2. **Server running** (see Server Setup section below)

---

## Server Setup

### 1. Open PowerShell in Project Directory
Navigate to: `C:\Users\mike_\OneDrive\Documents\NS_Mock_Rest_Server`

### 2. Activate Virtual Environment
```powershell
.\venv\Scripts\Activate.ps1
```
You should see `(venv)` in your prompt.

### 3. Start the Server
```powershell
python server.py
```

### 4. Verify Server is Running
You should see:
```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║              NetSuite Mock REST Server                       ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

[INFO] Server starting...
[INFO] Server is ready at http://0.0.0.0:8080
```

**Leave this terminal window open!** The server must keep running while you test.

---

## Postman Setup

### Create a New Collection

1. Open Postman
2. Click **"Collections"** in the left sidebar
3. Click **"+"** or **"Create Collection"** button
4. Name it: **"NetSuite Mock Server"**
5. Click **"Create"**

### Set Collection Variables (Optional but Recommended)

1. Click on your **"NetSuite Mock Server"** collection
2. Click the **"Variables"** tab
3. Add this variable:
   - **Variable**: `baseUrl`
   - **Initial Value**: `http://localhost:8080`
   - **Current Value**: `http://localhost:8080`
4. Click **"Save"**

Now you can use `{{baseUrl}}` in all requests!

---

## Test 1: Health Check (No Auth)

### Create the Request

1. Click on your collection **"NetSuite Mock Server"**
2. Click **"Add request"** or the **"..."** menu → **"Add request"**
3. Name it: **"Health Check"**
4. Press Enter to save

### Configure the Request

1. Set method to **GET** (dropdown on the left)
2. Enter URL: `http://localhost:8080/health`
   - Or use: `{{baseUrl}}/health` if you set up variables
3. Leave **Headers** empty (no auth needed)
4. Click **"Send"** (blue button)

### Expected Response

**Status: 200 OK**
```json
{
    "status": "healthy",
    "mock": true,
    "version": "1.0.0",
    "phase": 1,
    "storage": "sqlite",
    "recordTypes": [
        "subsidiary",
        "employee",
        "customer",
        "vendor",
        "item",
        "salesOrder",
        "invoice",
        "purchaseOrder"
    ]
}
```

✅ **If you see this, the server is working!**

---

## Test 2: Get Mock Credentials

### Create the Request

1. Click **"Add request"** in your collection
2. Name it: **"Get Mock Credentials"**
3. Press Enter

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/mock/credentials`
   - Or: `{{baseUrl}}/mock/credentials`
3. No headers needed
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "credentials": {
        "account_id": "TSTDRV123456",
        "consumer_key": "mock_consumer_key",
        "consumer_secret": "mock_consumer_secret",
        "token_id": "mock_token",
        "token_secret": "mock_token_secret",
        "base_url": "http://localhost:8080"
    },
    "usage": {
        "description": "Use these credentials to configure your NetSuite client",
        "environment_variables": {
            "NETSUITE_ACCOUNT_ID": "TSTDRV123456",
            "NETSUITE_CONSUMER_KEY": "mock_consumer_key",
            "NETSUITE_CONSUMER_SECRET": "mock_consumer_secret",
            "NETSUITE_TOKEN_ID": "mock_token",
            "NETSUITE_TOKEN_SECRET": "mock_token_secret",
            "NETSUITE_BASE_URL": "http://localhost:8080"
        }
    }
}
```

✅ **Save these credentials - you'll need them for authentication!**

---

## Setting Up Authentication Headers

All REST API endpoints (except `/health` and `/mock/*`) require OAuth authentication.

### Option A: Add Headers to Each Request (Manual)

For each authenticated request:

1. Click the **"Headers"** tab (below URL bar)
2. Click **"Add header"**
3. Enter:
   - **Key**: `Authorization`
   - **Value**: `OAuth realm="TSTDRV123456", oauth_consumer_key="mock_consumer_key", oauth_token="mock_token", oauth_signature_method="HMAC-SHA256", oauth_timestamp="1234567890", oauth_nonce="mock_nonce", oauth_version="1.0", oauth_signature="mock_signature"`
4. Add another header:
   - **Key**: `Content-Type`
   - **Value**: `application/json`

### Option B: Set Collection-Level Headers (Recommended)

Set once, applies to all requests:

1. Click on your **"NetSuite Mock Server"** collection
2. Click the **"Authorization"** tab
3. Under **"Type"**, select **"No Auth"** (we'll use headers instead)
4. Click the **"Headers"** tab
5. Add these headers:

   **Header 1:**
   - **Key**: `Authorization`
   - **Value**: `OAuth realm="TSTDRV123456", oauth_consumer_key="mock_consumer_key", oauth_token="mock_token", oauth_signature_method="HMAC-SHA256", oauth_timestamp="1234567890", oauth_nonce="mock_nonce", oauth_version="1.0", oauth_signature="mock_signature"`

   **Header 2:**
   - **Key**: `Content-Type`
   - **Value**: `application/json`

6. Click **"Save"**

Now all requests in this collection will automatically include these headers!

**📝 Quick Copy for Authorization Header:**
```
OAuth realm="TSTDRV123456", oauth_consumer_key="mock_consumer_key", oauth_token="mock_token", oauth_signature_method="HMAC-SHA256", oauth_timestamp="1234567890", oauth_nonce="mock_nonce", oauth_version="1.0", oauth_signature="mock_signature"
```

---

## Test 3: List All Customers

### Create the Request

1. Click **"Add request"**
2. Name: **"List Customers"**
3. Press Enter

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/services/rest/record/v1/customer`
   - Or: `{{baseUrl}}/services/rest/record/v1/customer`
3. Headers: *Automatically inherited from collection (if you set them up)*
   - Or manually add Authorization + Content-Type headers
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "count": 5,
    "hasMore": false,
    "items": [
        {
            "id": "1",
            "companyName": "Acme Corporation",
            "email": "contact@acme.com",
            "phone": "555-0100",
            "subsidiary": {
                "id": "1",
                "name": "Parent Company"
            }
        },
        {
            "id": "2",
            "companyName": "Beta Industries",
            "email": "info@betaindustries.com",
            "phone": "555-0101",
            "subsidiary": {
                "id": "1",
                "name": "Parent Company"
            }
        }
        // ... 3 more customers
    ],
    "links": [
        {
            "rel": "self",
            "href": "http://localhost:8080/services/rest/record/v1/customer"
        }
    ],
    "offset": 0,
    "totalResults": 5
}
```

✅ **You should see 5 customers from the seed data!**

---

## Test 4: Get Specific Customer

### Create the Request

1. Click **"Add request"**
2. Name: **"Get Customer by ID"**
3. Press Enter

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/services/rest/record/v1/customer/1`
   - Or: `{{baseUrl}}/services/rest/record/v1/customer/1`
3. Headers: *Inherited from collection*
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "id": "1",
    "companyName": "Acme Corporation",
    "email": "contact@acme.com",
    "phone": "555-0100",
    "subsidiary": {
        "id": "1",
        "name": "Parent Company"
    }
}
```

---

## Test 5: Create New Customer

### Create the Request

1. Click **"Add request"**
2. Name: **"Create Customer"**
3. Press Enter

### Configure the Request

1. Method: **POST** (change from GET dropdown)
2. URL: `http://localhost:8080/services/rest/record/v1/customer`
   - Or: `{{baseUrl}}/services/rest/record/v1/customer`
3. Click the **"Body"** tab (below URL)
4. Select **"raw"** radio button
5. Change dropdown from "Text" to **"JSON"**
6. Enter this JSON:
```json
{
    "companyName": "Test Customer Ltd",
    "email": "test@testcustomer.com",
    "phone": "555-9999",
    "subsidiary": {
        "id": "1"
    }
}
```
7. Click **"Send"**

### Expected Response

**Status: 201 Created**
```json
{
    "id": "6",
    "companyName": "Test Customer Ltd",
    "email": "test@testcustomer.com",
    "phone": "555-9999",
    "subsidiary": {
        "id": "1",
        "name": "Parent Company"
    }
}
```

✅ **Note the new ID: "6" - you'll use this in the next tests!**

---

## Test 6: Update Customer

### Create the Request

1. Click **"Add request"**
2. Name: **"Update Customer"**
3. Press Enter

### Configure the Request

1. Method: **PATCH** (select from dropdown)
2. URL: `http://localhost:8080/services/rest/record/v1/customer/6`
   - Or: `{{baseUrl}}/services/rest/record/v1/customer/6`
   - **Use the ID from the create response!**
3. Click **"Body"** tab
4. Select **"raw"** and **"JSON"**
5. Enter:
```json
{
    "phone": "555-8888",
    "email": "updated@testcustomer.com"
}
```
6. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "id": "6",
    "companyName": "Test Customer Ltd",
    "email": "updated@testcustomer.com",
    "phone": "555-8888",
    "subsidiary": {
        "id": "1",
        "name": "Parent Company"
    }
}
```

✅ **Notice the email and phone were updated!**

---

## Test 7: Get Sales Order with Line Items

### Create the Request

1. Click **"Add request"**
2. Name: **"Get Sales Order"**

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/services/rest/record/v1/salesOrder/1`
   - Or: `{{baseUrl}}/services/rest/record/v1/salesOrder/1`
3. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "id": "1",
    "tranId": "SO-001",
    "tranDate": "2024-01-15",
    "status": "Pending Approval",
    "entity": {
        "id": "1",
        "name": "Acme Corporation"
    },
    "subsidiary": {
        "id": "1",
        "name": "Parent Company"
    },
    "item": [
        {
            "line": 1,
            "item": {
                "id": "1",
                "name": "Widget A"
            },
            "quantity": 10,
            "rate": 25.0,
            "amount": 250.0
        },
        {
            "line": 2,
            "item": {
                "id": "2",
                "name": "Widget B"
            },
            "quantity": 5,
            "rate": 50.0,
            "amount": 250.0
        }
    ]
}
```

✅ **Notice the nested line items in the "item" array!**

---

## Test 8: Get Sublist Only (Line Items)

### Create the Request

1. Click **"Add request"**
2. Name: **"Get Sales Order Line Items"**

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/services/rest/record/v1/salesOrder/1/item`
   - Or: `{{baseUrl}}/services/rest/record/v1/salesOrder/1/item`
   - **Note the `/item` at the end!**
3. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "count": 2,
    "items": [
        {
            "line": 1,
            "item": {
                "id": "1",
                "name": "Widget A"
            },
            "quantity": 10,
            "rate": 25.0,
            "amount": 250.0
        },
        {
            "line": 2,
            "item": {
                "id": "2",
                "name": "Widget B"
            },
            "quantity": 5,
            "rate": 50.0,
            "amount": 250.0
        }
    ]
}
```

✅ **Only line items returned, not the entire sales order!**

---

## Test 9: Create Sales Order with Line Items

### Create the Request

1. Click **"Add request"**
2. Name: **"Create Sales Order"**

### Configure the Request

1. Method: **POST**
2. URL: `http://localhost:8080/services/rest/record/v1/salesOrder`
   - Or: `{{baseUrl}}/services/rest/record/v1/salesOrder`
3. Click **"Body"** tab → **"raw"** → **"JSON"**
4. Enter:
```json
{
    "tranId": "SO-TEST-001",
    "tranDate": "2024-02-13",
    "status": "Pending Approval",
    "entity": {
        "id": "2"
    },
    "subsidiary": {
        "id": "1"
    },
    "item": [
        {
            "item": {
                "id": "3"
            },
            "quantity": 15,
            "rate": 30.00
        },
        {
            "item": {
                "id": "4"
            },
            "quantity": 20,
            "rate": 15.00
        }
    ]
}
```
5. Click **"Send"**

### Expected Response

**Status: 201 Created**
```json
{
    "id": "5",
    "tranId": "SO-TEST-001",
    "tranDate": "2024-02-13",
    "status": "Pending Approval",
    "entity": {
        "id": "2",
        "name": "Beta Industries"
    },
    "subsidiary": {
        "id": "1",
        "name": "Parent Company"
    },
    "item": [
        {
            "line": 1,
            "item": {
                "id": "3",
                "name": "Service - Consulting"
            },
            "quantity": 15,
            "rate": 30.0,
            "amount": 450.0
        },
        {
            "line": 2,
            "item": {
                "id": "4",
                "name": "Service - Support"
            },
            "quantity": 20,
            "rate": 15.0,
            "amount": 300.0
        }
    ]
}
```

✅ **Sales order created with 2 line items and automatic amount calculation!**

---

## Test 10: Delete Customer

### Create the Request

1. Click **"Add request"**
2. Name: **"Delete Customer"**

### Configure the Request

1. Method: **DELETE** (select from dropdown)
2. URL: `http://localhost:8080/services/rest/record/v1/customer/6`
   - Or: `{{baseUrl}}/services/rest/record/v1/customer/6`
   - **Use the ID you created earlier!**
3. No body needed for DELETE
4. Click **"Send"**

### Expected Response

**Status: 204 No Content**
- Empty response body
- Just the status code 204

✅ **To verify deletion, try to GET customer 6 - it should return 404!**

---

## Test 11: Error Handling - Missing Auth

### Create the Request

1. Click **"Add request"**
2. Name: **"Test Missing Auth Error"**

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/services/rest/record/v1/customer`
3. Click the **"Headers"** tab
4. **Uncheck** the `Authorization` header (to disable it)
5. Click **"Send"**

### Expected Response

**Status: 401 Unauthorized**
```json
{
    "error": {
        "code": "UNAUTHORIZED",
        "message": "Missing Authorization header"
    }
}
```

✅ **Authentication is working!**

**Don't forget to re-enable the Authorization header after this test!**

---

## Test 12: Error Handling - Record Not Found

### Create the Request

1. Click **"Add request"**
2. Name: **"Test Not Found Error"**

### Configure the Request

1. Method: **GET**
2. URL: `http://localhost:8080/services/rest/record/v1/customer/99999`
   - Or: `{{baseUrl}}/services/rest/record/v1/customer/99999`
3. Make sure Authorization header is enabled
4. Click **"Send"**

### Expected Response

**Status: 404 Not Found**
```json
{
    "error": {
        "code": "NOT_FOUND",
        "message": "customer with id 99999 not found"
    }
}
```

✅ **Error handling is working!**

---

## SuiteQL Tests

⚠️ **IMPORTANT: All SuiteQL queries MUST use the POST method!** ⚠️

All SuiteQL queries use the **POST** method on the `/services/rest/query/v1/suiteql` endpoint.

### Test 13: Basic SuiteQL Query

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - List Customers"**

### Configure the Request

1. Method: **POST** ⬅️ **Must be POST, not GET!**
2. URL: `http://localhost:8080/services/rest/query/v1/suiteql`
   - Or: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Click **"Body"** tab → **"raw"** → **"JSON"**
4. Enter:
```json
{
    "q": "SELECT id, companyname, email, phone FROM customer"
}
```
5. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "companyname": "Acme Corporation",
            "email": "contact@acme.com",
            "phone": "555-0100"
        },
        {
            "id": "2",
            "companyname": "Beta Industries",
            "email": "info@betaindustries.com",
            "phone": "555-0101"
        }
        // ... more customers
    ],
    "links": [
        {
            "rel": "self",
            "href": "http://localhost:8080/services/rest/query/v1/suiteql"
        }
    ],
    "count": 5,
    "hasMore": false,
    "offset": 0,
    "totalResults": 5
}
```

✅ **SuiteQL returns query results in a standard format!**

---

### Test 14: SuiteQL with WHERE Clause

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Filter Customers"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT id, companyname, email FROM customer WHERE companyname LIKE '%Corp%'"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "companyname": "Acme Corporation",
            "email": "contact@acme.com"
        }
    ],
    "count": 1,
    "totalResults": 1,
    "hasMore": false,
    "offset": 0
}
```

✅ **WHERE clause filters results correctly!**

---

### Test 15: SuiteQL with JOIN

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Join Customers and Subsidiaries"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT c.id, c.companyname, s.name as subsidiary_name FROM customer c INNER JOIN subsidiary s ON c.subsidiary_id = s.id"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "companyname": "Acme Corporation",
            "subsidiary_name": "Parent Company"
        },
        {
            "id": "2",
            "companyname": "Beta Industries",
            "subsidiary_name": "Parent Company"
        }
        // ... more results
    ],
    "count": 5,
    "totalResults": 5,
    "hasMore": false,
    "offset": 0
}
```

✅ **JOINs work to combine data from multiple tables!**

---

### Test 16: SuiteQL with ORDER BY

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Sort Customers"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT id, companyname, email FROM customer ORDER BY companyname"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
- Results will be sorted alphabetically by company name
- First record should be "Acme Corporation"

✅ **ORDER BY sorts results correctly!**

---

### Test 17: SuiteQL with Pagination

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Paginated Results"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql?limit=2&offset=0`
   - Note the query parameters!
3. Body (JSON):
```json
{
    "q": "SELECT id, companyname FROM customer ORDER BY id"
}
```
4. Click **"Send"**

### Expected Response (First Page)

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "companyname": "Acme Corporation"
        },
        {
            "id": "2",
            "companyname": "Beta Industries"
        }
    ],
    "count": 2,
    "totalResults": 5,
    "hasMore": true,
    "offset": 0
}
```

✅ **Notice: hasMore is true because there are more results!**

### Get Next Page

Change URL to: `{{baseUrl}}/services/rest/query/v1/suiteql?limit=2&offset=2`

This will return records 3 and 4.

---

### Test 18: SuiteQL - Query Sales Orders

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Sales Orders with Details"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT so.id, so.tranid, so.trandate, so.status, c.companyname as customer_name FROM salesorder so INNER JOIN customer c ON so.entity_id = c.id WHERE so.status = 'Pending Approval'"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "tranid": "SO-001",
            "trandate": "2024-01-15",
            "status": "Pending Approval",
            "customer_name": "Acme Corporation"
        }
        // ... more pending sales orders
    ],
    "count": 2,
    "totalResults": 2,
    "hasMore": false,
    "offset": 0
}
```

✅ **Complex queries with joins and filters work together!**

---

### Test 19: SuiteQL with Multiple Conditions

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Complex WHERE Clause"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT id, companyname, balance, creditlimit FROM customer WHERE balance > 0 AND creditlimit >= 10000"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
- Returns only customers with both positive balance AND credit limit >= 10000
- May return 0 results if no customers meet both criteria

✅ **Multiple conditions with AND work correctly!**

---

### Test 20: SuiteQL with IN Operator

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - IN Operator"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT id, name FROM subsidiary WHERE id IN (1, 2, 3)"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "name": "Parent Company"
        },
        {
            "id": "2",
            "name": "US Subsidiary"
        },
        {
            "id": "3",
            "name": "EU Subsidiary"
        }
    ],
    "count": 3,
    "totalResults": 3,
    "hasMore": false,
    "offset": 0
}
```

✅ **IN operator filters by multiple values!**

---

### Test 21: SuiteQL with CamelCase Fields

SuiteQL automatically translates NetSuite-style camelCase field names.

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - CamelCase Fields"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT id, companyName, firstName, lastName FROM employee"
}
```
4. Click **"Send"**

### Expected Response

**Status: 200 OK**
```json
{
    "items": [
        {
            "id": "1",
            "companyname": "Parent Company",
            "firstname": "John",
            "lastname": "Smith"
        }
        // ... more employees
    ],
    "count": 3,
    "totalResults": 3
}
```

✅ **Field names are translated: companyName → companyname, firstName → firstname**

---

### Test 22: SuiteQL Error - Missing Query

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Error Missing Query"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "query": "SELECT * FROM customer"
}
```
   - **Note: Wrong field name! Should be "q" not "query"**
4. Click **"Send"**

### Expected Response

**Status: 400 Bad Request**
```json
{
    "type": "https://www.netsuite.com/problems/missing-query",
    "title": "Missing Query",
    "status": 400,
    "detail": "Request body must contain \"q\" field with SuiteQL query"
}
```

✅ **Validation catches missing query field!**

---

### Test 23: SuiteQL Error - SQL Injection Protection

### Create the Request

1. Click **"Add request"**
2. Name: **"SuiteQL - Security Test"**

### Configure the Request

1. Method: **POST**
2. URL: `{{baseUrl}}/services/rest/query/v1/suiteql`
3. Body (JSON):
```json
{
    "q": "SELECT id FROM customer; DROP TABLE customer;"
}
```
   - **Attempting SQL injection!**
4. Click **"Send"**

### Expected Response

**Status: 403 Forbidden**
```json
{
    "type": "https://www.netsuite.com/problems/forbidden-query",
    "title": "Query Not Permitted",
    "status": 403,
    "detail": "Query contains forbidden operations: DROP"
}
```

✅ **Security validation blocks dangerous queries!**

---

### SuiteQL Query Examples Reference

Here are more query examples you can try:

**Get all items with price > 100:**
```json
{
    "q": "SELECT id, name, baseprice FROM item WHERE baseprice > 100"
}
```

**Get invoices with their amounts:**
```json
{
    "q": "SELECT id, tranid, trandate, total FROM invoice ORDER BY trandate DESC"
}
```

**Get vendors by subsidiary:**
```json
{
    "q": "SELECT v.id, v.companyname, s.name as subsidiary FROM vendor v INNER JOIN subsidiary s ON v.subsidiary_id = s.id"
}
```

**Count records by subsidiary:**
```json
{
    "q": "SELECT subsidiary_id, COUNT(*) as customer_count FROM customer GROUP BY subsidiary_id"
}
```

**Get purchase orders with vendor info:**
```json
{
    "q": "SELECT po.tranid, po.trandate, v.companyname as vendor_name FROM purchaseorder po INNER JOIN vendor v ON po.entity_id = v.id"
}
```

---

## Quick Test All Record Types

Create these GET requests to test all available record types:

### 1. List Subsidiaries
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/subsidiary`
- Expected: 3 subsidiaries

### 2. List Employees
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/employee`
- Expected: 3 employees

### 3. List Customers
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/customer`
- Expected: 5 customers

### 4. List Vendors
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/vendor`
- Expected: 3 vendors

### 5. List Items
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/item`
- Expected: 6 items

### 6. List Sales Orders
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/salesOrder`
- Expected: 4 sales orders

### 7. List Invoices
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/invoice`
- Expected: 3 invoices

### 8. List Purchase Orders
- Method: **GET**
- URL: `{{baseUrl}}/services/rest/record/v1/purchaseOrder`
- Expected: 3 purchase orders

---

## Using Postman's Collection Runner

To run ALL your tests at once:

1. Click on your **"NetSuite Mock Server"** collection
2. Click the **"Run"** button (or "▶" icon)
3. This opens the **Collection Runner**
4. Select which requests to run (check all boxes)
5. Click **"Run NetSuite Mock Server"** button
6. Watch all tests execute automatically!

---

## Saving Your Work

### Export Collection

To share or backup your Postman collection:

1. Right-click on **"NetSuite Mock Server"** collection
2. Select **"Export"**
3. Choose **"Collection v2.1"** (recommended)
4. Click **"Export"**
5. Save the JSON file

### Import Collection

To import a saved collection:

1. Click **"Import"** button (top left)
2. Drag and drop the JSON file
3. Click **"Import"**

---

## Troubleshooting

### Issue: Connection Refused

**Problem:** `Error: connect ECONNREFUSED 127.0.0.1:8080`

**Solution:**
1. Check if server is running in PowerShell
2. Look for "Server is ready" message
3. If not running, start it: `python server.py`

---

### Issue: 401 Unauthorized

**Problem:** All authenticated requests return 401

**Solution:**
1. Check the `Authorization` header is present
2. Verify it starts with `OAuth realm=`
3. Make sure there are no extra spaces or line breaks
4. Try copying the header value again from this guide

---

### Issue: 404 Not Found

**Problem:** All requests return 404

**Solution:**
1. Double-check the URL is correct
2. Make sure you're using `http://localhost:8080` (not https)
3. Verify the endpoint path matches exactly
4. For specific records, check the ID exists

---

### Issue: 500 Internal Server Error

**Problem:** Server crashes or returns 500

**Solution:**
1. Check the server console output for error details
2. Look for Python stack traces
3. Verify JSON body is valid (use Postman's JSON validator)
4. Check relationships exist (e.g., subsidiary ID is valid)

---

### Issue: Empty Response Body

**Problem:** Postman shows no response

**Solution:**
1. Check if request is still "Sending..." (timeout issue)
2. Verify server didn't crash (check PowerShell window)
3. Try restarting the server
4. Check your firewall settings

---

### Issue: Can't See Request/Response

**Problem:** Postman interface issues

**Solution:**
1. Make sure you clicked **"Send"** button
2. Look at the bottom panel for response
3. Try switching between **"Pretty"**, **"Raw"**, and **"Preview"** tabs
4. Restart Postman if needed

---

### Issue: 405 Method Not Allowed (SuiteQL)

**Problem:** SuiteQL endpoint returns 405 Method Not Allowed

**Solution:**
1. **Check HTTP method is POST** (not GET)
   - SuiteQL MUST use POST method
   - Look at the dropdown to the left of the URL - it should say **POST**
2. Verify you have a JSON body with the "q" field
3. Make sure Content-Type header is `application/json`
4. URL should be: `/services/rest/query/v1/suiteql`

**Common mistake:** Creating the request and forgetting to change from GET to POST!

---

## Watching Server Logs

While testing in Postman, watch the PowerShell window where the server is running.

**You'll see logs like:**
```
[INFO] GET /services/rest/record/v1/customer - 200 OK
[INFO] POST /services/rest/record/v1/customer - 201 Created
[ERROR] Customer with id 99999 not found
```

This helps you understand what the server is doing in real-time!

---

## Next Steps

After testing with Postman:

1. ✅ **All requests working?** → Your server is ready for AI agent integration
2. 🔧 **Found issues?** → Check the troubleshooting section
3. 📝 **Want to customize?** → See README.md for configuration options
4. 🚀 **Ready to build agents?** → Use these same endpoints in your agent code

---

## Quick Reference Card

### Server Endpoints

| Endpoint | Method | Auth Required | Purpose |
|----------|--------|---------------|---------|
| `/health` | GET | ❌ No | Health check |
| `/mock/credentials` | GET | ❌ No | Get OAuth credentials |
| `/mock/reset` | POST | ❌ No | Reset database (dev only) |
| `/services/rest/record/v1/{type}` | GET | ✅ Yes | List records |
| `/services/rest/record/v1/{type}/{id}` | GET | ✅ Yes | Get record by ID |
| `/services/rest/record/v1/{type}` | POST | ✅ Yes | Create record |
| `/services/rest/record/v1/{type}/{id}` | PATCH | ✅ Yes | Update record |
| `/services/rest/record/v1/{type}/{id}` | DELETE | ✅ Yes | Delete record |
| `/services/rest/record/v1/{type}/{id}/{sublist}` | GET | ✅ Yes | Get sublist |
| `/services/rest/query/v1/suiteql` | POST | ✅ Yes | Execute SuiteQL query |

### Record Types

`subsidiary`, `employee`, `customer`, `vendor`, `item`, `salesOrder`, `invoice`, `purchaseOrder`

### SuiteQL Tables

`customer`, `vendor`, `employee`, `item`, `subsidiary`, `transaction`, `salesorder`, `invoice`, `purchaseorder`, `contact`, `opportunity`, `itemfulfillment`, `itemreceipt`, `customerpayment`, `vendorpayment`, `journalentry`

### SuiteQL Query Format

**Request Body:**
```json
{
    "q": "SELECT field1, field2 FROM table WHERE condition"
}
```

**Query Parameters (optional):**
- `limit`: Max rows to return (1-10000, default: 1000)
- `offset`: Rows to skip for pagination (default: 0)

**Supported SQL Features:**
- SELECT with specific fields or `*`
- WHERE with operators: `=`, `>`, `<`, `>=`, `<=`, `<>`, `LIKE`, `IN`, `IS NULL`
- AND/OR logical operators
- INNER JOIN, LEFT JOIN
- ORDER BY (ASC/DESC)
- GROUP BY (basic aggregations)
- Table aliases (e.g., `FROM customer c`)

**Field Name Translation:**
- camelCase fields auto-translate to lowercase (e.g., `companyName` → `companyname`)
- Reference fields map to `_id` columns (e.g., `subsidiary` → `subsidiary_id` in WHERE clauses)

### Required Headers (for authenticated endpoints)

```
Authorization: OAuth realm="TSTDRV123456", oauth_consumer_key="mock_consumer_key", oauth_token="mock_token", oauth_signature_method="HMAC-SHA256", oauth_timestamp="1234567890", oauth_nonce="mock_nonce", oauth_version="1.0", oauth_signature="mock_signature"
Content-Type: application/json
```

---

**Happy Testing! 🚀**

*For more information, see README.md in the project root.*
