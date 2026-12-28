import sqlite3
from typing import Any

from app.db import idol_store


class IdolNotFoundError(Exception):
    pass


def list_idols(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return idol_store.list_idols(conn)


def get_idol(conn: sqlite3.Connection, idol_number: int) -> dict[str, Any]:
    idol = idol_store.find_idol(conn, idol_number)
    if idol is None:
        raise IdolNotFoundError("아이돌을 찾을 수 없습니다.")
    return idol
