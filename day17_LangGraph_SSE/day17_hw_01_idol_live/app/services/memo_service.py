import sqlite3
from typing import Any

from app.db import memo_store


class MemoNotFoundError(Exception):
    pass


class MemoForbiddenError(Exception):
    pass


def list_memos(
    conn: sqlite3.Connection, user_number: int, idol_number: int | None
) -> list[dict[str, Any]]:
    return memo_store.list_memos(conn, user_number, idol_number)


def delete_memo(conn: sqlite3.Connection, user_number: int, memo_number: int) -> None:
    with conn:
        # 삭제 조건에 소유자를 포함하고 실패한 경우에만 존재 여부를 구분한다.
        if memo_store.delete_owned_memo(conn, user_number, memo_number):
            return
        if memo_store.exists(conn, memo_number):
            raise MemoForbiddenError("다른 회원의 메모는 삭제할 수 없습니다.")
        raise MemoNotFoundError("메모를 찾을 수 없습니다.")
