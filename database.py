
import psycopg
from psycopg.rows import dict_row
import streamlit as st
import hashlib
import secrets
import hmac


# ==================================
# POSTGRESQL CONNECTION
# ==================================

def get_connection():
    try:
        config = st.secrets["postgresql"]

        return psycopg.connect(
            host=config["host"],
            user=config["user"],
            password=config["password"],
            dbname=config["dbname"],
            port=int(config.get("port", 5432)),
            sslmode=config.get("sslmode", "require"),
            connect_timeout=int(config.get("connect_timeout", 10))
        )

    except KeyError as missing:
        st.error(f"Missing PostgreSQL setting: {missing}")
        return None

    except psycopg.Error as error:
        st.error(f"PostgreSQL connection failed: {error}")
        return None


# ==================================
# PASSWORD HASHING
# ==================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        310000
    )

    return salt, password_hash.hex()


def verify_password(password, salt, stored_hash):

    _, new_hash = hash_password(password, salt)

    return hmac.compare_digest(new_hash, stored_hash)


# ==================================
# ADMIN EMAILS
# ==================================

def get_admin_emails():

    try:
        emails = st.secrets["admin"]["emails"]

        return [
            str(email).strip().lower()
            for email in emails
            if str(email).strip()
        ]

    except Exception:
        return []


# ==================================
# DATABASE INITIALIZATION
# ==================================

def initialize_database():

    connection = get_connection()

    if connection is None:
        return False

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                ALTER TABLE users
                ADD COLUMN IF NOT EXISTS role
                VARCHAR(10) NOT NULL DEFAULT 'user'
            """)

            cursor.execute("""
                ALTER TABLE users
                ADD COLUMN IF NOT EXISTS is_active
                BOOLEAN NOT NULL DEFAULT TRUE
            """)

            cursor.execute("""
                ALTER TABLE users
                ADD COLUMN IF NOT EXISTS last_login
                TIMESTAMP NULL
            """)

            for admin_email in get_admin_emails():

                cursor.execute("""
                    UPDATE users
                    SET role = 'admin'
                    WHERE LOWER(email) = %s
                """, (admin_email,))

        connection.commit()
        return True

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Database initialization failed: {error}")
        return False

    finally:
        connection.close()


# ==================================
# REGISTER USER
# ==================================

def register_user(full_name, email, password):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed.", None

    try:
        salt, password_hash = hash_password(password)

        clean_email = email.strip().lower()

        role = (
            "admin"
            if clean_email in get_admin_emails()
            else "user"
        )

        with connection.cursor() as cursor:

            cursor.execute("""
                INSERT INTO users
                (full_name, email, password_hash,
                 password_salt, role)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING user_id
            """, (
                full_name.strip(),
                clean_email,
                password_hash,
                salt,
                role
            ))

            user_id = cursor.fetchone()[0]

        connection.commit()

        return True, "Registration successful!", user_id

    except psycopg.IntegrityError:
        connection.rollback()
        return False, "Email already registered.", None

    except psycopg.Error as error:
        connection.rollback()
        return False, f"Registration failed: {error}", None

    finally:
        connection.close()


# ==================================
# LOGIN USER
# ==================================

def authenticate_user(email, password):

    connection = get_connection()

    if connection is None:
        return None

    try:
        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT user_id, full_name, email,
                       password_hash, password_salt,
                       role, is_active
                FROM users
                WHERE email = %s
            """, (email.strip().lower(),))

            user = cursor.fetchone()

            if not user:
                return None

            if verify_password(
                password,
                user["password_salt"],
                user["password_hash"]
            ):

                if not user["is_active"]:
                    return {"disabled": True}

                cursor.execute("""
                    UPDATE users
                    SET last_login = CURRENT_TIMESTAMP
                    WHERE user_id = %s
                """, (user["user_id"],))

                connection.commit()

                return {
                    "user_id": user["user_id"],
                    "full_name": user["full_name"],
                    "email": user["email"],
                    "role": user["role"]
                }

            return None

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Login error: {error}")
        return None

    finally:
        connection.close()


# ==================================
# CREATE NEW CHAT
# ==================================

def create_chat(user_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                INSERT INTO chat_sessions
                (user_id, chat_title)
                VALUES (%s, %s)
                RETURNING chat_id
            """, (user_id, "New Chat"))

            chat_id = cursor.fetchone()[0]

        connection.commit()
        return chat_id

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Chat creation failed: {error}")
        return None

    finally:
        connection.close()


# ==================================
# SAVE CHAT MESSAGE
# ==================================

def save_message(chat_id, role, message_text, user_id=None):

    if role not in ("user", "assistant"):
        return False

    connection = get_connection()

    if connection is None:
        return False

    try:
        with connection.cursor() as cursor:

            if user_id is not None:

                cursor.execute("""
                    SELECT chat_id
                    FROM chat_sessions
                    WHERE chat_id = %s AND user_id = %s
                """, (chat_id, user_id))

                if not cursor.fetchone():
                    return False

            cursor.execute("""
                INSERT INTO chat_messages
                (chat_id, role, message_text)
                VALUES (%s, %s, %s)
            """, (chat_id, role, message_text))

            cursor.execute("""
                UPDATE chat_sessions
                SET
                    chat_title = CASE
                        WHEN chat_title = 'New Chat'
                        AND %s = 'user'
                        THEN %s
                        ELSE chat_title
                    END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE chat_id = %s
            """, (role, message_text[:100], chat_id))

        connection.commit()
        return True

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Message save failed: {error}")
        return False

    finally:
        connection.close()


# ==================================
# GET USER CHAT HISTORY
# ==================================

def get_user_chats(user_id, search_text=""):

    connection = get_connection()

    if connection is None:
        return []

    try:
        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT chat_id, chat_title,
                       created_at, updated_at
                FROM chat_sessions
                WHERE user_id = %s
                AND chat_title ILIKE %s
                ORDER BY updated_at DESC
            """, (user_id, f"%{search_text.strip()}%"))

            return cursor.fetchall()

    except psycopg.Error as error:
        st.error(f"Chat history error: {error}")
        return []

    finally:
        connection.close()


# ==================================
# GET MESSAGES OF A CHAT
# ==================================

def get_chat_messages(chat_id, user_id):

    connection = get_connection()

    if connection is None:
        return []

    try:
        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT m.role, m.message_text, m.created_at
                FROM chat_messages m
                INNER JOIN chat_sessions c
                    ON m.chat_id = c.chat_id
                WHERE m.chat_id = %s
                AND c.user_id = %s
                ORDER BY m.message_id ASC
            """, (chat_id, user_id))

            return cursor.fetchall()

    except psycopg.Error as error:
        st.error(f"Messages loading failed: {error}")
        return []

    finally:
        connection.close()


# ==================================
# RENAME CHAT
# ==================================

def rename_chat(chat_id, user_id, new_title):

    connection = get_connection()

    if connection is None:
        return False

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                UPDATE chat_sessions
                SET chat_title = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE chat_id = %s AND user_id = %s
            """, (new_title.strip()[:255], chat_id, user_id))

            updated = cursor.rowcount > 0

        connection.commit()
        return updated

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Chat rename failed: {error}")
        return False

    finally:
        connection.close()


# ==================================
# DELETE CHAT
# ==================================

def delete_chat(chat_id, user_id):

    connection = get_connection()

    if connection is None:
        return False

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                DELETE FROM chat_sessions
                WHERE chat_id = %s AND user_id = %s
            """, (chat_id, user_id))

            deleted = cursor.rowcount > 0

        connection.commit()
        return deleted

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Chat deletion failed: {error}")
        return False

    finally:
        connection.close()


# ==================================
# ADMIN QUERY HELPERS
# ==================================

def _admin_query(sql, params=(), one=False):

    connection = get_connection()

    if connection is None:
        return None if one else []

    try:
        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute(sql, params)

            return (
                cursor.fetchone()
                if one
                else cursor.fetchall()
            )

    except psycopg.Error as error:
        st.error(f"Admin query failed: {error}")
        return None if one else []

    finally:
        connection.close()


def _admin_execute(sql, params=()):

    connection = get_connection()

    if connection is None:
        return 0

    try:
        with connection.cursor() as cursor:

            cursor.execute(sql, params)
            affected = cursor.rowcount

        connection.commit()
        return affected

    except psycopg.Error as error:
        connection.rollback()
        st.error(f"Admin action failed: {error}")
        return 0

    finally:
        connection.close()


# ==================================
# ADMIN DASHBOARD STATS
# ==================================

def get_admin_stats():

    row = _admin_query("""
        SELECT
            (SELECT COUNT(*) FROM users) AS total_users,

            (SELECT COUNT(*) FROM users
             WHERE is_active = TRUE) AS active_users,

            (SELECT COUNT(*) FROM users
             WHERE role = 'admin') AS admins,

            (SELECT COUNT(*) FROM users
             WHERE created_at >=
             CURRENT_TIMESTAMP - INTERVAL '7 days'
            ) AS new_users_7d,

            (SELECT COUNT(*) FROM chat_sessions)
            AS total_chats,

            (SELECT COUNT(*) FROM chat_messages)
            AS total_messages,

            (SELECT COUNT(*) FROM chat_messages
             WHERE created_at >=
             CURRENT_TIMESTAMP - INTERVAL '1 day'
            ) AS messages_24h

    """, one=True)

    return row or {}


# ==================================
# ADMIN DAILY ACTIVITY
# ==================================

def get_daily_activity(days=14):

    messages = _admin_query("""
        SELECT DATE(created_at) AS day,
               COUNT(*) AS messages
        FROM chat_messages
        WHERE created_at >=
              CURRENT_DATE - (%s * INTERVAL '1 day')
        GROUP BY DATE(created_at)
        ORDER BY day
    """, (int(days) - 1,))

    signups = _admin_query("""
        SELECT DATE(created_at) AS day,
               COUNT(*) AS signups
        FROM users
        WHERE created_at >=
              CURRENT_DATE - (%s * INTERVAL '1 day')
        GROUP BY DATE(created_at)
        ORDER BY day
    """, (int(days) - 1,))

    return messages, signups


# ==================================
# ADMIN TOP USERS
# ==================================

def get_top_users(limit=5):

    return _admin_query("""
        SELECT
            u.full_name,
            u.email,
            COUNT(m.message_id) AS messages
        FROM users u
        JOIN chat_sessions c
            ON c.user_id = u.user_id
        JOIN chat_messages m
            ON m.chat_id = c.chat_id
        WHERE m.role = 'user'
        GROUP BY u.user_id, u.full_name, u.email
        ORDER BY messages DESC
        LIMIT %s
    """, (int(limit),))


# ==================================
# ADMIN USER MANAGEMENT
# ==================================

def admin_list_users(search_text=""):

    search = f"%{search_text.strip()}%"

    return _admin_query("""
        SELECT
            u.user_id,
            u.full_name,
            u.email,
            u.role,
            u.is_active,
            u.created_at,
            u.last_login,

            (SELECT COUNT(*)
             FROM chat_sessions c
             WHERE c.user_id = u.user_id) AS chats,

            (SELECT COUNT(*)
             FROM chat_messages m
             JOIN chat_sessions c2
                 ON c2.chat_id = m.chat_id
             WHERE c2.user_id = u.user_id) AS messages

        FROM users u
        WHERE u.full_name ILIKE %s
           OR u.email ILIKE %s
        ORDER BY u.created_at DESC
    """, (search, search))


def admin_count_admins():

    row = _admin_query("""
        SELECT COUNT(*) AS n
        FROM users
        WHERE role = 'admin'
        AND is_active = TRUE
    """, one=True)

    return (row or {}).get("n", 0)


def admin_set_role(user_id, role):

    if role not in ("user", "admin"):
        return False

    return _admin_execute("""
        UPDATE users
        SET role = %s
        WHERE user_id = %s
    """, (role, user_id)) > 0


def admin_set_active(user_id, active):

    return _admin_execute("""
        UPDATE users
        SET is_active = %s
        WHERE user_id = %s
    """, (bool(active), user_id)) > 0


def admin_reset_password(user_id, new_password):

    salt, password_hash = hash_password(new_password)

    return _admin_execute("""
        UPDATE users
        SET password_hash = %s,
            password_salt = %s
        WHERE user_id = %s
    """, (password_hash, salt, user_id)) > 0


def admin_delete_user(user_id):

    return _admin_execute("""
        DELETE FROM users
        WHERE user_id = %s
    """, (user_id,)) > 0


# ==================================
# ADMIN CHAT BROWSER
# ==================================

def admin_list_chats(user_id=None, search_text=""):

    sql = """
        SELECT
            c.chat_id,
            c.chat_title,
            c.created_at,
            c.updated_at,
            u.full_name,
            u.email,

            (SELECT COUNT(*)
             FROM chat_messages m
             WHERE m.chat_id = c.chat_id) AS messages

        FROM chat_sessions c
        JOIN users u
            ON u.user_id = c.user_id
        WHERE c.chat_title ILIKE %s
    """

    params = [f"%{search_text.strip()}%"]

    if user_id:
        sql += " AND c.user_id = %s"
        params.append(user_id)

    sql += " ORDER BY c.updated_at DESC LIMIT 200"

    return _admin_query(sql, tuple(params))


def admin_get_chat_messages(chat_id):

    return _admin_query("""
        SELECT role, message_text, created_at
        FROM chat_messages
        WHERE chat_id = %s
        ORDER BY message_id ASC
    """, (chat_id,))


def admin_delete_chat(chat_id):

    return _admin_execute("""
        DELETE FROM chat_sessions
        WHERE chat_id = %s
    """, (chat_id,)) > 0
