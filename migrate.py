
from sqlalchemy import inspect

from database import engine

# Check existing order table columns
inspector = inspect(engine)

columns = [
    column["name"]
    for column in inspector.get_columns("orders")
]

# Add idempotency_key only if it does not already exist
with engine.begin() as connection:

    if "idempotency_key" not in columns:
        connection.exec_driver_sql(
            "ALTER TABLE orders ADD COLUMN idempotency_key VARCHAR"
        )
        print("Idempotency column added successfully.")
    else:
        print("Idempotency column already exists.")

    # Prevent duplicate keys for the same customer
    connection.exec_driver_sql("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        uq_customer_idempotency
        ON orders (customer_id, idempotency_key)
    """)

    print("Unique idempotency index is ready.")
