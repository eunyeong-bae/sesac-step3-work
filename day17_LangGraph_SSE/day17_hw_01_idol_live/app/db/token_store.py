import sqlite3
from typing import Any


def insert_token(
    conn: sqlite3.Connection, token_hash: str, user_number: int, expires_at: int
) -> None:
    conn.execute(
        "INSERT INTO tokens (token_hash, user_number, expires_at) VALUES (?, ?, ?)",
        (token_hash, user_number, expires_at),
    )


def find_user(
    conn: sqlite3.Connection, token_hash: str, now: int
) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT u.user_number, u.nickname, u.role
        FROM tokens AS t JOIN users AS u ON t.user_number = u.user_number
        WHERE t.token_hash = ? AND t.expires_at > ?
        """,
        (token_hash, now),
    ).fetchone()
    return dict(row) if row else None
