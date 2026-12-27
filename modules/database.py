
import sqlite3
from pathlib import Path


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "resumeiq_users.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

def initialize_database():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        conn.commit()

    finally:
        conn.close()


# --------------------------------------------------
# USER ACCOUNT FUNCTIONS
# --------------------------------------------------

def get_user_by_email(email: str):
    conn = get_connection()

    try:
        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE email = ? COLLATE NOCASE
            """,
            (email.strip(),),
        ).fetchone()

        return dict(user) if user else None

    finally:
        conn.close()


def create_user(email: str, full_name: str, password_hash: str):
    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO users (email, full_name, password_hash)
            VALUES (?, ?, ?)
            """,
            (
                email.strip(),
                full_name.strip(),
                password_hash,
            ),
        )

        conn.commit()

    finally:
        conn.close()


# --------------------------------------------------
# PASSWORD RESET FUNCTIONS
# --------------------------------------------------

def create_reset_record(
    user_id: int,
    token_hash: str,
    expires_at: str,
):
    conn = get_connection()

    try:
        conn.execute(
            """
            UPDATE password_resets
            SET used = 1
            WHERE user_id = ? AND used = 0
            """,
            (user_id,),
        )

        conn.execute(
            """
            INSERT INTO password_resets
            (user_id, token_hash, expires_at, used)
            VALUES (?, ?, ?, 0)
            """,
            (user_id, token_hash, expires_at),
        )

        conn.commit()

    finally:
        conn.close()


def get_valid_reset(token_hash: str, current_time: str):
    conn = get_connection()

    try:
        record = conn.execute(
            """
            SELECT *
            FROM password_resets
            WHERE token_hash = ?
            AND expires_at > ?
            AND used = 0
            ORDER BY id DESC
            LIMIT 1
            """,
            (token_hash, current_time),
        ).fetchone()

        return dict(record) if record else None

    finally:
        conn.close()


def update_password(
    user_id: int,
    new_password_hash: str,
    reset_id: int,
):
    conn = get_connection()

    try:
        conn.execute(
            """
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
            """,
            (new_password_hash, user_id),
        )

        conn.execute(
            """
            UPDATE password_resets
            SET used = 1
            WHERE id = ? AND user_id = ?
            """,
            (reset_id, user_id),
        )

        conn.commit()

    finally:
        conn.close()
