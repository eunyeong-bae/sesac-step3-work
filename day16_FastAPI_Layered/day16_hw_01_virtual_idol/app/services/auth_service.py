import hashlib
import secrets
import sqlite3
import time
from typing import Any

from app.core.config import settings
from app.db import token_store, user_store


class DuplicateLoginIdError(Exception):
    pass


class InvalidLoginError(Exception):
    pass


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    n, r, p = 2**14, 8, 5
    digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p)
    # 로그인할 때 회원 가입 시 사용한 설정과 솔트를 다시 읽는다.
    return f"{n}${r}${p}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    n, r, p, salt, expected = stored.split("$")
    digest = hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p)
    )
    return secrets.compare_digest(digest, bytes.fromhex(expected))


def ensure_manager(conn: sqlite3.Connection) -> None:
    # 과제에서 정한 로컬 실습용 계정은 최초 한 번만 생성한다.
    if user_store.find_by_login_id(conn, "manager") is None:
        with conn:
            user_store.insert_user(
                conn, "manager", _hash_password("manager1234"), "매니저", "manager"
            )


def signup(
    conn: sqlite3.Connection, login_id: str, password: str, nickname: str
) -> dict[str, str]:
    with conn:
        if not user_store.insert_user(
            conn, login_id, _hash_password(password), nickname, "fan"
        ):
            raise DuplicateLoginIdError("이미 사용 중인 아이디입니다.")
    return {"nickname": nickname, "role": "fan"}


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def login(conn: sqlite3.Connection, login_id: str, password: str) -> str:
    user = user_store.find_by_login_id(conn, login_id)
    if user is None:
        # 없는 아이디도 같은 해싱 연산을 거쳐 응답 시간 차이를 줄인다.
        _hash_password(password)
    if user is None or not _verify_password(password, user["password_hash"]):
        raise InvalidLoginError("아이디 또는 비밀번호가 올바르지 않습니다.")

    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + settings.token_ttl_seconds
    with conn:
        token_store.insert_token(
            conn, _token_hash(token), user["user_number"], expires_at
        )
    return token


def get_current_user(conn: sqlite3.Connection, token: str) -> dict[str, Any] | None:
    return token_store.find_user(conn, _token_hash(token), int(time.time()))
