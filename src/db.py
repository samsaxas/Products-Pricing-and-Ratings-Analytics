"""
Small helper module shared by load_mysql.py and export_powerbi.py.

  - get_connection(): connects to MySQL using the values in your .env file
  - read_sql_statements(): splits a .sql file into separate statements
"""

import os
import re
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Read DB_HOST, DB_USER, ... from the .env file in the project root
load_dotenv(PROJECT_ROOT / ".env")


def get_settings():
    """Read the database settings from environment variables (.env)."""
    settings = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME", "books_analytics"),
    }
    if not settings["user"] or settings["password"] is None:
        raise SystemExit(
            "Database settings missing. Copy .env.example to .env "
            "and fill in DB_USER and DB_PASSWORD."
        )
    return settings


def get_connection(create_database=False):
    """Open a MySQL connection.

    If create_database=True, the database is created first when it does not exist
    (used by the load script on the very first run).
    """
    s = get_settings()
    try:
        if create_database:
            # Connect without choosing a database, create it, then reconnect
            server = mysql.connector.connect(
                host=s["host"], port=s["port"], user=s["user"], password=s["password"]
            )
            cursor = server.cursor()
            # Backticks protect the name; the name comes from YOUR .env file
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{s['database']}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.close()
            server.close()

        return mysql.connector.connect(**s)
    except mysql.connector.Error as error:
        raise SystemExit(
            f"Could not connect to MySQL at {s['host']}:{s['port']} as {s['user']}.\n"
            f"Check that MySQL is running and your .env values are right.\nDetails: {error}"
        )


def read_sql_statements(sql_path):
    """Split a .sql file into a list of statements.

    Lines that start with '--' are comments and are removed first,
    then the text is split on ';'. Empty pieces are skipped.
    """
    text = Path(sql_path).read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if not line.strip().startswith("--")]
    # Remove comments written at the end of a line, e.g. "price DECIMAL -- in GBP"
    lines = [re.sub(r"\s--\s.*$", "", line) for line in lines]
    statements = "\n".join(lines).split(";")
    return [s.strip() for s in statements if s.strip()]
