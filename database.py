# Database connection module

import os
import mysql.connector


def get_db_connection():

    # Read database credentials from environment variables.
    connection = mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        connection_timeout=10
    )

    # Return the database connection.
    return connection