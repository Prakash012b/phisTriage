# Test the database connection and table creation.

from database import get_db_connection

connection = None
cursor = None

try:
    # Connect to the MySQL database.
    connection = get_db_connection()

    print("Database connection successful.")

    cursor = connection.cursor()

    # Display the connected database.
    cursor.execute("SELECT DATABASE()")
    database_name = cursor.fetchone()[0]

    print("Connected database:", database_name)

    # Retrieve all existing tables.
    cursor.execute("SHOW TABLES")

    tables = [table[0] for table in cursor.fetchall()]

    print("\nDatabase tables:")

    for table in tables:
        print("-", table)

    # Verify that both required tables exist.
    assert "users" in tables, "Users table missing"
    assert "scan_history" in tables, "Scan history table missing"

    print("\nDatabase test: PASS")

finally:
    # Close resources after testing.
    if cursor is not None:
        cursor.close()

    if connection is not None:
        connection.close()