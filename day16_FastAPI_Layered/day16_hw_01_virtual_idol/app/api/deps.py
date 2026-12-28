import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends

from app.db.connection import open_connection


def get_connection() -> Iterator[sqlite3.Connection]:
    conn = open_connection()
    try:
        yield conn
    finally:
        conn.close()


ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]
