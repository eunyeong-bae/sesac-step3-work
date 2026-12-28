import sqlite3
from typing import Any


def remember(
    conn: sqlite3.Connection, user_number: int, idol_number: int, content: str
) -> None:
    with conn:
        conn.execute(
            """
            INSERT INTO memos (user_number, idol_number, content)
            SELECT :user, :idol, :content WHERE NOT EXISTS (
                SELECT 1 FROM memos
                WHERE user_number = :user AND idol_number = :idol AND content = :content
            )
            """,
            {"user": user_number, "idol": idol_number, "content": content},
        )


def list_memos(
    conn: sqlite3.Connection, user_number: int, idol_number: int | None
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT memo_number, idol_number, content FROM memos
        WHERE user_number = :user_number
          AND (:idol_number IS NULL OR idol_number = :idol_number)
        ORDER BY memo_number
        """,
        {
            "user_number": user_number,
            "idol_number": str(idol_number) if idol_number is not None else None,
        },
    )
    return [dict(row) for row in rows]


def delete_owned_memo(
    conn: sqlite3.Connection, user_number: int, memo_number: int
) -> bool:
    cursor = conn.execute(
        "DELETE FROM memos WHERE memo_number = ? AND user_number = ?",
        (str(memo_number), user_number),
    )
    return cursor.rowcount == 1


def exists(conn: sqlite3.Connection, memo_number: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM memos WHERE memo_number = ?", (str(memo_number),)
    ).fetchone()
    return row is not None
