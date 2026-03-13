from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
import psycopg2
import psycopg2.extras
import json
import os
import logging
from typing import List, Optional
from datetime import date

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Retail Banking Transaction API")

# Database connection function
def get_db_connection():
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("DB_NAME", "retail_bank"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "manager"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432")
        )
        return conn
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise HTTPException(status_code=500, detail="Database connection failed")

# Pydantic Models
class Customer(BaseModel):
    customer_id: str
    account_holder_name: str
    mobile_number: str
    email_id: str
    pan_number: str
    customer_segment: str

class Account(BaseModel):
    account_number: str
    customer_id: str
    account_type: str
    branch_code: str
    account_status: str

class Merchant(BaseModel):
    merchant_id: str
    merchant_name: str
    location: str

class Transaction(BaseModel):
    transaction_id: str
    account_number: str
    merchant_id: str
    transaction_date: date
    transaction_type: str
    category: str
    amount: float
    status: str

class LoadDataResponse(BaseModel):
    message: str
    records_loaded: int

# Database operations
def create_tables(conn):
    cur = conn.cursor()
    with open("database/schema.sql", "r") as f:
        sql = f.read()
    cur.execute(sql)
    conn.commit()
    cur.close()

def insert_customer(cur, customer_data):
    cur.execute(
        """
        INSERT INTO customers
        (customer_id, account_holder_name, mobile_number, email_id, pan_number, customer_segment)
        VALUES (%s,%s,%s,%s,%s,%s)
        ON CONFLICT (customer_id) DO NOTHING
        """,
        (
            customer_data["customer_id"],
            customer_data["account_holder_name"],
            customer_data["mobile_number"],
            customer_data["email_id"],
            customer_data["pan_number"],
            customer_data["customer_segment"]
        )
    )

def insert_account(cur, account_data):
    cur.execute(
        """
        INSERT INTO accounts
        (account_number, customer_id, account_type, branch_code, account_status)
        VALUES (%s,%s,%s,%s,%s)
        ON CONFLICT (account_number) DO NOTHING
        """,
        (
            account_data["account_number"],
            account_data["customer_id"],
            account_data["account_type"],
            account_data["branch_code"],
            account_data["account_status"]
        )
    )

def insert_merchant(cur, merchant_data):
    cur.execute(
        """
        INSERT INTO merchants
        (merchant_id, merchant_name, location)
        VALUES (%s,%s,%s)
        ON CONFLICT (merchant_id) DO NOTHING
        """,
        (
            merchant_data["merchant_id"],
            merchant_data["merchant_name"],
            merchant_data["location"]
        )
    )

def insert_transaction(cur, transaction_data):
    cur.execute(
        """
        INSERT INTO transactions
        (transaction_id, account_number, merchant_id,
         transaction_date, transaction_type, category,
         amount, status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (transaction_id) DO NOTHING
        """,
        (
            transaction_data["transaction_identification"]["transaction_id"],
            transaction_data["account_information"]["account_number"],
            transaction_data["channel_information"]["merchant_id"],
            transaction_data["transaction_details"]["transaction_date"],
            transaction_data["transaction_details"]["transaction_type"],
            transaction_data["transaction_details"]["transaction_category"],
            transaction_data["amount_and_currency"]["transaction_amount"],
            transaction_data["transaction_status"]["status"]
        )
    )

# API Endpoints
@app.get("/")
def home():
    return {"message": "Retail Banking Transaction API Running", "status": "healthy"}

@app.post("/load-data", response_model=LoadDataResponse)
def load_data(conn=Depends(get_db_connection)):
    try:
        cur = conn.cursor()
        create_tables(conn)  # Ensure tables exist

        files = [
            "data/retail_banking_transactions_1.json.json",
            "data/retail_banking_transactions_2.json",
            "data/retail_banking_transactions_3.json"
        ]

        total_records = 0

        for file_path in files:
            if not os.path.exists(file_path):
                logger.warning(f"File not found: {file_path}")
                continue

            with open(file_path, "r") as f:
                data = json.load(f)

            transactions = data.get("transactions", [])
            for t in transactions:
                try:
                    insert_customer(cur, t["account_information"])
                    insert_account(cur, t["account_information"])
                    insert_merchant(cur, t["channel_information"])
                    insert_transaction(cur, t)
                    total_records += 1
                except KeyError as e:
                    logger.error(f"Missing key in transaction data: {e}")
                    continue

        conn.commit()
        cur.close()
        return LoadDataResponse(message="Data loaded successfully", records_loaded=total_records)

    except Exception as e:
        conn.rollback()
        logger.error(f"Error loading data: {e}")
        raise HTTPException(status_code=500, detail="Failed to load data")

@app.get("/customers", response_model=List[Customer])
def get_customers(limit: int = 100, offset: int = 0, conn=Depends(get_db_connection)):
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM customers LIMIT %s OFFSET %s", (limit, offset))
        customers = cur.fetchall()
        cur.close()
        return [Customer(**dict(c)) for c in customers]
    except Exception as e:
        logger.error(f"Error retrieving customers: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve customers")

@app.get("/transactions", response_model=List[Transaction])
def get_transactions(limit: int = 100, offset: int = 0, conn=Depends(get_db_connection)):
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM transactions LIMIT %s OFFSET %s", (limit, offset))
        transactions = cur.fetchall()
        cur.close()
        return [Transaction(**dict(t)) for t in transactions]
    except Exception as e:

        logger.error(f"Error retrieving transactions: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve transactions")

@app.get("/customers/{customer_id}", response_model=Customer)
def get_customer(customer_id: str, conn=Depends(get_db_connection)):
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM customers WHERE customer_id = %s", (customer_id,))
        customer = cur.fetchone()
        cur.close()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        return Customer(**dict(customer))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving customer: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve customer")

@app.get("/transactions/{transaction_id}", response_model=Transaction)
def get_transaction(transaction_id: str, conn=Depends(get_db_connection)):
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM transactions WHERE transaction_id = %s", (transaction_id,))
        transaction = cur.fetchone()
        cur.close()
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")
        return Transaction(**dict(transaction))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving transaction: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve transaction")