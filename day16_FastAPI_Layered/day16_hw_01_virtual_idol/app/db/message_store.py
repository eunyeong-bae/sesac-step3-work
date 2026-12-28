import sqlite3
from typing import Any


def list_messages(
    conn: sqlite3.Connection, user_number: int, idol_number: int, limit: int = -1
) -> list[dict[str, Any]]:
    # 최신 메시지부터 필요한 개수를 고른 뒤 대화 순서로 돌려준다. -1은 전체 조회다.
    rows = conn.execute(
        """
        SELECT sender, content, photo_filename FROM messages
        WHERE user_number = ? AND idol_number = ?
        ORDER BY message_number DESC LIMIT ?
        """,
        (user_number, idol_number, limit),
    ).fetchall()
    return [dict(row) for row in reversed(rows)]


def save_turn(
    conn: sqlite3.Connection,
    user_number: int,
    idol_number: int,
    message: str,
    reply: str,
    photo_filename: str | None,
    created_at: str,
) -> None:
    # 모델과 사진 도구를 기다리는 동안에는 DB 쓰기 잠금을 잡지 않는다.
    with conn:
        conn.executemany(
            """
            INSERT INTO messages (user_number, idol_number, sender, content, photo_filename, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (user_number, idol_number, "user", message, None, created_at),
                (user_number, idol_number, "idol", reply, photo_filename, created_at),
            ],
        )
