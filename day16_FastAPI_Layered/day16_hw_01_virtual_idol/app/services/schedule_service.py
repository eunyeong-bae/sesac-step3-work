import re
import sqlite3
from typing import Any

from app.db import schedule_store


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
