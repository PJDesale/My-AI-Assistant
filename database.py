
import mysql.connector
import streamlit as st
import hashlib
import secrets
import hmac


# ==================================
# MYSQL CONNECTION
# ==================================

def get_connection():
    try:
        config = st.secrets["mysql"]

        options = {
            "host": config["host"],
            "user": config["user"],
            "password": config["password"],
            "database": config["database"],
            "port": int(config.get("port", 3306)),
            # Fail fast instead of hanging when a cloud database is unreachable
            "connection_timeout": int(config.get("connect_timeout", 10)),
        }

        # Optional settings for hosted MySQL (Aiven, TiDB Cloud, Railway...)
        # Local development needs none of these.
        ssl_ca = config.get("ssl_ca")

        if ssl_ca:
            options["ssl_ca"] = ssl_ca

        if config.get("ssl_disabled", False):
            options["ssl_disabled"] = True

        return mysql.connector.connect(**options)

    except KeyError as missing:
        st.error(f"Missing MySQL setting in secrets: {missing}")
        return None

    except mysql.connector.Error as error:
        st.error(f"MySQL connection failed: {error}")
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
# ADMIN BOOTSTRAP (secrets.toml)
# ==================================

def get_admin_emails():
    """Emails listed under [admin] emails in secrets are always admins."""
    try:
        emails = st.secrets["admin"]["emails"]
        return [str(e).strip().lower() for e in emails if str(e).strip()]
    except Exception:
        return []


# ==================================
# DATABASE INITIALIZATION
# ==================================

def initialize_database():

    connection = get_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(100) NOT NULL,
                email VARCHAR(150) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                password_salt VARCHAR(64) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                chat_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                chat_title VARCHAR(255) DEFAULT 'New Chat',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                message_id INT AUTO_INCREMENT PRIMARY KEY,
                chat_id INT NOT NULL,
                role ENUM('user', 'assistant') NOT NULL,
                message_text LONGTEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id)
                    REFERENCES chat_sessions(chat_id)
                    ON DELETE CASCADE
            )
        """)

        # Admin-panel columns (safe to run on an existing database)
        for column, definition in (
            ("role", "VARCHAR(10) NOT NULL DEFAULT 'user'"),
            ("is_active", "TINYINT(1) NOT NULL DEFAULT 1"),
            ("last_login", "TIMESTAMP NULL DEFAULT NULL"),
        ):
            try:
                cursor.execute(
                    f"ALTER TABLE users ADD COLUMN {column} {definition}"
                )
            except mysql.connector.Error as alter_error:
                # 1060 = duplicate column name (already migrated)
                if alter_error.errno != 1060:
                    raise

        # Promote emails listed in secrets [admin] emails = [...]
        for admin_email in get_admin_emails():
            cursor.execute(
                "UPDATE users SET role = 'admin' WHERE email = %s",
                (admin_email,)
            )

        connection.commit()
        return True

    except mysql.connector.Error as error:
        st.error(f"Database initialization failed: {error}")
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# REGISTER USER
# ==================================

def register_user(full_name, email, password):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed.", None

    cursor = None

    try:
        cursor = connection.cursor()

        salt, password_hash = hash_password(password)

        clean_email = email.strip().lower()
        role = "admin" if clean_email in get_admin_emails() else "user"

        cursor.execute("""
            INSERT INTO users
            (full_name, email, password_hash, password_salt, role)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            full_name.strip(),
            clean_email,
            password_hash,
            salt,
            role
        ))

        connection.commit()

        return True, "Registration successful!", cursor.lastrowid

    except mysql.connector.IntegrityError:
        return False, "Email already registered.", None

    except mysql.connector.Error as error:
        return False, f"Registration failed: {error}", None

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# LOGIN USER
# ==================================

def authenticate_user(email, password):

    connection = get_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT user_id, full_name, email,
                   password_hash, password_salt, role, is_active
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

            cursor.execute(
                "UPDATE users SET last_login = CURRENT_TIMESTAMP "
                "WHERE user_id = %s",
                (user["user_id"],)
            )
            connection.commit()

            return {
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role": user["role"]
            }

        return None

    except mysql.connector.Error as error:
        st.error(f"Login error: {error}")
        return None

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# CREATE NEW CHAT
# ==================================

def create_chat(user_id):

    connection = get_connection()

    if connection is None:
        return None

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO chat_sessions (user_id, chat_title)
            VALUES (%s, %s)
        """, (user_id, "New Chat"))

        connection.commit()
        return cursor.lastrowid

    except mysql.connector.Error as error:
        st.error(f"Chat creation failed: {error}")
        return None

    finally:
        if cursor:
            cursor.close()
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

    cursor = None

    try:
        cursor = connection.cursor()

        # Verify chat ownership when user_id is supplied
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

        if role == "user":
            cursor.execute("""
                UPDATE chat_sessions
                SET chat_title = CASE
                    WHEN chat_title = 'New Chat'
                    THEN %s
                    ELSE chat_title
                END,
                updated_at = CURRENT_TIMESTAMP
                WHERE chat_id = %s
            """, (message_text[:100], chat_id))

        else:
            cursor.execute("""
                UPDATE chat_sessions
                SET updated_at = CURRENT_TIMESTAMP
                WHERE chat_id = %s
            """, (chat_id,))

        connection.commit()
        return True

    except mysql.connector.Error as error:
        st.error(f"Message save failed: {error}")
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# GET USER CHAT HISTORY
# ==================================

def get_user_chats(user_id, search_text=""):

    connection = get_connection()

    if connection is None:
        return []

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        search_text = search_text.strip()

        cursor.execute("""
            SELECT chat_id, chat_title, created_at, updated_at
            FROM chat_sessions
            WHERE user_id = %s
            AND chat_title LIKE %s
            ORDER BY updated_at DESC
        """, (user_id, f"%{search_text}%"))

        return cursor.fetchall()

    except mysql.connector.Error as error:
        st.error(f"Chat history error: {error}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# GET MESSAGES OF A CHAT
# ==================================

def get_chat_messages(chat_id, user_id):

    connection = get_connection()

    if connection is None:
        return []

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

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

    except mysql.connector.Error as error:
        st.error(f"Messages loading failed: {error}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# RENAME CHAT
# ==================================

def rename_chat(chat_id, user_id, new_title):

    connection = get_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE chat_sessions
            SET chat_title = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE chat_id = %s AND user_id = %s
        """, (new_title.strip()[:255], chat_id, user_id))

        connection.commit()
        return cursor.rowcount > 0

    except mysql.connector.Error as error:
        st.error(f"Chat rename failed: {error}")
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# DELETE CHAT
# ==================================

def delete_chat(chat_id, user_id):

    connection = get_connection()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM chat_sessions
            WHERE chat_id = %s AND user_id = %s
        """, (chat_id, user_id))

        connection.commit()
        return cursor.rowcount > 0

    except mysql.connector.Error as error:
        st.error(f"Chat deletion failed: {error}")
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# ADMIN: HELPERS
# ==================================

def _admin_query(sql, params=(), one=False):
    connection = get_connection()

    if connection is None:
        return None if one else []

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchone() if one else cursor.fetchall()

    except mysql.connector.Error as error:
        st.error(f"Admin query failed: {error}")
        return None if one else []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def _admin_execute(sql, params=()):
    connection = get_connection()

    if connection is None:
        return 0

    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute(sql, params)
        connection.commit()
        return cursor.rowcount

    except mysql.connector.Error as error:
        st.error(f"Admin action failed: {error}")
        return 0

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================
# ADMIN: DASHBOARD STATS
# ==================================

def get_admin_stats():
    row = _admin_query("""
        SELECT
          (SELECT COUNT(*) FROM users) AS total_users,
          (SELECT COUNT(*) FROM users WHERE is_active = 1) AS active_users,
          (SELECT COUNT(*) FROM users WHERE role = 'admin') AS admins,
          (SELECT COUNT(*) FROM users
             WHERE created_at >= NOW() - INTERVAL 7 DAY) AS new_users_7d,
          (SELECT COUNT(*) FROM chat_sessions) AS total_chats,
          (SELECT COUNT(*) FROM chat_messages) AS total_messages,
          (SELECT COUNT(*) FROM chat_messages
             WHERE created_at >= NOW() - INTERVAL 1 DAY) AS messages_24h
    """, one=True)

    return row or {}


def get_daily_activity(days=14):
    """Messages and new signups per day for the last N days."""
    messages = _admin_query("""
        SELECT DATE(created_at) AS day, COUNT(*) AS messages
        FROM chat_messages
        WHERE created_at >= CURDATE() - INTERVAL %s DAY
        GROUP BY DATE(created_at)
    """, (int(days) - 1,))

    signups = _admin_query("""
        SELECT DATE(created_at) AS day, COUNT(*) AS signups
        FROM users
        WHERE created_at >= CURDATE() - INTERVAL %s DAY
        GROUP BY DATE(created_at)
    """, (int(days) - 1,))

    return messages, signups


def get_top_users(limit=5):
    return _admin_query("""
        SELECT u.full_name, u.email, COUNT(m.message_id) AS messages
        FROM users u
        JOIN chat_sessions c ON c.user_id = u.user_id
        JOIN chat_messages m ON m.chat_id = c.chat_id
        WHERE m.role = 'user'
        GROUP BY u.user_id, u.full_name, u.email
        ORDER BY messages DESC
        LIMIT %s
    """, (int(limit),))


# ==================================
# ADMIN: USER MANAGEMENT
# ==================================

def admin_list_users(search_text=""):
    return _admin_query("""
        SELECT u.user_id, u.full_name, u.email, u.role, u.is_active,
               u.created_at, u.last_login,
               (SELECT COUNT(*) FROM chat_sessions c
                  WHERE c.user_id = u.user_id) AS chats,
               (SELECT COUNT(*) FROM chat_messages m
                  JOIN chat_sessions c2 ON c2.chat_id = m.chat_id
                  WHERE c2.user_id = u.user_id) AS messages
        FROM users u
        WHERE u.full_name LIKE %s OR u.email LIKE %s
        ORDER BY u.created_at DESC
    """, (f"%{search_text.strip()}%", f"%{search_text.strip()}%"))


def admin_count_admins():
    row = _admin_query(
        "SELECT COUNT(*) AS n FROM users WHERE role = 'admin' AND is_active = 1",
        one=True
    )
    return (row or {}).get("n", 0)


def admin_set_role(user_id, role):
    if role not in ("user", "admin"):
        return False
    return _admin_execute(
        "UPDATE users SET role = %s WHERE user_id = %s", (role, user_id)
    ) > 0


def admin_set_active(user_id, active):
    return _admin_execute(
        "UPDATE users SET is_active = %s WHERE user_id = %s",
        (1 if active else 0, user_id)
    ) > 0


def admin_reset_password(user_id, new_password):
    salt, password_hash = hash_password(new_password)
    return _admin_execute(
        "UPDATE users SET password_hash = %s, password_salt = %s "
        "WHERE user_id = %s",
        (password_hash, salt, user_id)
    ) > 0


def admin_delete_user(user_id):
    # chat_sessions / chat_messages are removed by ON DELETE CASCADE
    return _admin_execute(
        "DELETE FROM users WHERE user_id = %s", (user_id,)
    ) > 0


# ==================================
# ADMIN: CHAT BROWSER
# ==================================

def admin_list_chats(user_id=None, search_text=""):
    sql = """
        SELECT c.chat_id, c.chat_title, c.created_at, c.updated_at,
               u.full_name, u.email,
               (SELECT COUNT(*) FROM chat_messages m
                  WHERE m.chat_id = c.chat_id) AS messages
        FROM chat_sessions c
        JOIN users u ON u.user_id = c.user_id
        WHERE c.chat_title LIKE %s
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
    return _admin_execute(
        "DELETE FROM chat_sessions WHERE chat_id = %s", (chat_id,)
    ) > 0
