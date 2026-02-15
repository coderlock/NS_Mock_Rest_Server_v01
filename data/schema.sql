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

-- ============================================================
-- PHASE 2: Additional Record Types
-- ============================================================

-- ============================================================
-- CONTACT
-- ============================================================
CREATE TABLE IF NOT EXISTS contact (
    id INTEGER PRIMARY KEY,
    entityid TEXT,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    mobilephone TEXT,
    fax TEXT,
    title TEXT,
    company_id INTEGER,
    company_type TEXT,
    subsidiary_id INTEGER,
    isinactive INTEGER DEFAULT 0,
    isprimary INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_contact_company ON contact(company_id, company_type);
CREATE INDEX IF NOT EXISTS idx_contact_email ON contact(email);

-- ============================================================
-- OPPORTUNITY
-- ============================================================
CREATE TABLE IF NOT EXISTS opportunity (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    title TEXT,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    salesrep_id INTEGER,
    status_id TEXT,
    status_refname TEXT,
    probability REAL DEFAULT 0,
    projectedtotal REAL DEFAULT 0,
    weightedtotal REAL DEFAULT 0,
    expectedclosedate TEXT,
    actualclosedate TEXT,
    winlossreason_id TEXT,
    winlossreason_refname TEXT,
    memo TEXT,
    trandate TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id),
    FOREIGN KEY (salesrep_id) REFERENCES employee(id)
);

CREATE INDEX IF NOT EXISTS idx_opportunity_entity ON opportunity(entity_id);
CREATE INDEX IF NOT EXISTS idx_opportunity_status ON opportunity(status_id);
CREATE INDEX IF NOT EXISTS idx_opportunity_salesrep ON opportunity(salesrep_id);

CREATE TABLE IF NOT EXISTS opportunityline (
    id INTEGER PRIMARY KEY,
    opportunity_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    rate REAL DEFAULT 0,
    amount REAL DEFAULT 0,
    description TEXT,
    
    FOREIGN KEY (opportunity_id) REFERENCES opportunity(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(opportunity_id, line)
);

-- ============================================================
-- ITEM FULFILLMENT
-- ============================================================
CREATE TABLE IF NOT EXISTS itemfulfillment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    createdfrom_id INTEGER NOT NULL,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    shipdate TEXT,
    status_id TEXT,
    status_refname TEXT,
    shipmethod_id TEXT,
    shipmethod_refname TEXT,
    shipaddress TEXT,
    trackingnumbers TEXT,
    memo TEXT,
    
    FOREIGN KEY (createdfrom_id) REFERENCES salesorder(id),
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_itemfulfillment_createdfrom ON itemfulfillment(createdfrom_id);
CREATE INDEX IF NOT EXISTS idx_itemfulfillment_entity ON itemfulfillment(entity_id);

CREATE TABLE IF NOT EXISTS itemfulfillmentline (
    id INTEGER PRIMARY KEY,
    itemfulfillment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    orderline INTEGER,
    serialnumbers TEXT,
    location_id INTEGER,
    
    FOREIGN KEY (itemfulfillment_id) REFERENCES itemfulfillment(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(itemfulfillment_id, line)
);

-- ============================================================
-- ITEM RECEIPT
-- ============================================================
CREATE TABLE IF NOT EXISTS itemreceipt (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    createdfrom_id INTEGER NOT NULL,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    status_id TEXT,
    status_refname TEXT,
    memo TEXT,
    
    FOREIGN KEY (createdfrom_id) REFERENCES purchaseorder(id),
    FOREIGN KEY (entity_id) REFERENCES vendor(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE TABLE IF NOT EXISTS itemreceiptline (
    id INTEGER PRIMARY KEY,
    itemreceipt_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    item_id INTEGER,
    quantity REAL DEFAULT 0,
    orderline INTEGER,
    serialnumbers TEXT,
    location_id INTEGER,
    
    FOREIGN KEY (itemreceipt_id) REFERENCES itemreceipt(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES item(id),
    UNIQUE(itemreceipt_id, line)
);

-- ============================================================
-- CUSTOMER PAYMENT
-- ============================================================
CREATE TABLE IF NOT EXISTS customerpayment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    paymentmethod_id TEXT,
    paymentmethod_refname TEXT,
    account_id INTEGER,
    checknum TEXT,
    payment REAL DEFAULT 0,
    unapplied REAL DEFAULT 0,
    memo TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES customer(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_customerpayment_entity ON customerpayment(entity_id);

CREATE TABLE IF NOT EXISTS customerpaymentapply (
    id INTEGER PRIMARY KEY,
    customerpayment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    doc_id INTEGER NOT NULL,
    apply INTEGER DEFAULT 0,
    amount REAL DEFAULT 0,
    
    FOREIGN KEY (customerpayment_id) REFERENCES customerpayment(id) ON DELETE CASCADE,
    FOREIGN KEY (doc_id) REFERENCES invoice(id),
    UNIQUE(customerpayment_id, line)
);

-- ============================================================
-- VENDOR PAYMENT
-- ============================================================
CREATE TABLE IF NOT EXISTS vendorpayment (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    entity_id INTEGER NOT NULL,
    subsidiary_id INTEGER,
    trandate TEXT,
    paymentmethod_id TEXT,
    paymentmethod_refname TEXT,
    account_id INTEGER,
    checknum TEXT,
    payment REAL DEFAULT 0,
    unapplied REAL DEFAULT 0,
    memo TEXT,
    
    FOREIGN KEY (entity_id) REFERENCES vendor(id),
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_vendorpayment_entity ON vendorpayment(entity_id);

CREATE TABLE IF NOT EXISTS vendorpaymentapply (
    id INTEGER PRIMARY KEY,
    vendorpayment_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    doc_id INTEGER,
    apply INTEGER DEFAULT 0,
    amount REAL DEFAULT 0,
    
    FOREIGN KEY (vendorpayment_id) REFERENCES vendorpayment(id) ON DELETE CASCADE,
    UNIQUE(vendorpayment_id, line)
);

-- ============================================================
-- JOURNAL ENTRY
-- ============================================================
CREATE TABLE IF NOT EXISTS journalentry (
    id INTEGER PRIMARY KEY,
    tranid TEXT NOT NULL UNIQUE,
    subsidiary_id INTEGER,
    trandate TEXT,
    memo TEXT,
    approved INTEGER DEFAULT 1,
    reversaldate TEXT,
    reversaldefer INTEGER DEFAULT 0,
    
    FOREIGN KEY (subsidiary_id) REFERENCES subsidiary(id)
);

CREATE INDEX IF NOT EXISTS idx_journalentry_trandate ON journalentry(trandate);

CREATE TABLE IF NOT EXISTS journalentryline (
    id INTEGER PRIMARY KEY,
    journalentry_id INTEGER NOT NULL,
    line INTEGER NOT NULL,
    account_id INTEGER,
    account_refname TEXT,
    debit REAL DEFAULT 0,
    credit REAL DEFAULT 0,
    memo TEXT,
    entity_id INTEGER,
    entity_type TEXT,
    department_id INTEGER,
    class_id INTEGER,
    location_id INTEGER,
    
    FOREIGN KEY (journalentry_id) REFERENCES journalentry(id) ON DELETE CASCADE,
    UNIQUE(journalentry_id, line)
);

-- ============================================================
-- TRANSACTION VIEW
-- ============================================================
-- Unified view of all transaction types (mirrors NetSuite's transaction table)
-- Note: "transaction" is quoted because it's a reserved word in SQL
CREATE VIEW IF NOT EXISTS "transaction" AS
SELECT 
    id,
    'SalesOrd' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    status_id,
    status_refname,
    memo,
    total,
    NULL as duedate,
    NULL as createdfrom_id,
    NULL as amountremaining
FROM salesorder
UNION ALL
SELECT 
    id,
    'CustInvc' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    status_id,
    status_refname,
    memo,
    total,
    duedate,
    createdfrom_id,
    amountremaining
FROM invoice
UNION ALL
SELECT 
    id,
    'PurchOrd' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    status_id,
    status_refname,
    memo,
    total,
    NULL as duedate,
    NULL as createdfrom_id,
    NULL as amountremaining
FROM purchaseorder
UNION ALL
SELECT 
    id,
    'Opprtnty' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    status_id,
    status_refname,
    memo,
    projectedtotal as total,
    NULL as duedate,
    NULL as createdfrom_id,
    NULL as amountremaining
FROM opportunity
UNION ALL
SELECT 
    id,
    'ItemShip' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    status_id,
    status_refname,
    memo,
    NULL as total,
    NULL as duedate,
    createdfrom_id,
    NULL as amountremaining
FROM itemfulfillment
UNION ALL
SELECT 
    id,
    'ItemRcpt' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    status_id,
    status_refname,
    memo,
    NULL as total,
    NULL as duedate,
    createdfrom_id,
    NULL as amountremaining
FROM itemreceipt
UNION ALL
SELECT 
    id,
    'CustPymt' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    NULL as status_id,
    NULL as status_refname,
    memo,
    payment as total,
    NULL as duedate,
    NULL as createdfrom_id,
    unapplied as amountremaining
FROM customerpayment
UNION ALL
SELECT 
    id,
    'VendPymt' as type,
    tranid,
    entity_id,
    subsidiary_id,
    trandate,
    NULL as status_id,
    NULL as status_refname,
    memo,
    payment as total,
    NULL as duedate,
    NULL as createdfrom_id,
    unapplied as amountremaining
FROM vendorpayment
UNION ALL
SELECT 
    id,
    'Journal' as type,
    tranid,
    NULL as entity_id,
    subsidiary_id,
    trandate,
    NULL as status_id,
    NULL as status_refname,
    memo,
    NULL as total,
    NULL as duedate,
    NULL as createdfrom_id,
    NULL as amountremaining
FROM journalentry;

