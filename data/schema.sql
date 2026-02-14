-- NetSuite Mock Server Database Schema
-- Version: 1.0
-- 
-- This schema mirrors NetSuite's record structure for testing purposes.
-- Tables use INTEGER PRIMARY KEY for auto-increment behavior.

-- ============================================================
-- SUBSIDIARY
-- ============================================================
CREATE TABLE IF NOT EXISTS subsidiary (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    country TEXT,
    
    FOREIGN KEY (parent_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_subsidiary_parent ON subsidiary(parent_id);

-- ============================================================
-- EMPLOYEE
-- ============================================================
CREATE TABLE IF NOT EXISTS employee (
    id INTEGER PRIMARY KEY,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    title TEXT,
    subsidiary_id INTEGER,
    supervisor_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (supervisor_id) REFERENCES employee(id)
);

CREATE INDEX IF NOT EXISTS idx_employee_subsidiary ON employee(subsidiary_id);

-- ============================================================
-- CUSTOMER
-- ============================================================
CREATE TABLE IF NOT EXISTS customer (
    id INTEGER PRIMARY KEY,
    companyname TEXT,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    subsidiary_id INTEGER,
    salesrep_id INTEGER,
    parent_id INTEGER,
    isperson INTEGER DEFAULT 0,
    status_id TEXT,
    status_refname TEXT,
    balance REAL DEFAULT 0,
    creditlimit REAL DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (salesrep_id) REFERENCES employee(id),
    FOREIGN KEY (parent_id) REFERENCES customer(id)
);

CREATE INDEX IF NOT EXISTS idx_customer_subsidiary ON customer(subsidiary_id);
CREATE INDEX IF NOT EXISTS idx_customer_salesrep ON customer(salesrep_id);

-- ============================================================
-- VENDOR
-- ============================================================
CREATE TABLE IF NOT EXISTS vendor (
    id INTEGER PRIMARY KEY,
    companyname TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    subsidiary_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    balance REAL DEFAULT 0,
    creditlimit REAL DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_vendor_subsidiary ON vendor(subsidiary_id);

-- ============================================================
-- ITEM
-- ============================================================
CREATE TABLE IF NOT EXISTS item (
    id INTEGER PRIMARY KEY,
    itemid TEXT NOT NULL UNIQUE,
    displayname TEXT,
    description TEXT,
    baseprice REAL DEFAULT 0,
    cost REAL DEFAULT 0,
    itemtype TEXT,
    isinactive INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_item_itemid ON item(itemid);

-- ============================================================
-- SALES ORDER
-- ============================================================
CREATE TABLE IF NOT EXISTS salesorder (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    total REAL DEFAULT 0,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_salesorder_entity ON salesorder(entity_id);
CREATE INDEX IF NOT EXISTS idx_salesorder_tranid ON salesorder(tranid);

-- ============================================================
-- SALES ORDER LINE
-- ============================================================
CREATE TABLE IF NOT EXISTS salesorderline (
    id INTEGER PRIMARY KEY,
    salesorder_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (salesorder_id) REFERENCES salesorder(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(salesorder_id, line)
);

CREATE INDEX IF NOT EXISTS idx_salesorderline_order ON salesorderline(salesorder_id);

-- ============================================================
-- INVOICE
-- ============================================================
CREATE TABLE IF NOT EXISTS invoice (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    duedate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    total REAL DEFAULT 0,
    amountremaining REAL DEFAULT 0,
    createdfrom_id INTEGER,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (createdfrom_id) REFERENCES salesorder(id)
);

CREATE INDEX IF NOT EXISTS idx_invoice_entity ON invoice(entity_id);
CREATE INDEX IF NOT EXISTS idx_invoice_createdfrom ON invoice(createdfrom_id);

-- ============================================================
-- INVOICE LINE
-- ============================================================
CREATE TABLE IF NOT EXISTS invoiceline (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (invoice_id) REFERENCES invoice(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(invoice_id, line)
);

CREATE INDEX IF NOT EXISTS idx_invoiceline_invoice ON invoiceline(invoice_id);

-- ============================================================
-- PURCHASE ORDER
-- ============================================================
CREATE TABLE IF NOT EXISTS purchaseorder (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    total REAL DEFAULT 0,
    
    FOREIGN KEY (entity_id) REFERENCES vendor(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_purchaseorder_entity ON purchaseorder(entity_id);

-- ============================================================
-- PURCHASE ORDER LINE
-- ============================================================
CREATE TABLE IF NOT EXISTS purchaseorderline (
    id INTEGER PRIMARY KEY,
    purchaseorder_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (purchaseorder_id) REFERENCES purchaseorder(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(purchaseorder_id, line)
);

CREATE INDEX IF NOT EXISTS idx_purchaseorderline_order ON purchaseorderline(purchaseorder_id);
