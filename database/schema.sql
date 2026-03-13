CREATE TABLE customers (
    customer_id VARCHAR PRIMARY KEY,
    account_holder_name TEXT,
    mobile_number TEXT,
    email_id TEXT,
    pan_number TEXT,
    customer_segment TEXT
);

CREATE TABLE accounts (
    account_number VARCHAR PRIMARY KEY,
    customer_id VARCHAR REFERENCES customers(customer_id),
    account_type TEXT,
    branch_code TEXT,
    account_status TEXT
);

CREATE TABLE merchants (
    merchant_id VARCHAR PRIMARY KEY,
    merchant_name TEXT,
    location TEXT
);

CREATE TABLE transactions (
    transaction_id VARCHAR PRIMARY KEY,
    account_number VARCHAR REFERENCES accounts(account_number),
    merchant_id VARCHAR REFERENCES merchants(merchant_id),
    transaction_date DATE,
    transaction_type TEXT,
    category TEXT,
    amount NUMERIC,
    status TEXT
);