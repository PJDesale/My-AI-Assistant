
import mysql.connector
import psycopg

from migration_config import MYSQL_CONFIG, POSTGRES_CONFIG


def migrate_data():

    mysql_conn = None
    pg_conn = None

    try:
        # Connect to MySQL
        print("Connecting to MySQL...")
        mysql_conn = mysql.connector.connect(**MYSQL_CONFIG)

        # Connect to PostgreSQL
        print("Connecting to PostgreSQL...")
        pg_conn = psycopg.connect(**POSTGRES_CONFIG)

        # Table configuration
        tables = {
            "users": {
                "columns": """
                    user_id, full_name, email, password_hash,
                    password_salt, created_at, role, is_active,
                    last_login
                """,
                "insert": """
                    INSERT INTO users (
                        user_id, full_name, email, password_hash,
                        password_salt, created_at, role, is_active,
                        last_login
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                "id": "user_id"
            },

            "chat_sessions": {
                "columns": """
                    chat_id, user_id, chat_title,
                    created_at, updated_at
                """,
                "insert": """
                    INSERT INTO chat_sessions (
                        chat_id, user_id, chat_title,
                        created_at, updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """,
                "id": "chat_id"
            },

            "chat_messages": {
                "columns": """
                    message_id, chat_id, role,
                    message_text, created_at
                """,
                "insert": """
                    INSERT INTO chat_messages (
                        message_id, chat_id, role,
                        message_text, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """,
                "id": "message_id"
            }
        }

        with pg_conn.cursor() as pg_cursor:

            for table, config in tables.items():

                print(f"\nMigrating {table}...")

                # Read data from MySQL
                mysql_cursor = mysql_conn.cursor()

                mysql_cursor.execute(
                    f"SELECT {config['columns']} FROM {table}"
                )

                rows = mysql_cursor.fetchall()
                mysql_cursor.close()

                # Convert MySQL 0/1 to PostgreSQL Boolean
                if table == "users":
                    rows = [
                        (
                            *row[:7],
                            bool(row[7]),
                            row[8]
                        )
                        for row in rows
                    ]

                # Insert into PostgreSQL
                if rows:
                    pg_cursor.executemany(
                        config["insert"],
                        rows
                    )

                print(
                    f"{table}: {len(rows)} records copied"
                )

            # Update identity sequences
            for table, config in tables.items():

                column = config["id"]

                pg_cursor.execute(
                    f"""
                    SELECT setval(
                        pg_get_serial_sequence(
                            '{table}', '{column}'
                        ),
                        COALESCE(
                            (SELECT MAX({column}) FROM {table}),
                            1
                        ),
                        EXISTS (
                            SELECT 1 FROM {table}
                        )
                    )
                    """
                )

        # Commit migration
        pg_conn.commit()

        print("\n================================")
        print("MIGRATION COMPLETED SUCCESSFULLY")
        print("================================")

        # Verify PostgreSQL record counts
        with pg_conn.cursor() as pg_cursor:

            for table in tables:
                pg_cursor.execute(
                    f"SELECT COUNT(*) FROM {table}"
                )

                count = pg_cursor.fetchone()[0]

                print(f"{table}: {count} records")

    except Exception as error:

        if pg_conn:
            pg_conn.rollback()

        print("\nMIGRATION FAILED!")
        print("Error:", error)

    finally:

        if mysql_conn:
            mysql_conn.close()

        if pg_conn:
            pg_conn.close()

        print("\nDatabase connections closed.")


if __name__ == "__main__":
    migrate_data()
