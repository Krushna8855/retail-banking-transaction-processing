import psycopg2

conn = psycopg2.connect(
    dbname="postgres",
    user="postgres",
    password="manager",
    host="localhost",
    port="5432"
)
conn.autocommit = True
cur = conn.cursor()
try:
    cur.execute("CREATE DATABASE retail_bank")
    print("Database created")
except psycopg2.errors.DuplicateDatabase:
    print("Database already exists")
cur.close()
conn.close()