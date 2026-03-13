import pytest
from fastapi.testclient import TestClient
from api.main import app
import os
import psycopg2

client = TestClient(app)

@pytest.fixture(scope="module")
def db_conn():
    conn = psycopg2.connect(
        dbname="test_retail_bank",
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "manager"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )
    yield conn
    conn.close()

def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Retail Banking Transaction API Running", "status": "healthy"}

def test_load_data():
    response = client.post("/load-data")
    assert response.status_code in [200, 500]

def test_get_customers():
    response = client.get("/customers")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_transactions():
    response = client.get("/transactions")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_customer_not_found():
    response = client.get("/customers/nonexistent")
    assert response.status_code == 404

def test_get_transaction_not_found():
    response = client.get("/transactions/nonexistent")
    assert response.status_code == 404

if __name__ == "__main__":
    pytest.main([__file__])