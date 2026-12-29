import sqlite3
from typing import Any


def upcoming(
    conn: sqlite3.Connection, idol_number: int, now: str, kind: str | None
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT title, kind, starts_at FROM schedules
        WHERE idol_number = :idol AND starts_at >= :now
          AND (:kind IS NULL OR kind = :kind)
        ORDER BY starts_at
        """,
        {"idol": idol_number, "now": now, "kind": kind},
    )
    return [dict(row) for row in rows]


def list_schedules(
    conn: sqlite3.Connection, idol_number: int | None, month: str | None
) -> list[dict[str, Any]]:
    # 조건을 생략하면 해당 열은 필터링하지 않는다.
    rows = conn.execute(
        """
        SELECT schedule_number, idol_number, title, kind, starts_at
        FROM schedules
        WHERE (:idol_number IS NULL OR idol_number = :idol_number)
          AND (:month IS NULL OR substr(starts_at, 1, 7) = :month)
        ORDER BY starts_at, schedule_number
        """,
        {
            "idol_number": str(idol_number) if idol_number is not None else None,
            "month": month,
        },
    )
    return [dict(row) for row in rows]


def insert_schedule(
    conn: sqlite3.Connection, idol_number: int, title: str, kind: str, starts_at: str
) -> dict[str, Any] | None:
    row = conn.execute(
        """
        INSERT INTO schedules (idol_number, title, kind, starts_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (idol_number, starts_at) DO NOTHING
        RETURNING schedule_number, idol_number, title, kind, starts_at
        """,
        (idol_number, title, kind, starts_at),
    ).fetchone()
    return dict(row) if row else None
