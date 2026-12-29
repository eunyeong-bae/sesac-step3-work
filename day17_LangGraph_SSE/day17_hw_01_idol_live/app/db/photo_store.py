import sqlite3
from datetime import datetime, timedelta

from app.core.config import settings


def reserve(
    conn: sqlite3.Connection, user_number: int, idol_number: int, now: datetime
) -> int | None:
    # 한국 시각 기준 하루 한도는 멤버 전체를 합산한다. 확인과 예약을 한 트랜잭션으로 묶는다.
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        # 서버가 강제 종료되어 남은 예약은 실행 제한 시간과 정리 시간이 지나면 해제한다.
        cutoff = now - timedelta(seconds=settings.photo_timeout + 60)
        conn.execute(
            "UPDATE photo_requests SET status = 'failed' WHERE status = 'pending' AND created_at < ?",
            (cutoff.isoformat(),),
        )
        used = conn.execute(
            """
            SELECT count(*) FROM photo_requests
            WHERE user_number = ? AND substr(created_at, 1, 10) = ?
              AND status IN ('pending', 'success')
            """,
            (user_number, now.date().isoformat()),
        ).fetchone()[0]
        if used >= settings.photo_daily_limit:
            return None
        cursor = conn.execute(
            "INSERT INTO photo_requests (user_number, idol_number, status, created_at) VALUES (?, ?, 'pending', ?)",
            (user_number, idol_number, now.isoformat()),
        )
        return cursor.lastrowid


def finish(conn: sqlite3.Connection, request_number: int, success: bool) -> None:
    with conn:
        conn.execute(
            "UPDATE photo_requests SET status = ? WHERE request_number = ?",
            ("success" if success else "failed", request_number),
        )
