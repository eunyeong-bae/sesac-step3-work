import sqlite3
from typing import Any


def find_by_login_id(conn: sqlite3.Connection, login_id: str) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT user_number, password_hash FROM users WHERE login_id = ?", (login_id,)
    ).fetchone()
    return dict(row) if row else None


def insert_user(
    conn: sqlite3.Connection,
    login_id: str,
    password_hash: str,
    nickname: str,
    role: str,
) -> bool:
    cursor = conn.execute(
        """
        INSERT INTO users (login_id, password_hash, nickname, role)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (login_id) DO NOTHING
        """,
        (login_id, password_hash, nickname, role),
    )
    return cursor.rowcount == 1
