import json
import sqlite3
from typing import Any


def list_idols(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT idol_number, name FROM idols ORDER BY idol_number")
    return [dict(row) for row in rows]


def find_idol(conn: sqlite3.Connection, idol_number: int) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM idols WHERE idol_number = ?", (str(idol_number),)
    ).fetchone()
    if row is None:
        return None

    idol = dict(row)
    idol["likes"] = json.loads(idol["likes"])
    return idol
