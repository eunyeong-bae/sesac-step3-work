import sqlite3
from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db.connection import open_connection
from app.services import auth_service


def get_connection() -> Iterator[sqlite3.Connection]:
    conn = open_connection()
    try:
        yield conn
    finally:
        conn.close()


ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    conn: ConnectionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> dict[str, Any]:
    user = (
        auth_service.get_current_user(conn, credentials.credentials)
        if credentials
        else None
    )
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요합니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


UserDep = Annotated[dict[str, Any], Depends(get_current_user)]


def require_manager(user: UserDep) -> None:
    if user["role"] != "manager":
        raise HTTPException(
            status_code=403, detail="매니저만 일정을 등록할 수 있습니다."
        )
