import re
import sqlite3
from typing import Any

from app.db import idol_store, schedule_store
from app.services.idol_service import IdolNotFoundError


class InvalidMonthError(ValueError):
    pass


def list_schedules(
    conn: sqlite3.Connection, idol_number: int | None = None, month: str | None = None
) -> list[dict[str, Any]]:
    if month is not None and (
        not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) or month.startswith("0000")
    ):
        raise InvalidMonthError("실제 존재하는 연월을 YYYY-MM 형식으로 입력해 주세요.")

    return schedule_store.list_schedules(conn, idol_number, month)


class ScheduleConflictError(Exception):
    pass


def create_schedule(
    conn: sqlite3.Connection, idol_number: int, title: str, kind: str, starts_at: str
) -> dict[str, Any]:
    if idol_store.find_idol(conn, idol_number) is None:
        raise IdolNotFoundError("아이돌을 찾을 수 없습니다.")
    with conn:
        schedule = schedule_store.insert_schedule(
            conn, idol_number, title, kind, starts_at
        )
        if schedule is None:
            raise ScheduleConflictError(
                "같은 아이돌의 같은 시작 시각에 이미 일정이 있습니다."
            )
    return schedule
