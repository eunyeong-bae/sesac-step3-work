import json
import logging
from contextlib import closing

from app.core.config import settings
from app.db.connection import open_connection

logger = logging.getLogger(__name__)


def init_db() -> None:
    _init_catalog()
    _init_accounts()
    _init_chat()


def _init_chat() -> None:
    with closing(open_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("PRAGMA user_version").fetchone()[0] >= 3:
            return
        conn.execute("""
            CREATE TABLE messages (
                message_number INTEGER PRIMARY KEY,
                user_number INTEGER NOT NULL REFERENCES users(user_number),
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                sender TEXT NOT NULL CHECK (sender IN ('user', 'idol')),
                content TEXT NOT NULL,
                photo_filename TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "CREATE INDEX conversation ON messages(user_number, idol_number, message_number)"
        )
        conn.execute("""
            CREATE TABLE photo_requests (
                request_number INTEGER PRIMARY KEY,
                user_number INTEGER NOT NULL REFERENCES users(user_number),
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                status TEXT NOT NULL CHECK (status IN ('pending', 'success', 'failed')),
                created_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "CREATE INDEX daily_photos ON photo_requests(user_number, created_at)"
        )
        conn.execute("PRAGMA user_version = 3")


def _init_accounts() -> None:
    # 3단계 DB에서도 기존 아이돌과 일정을 유지하며 새 테이블만 추가한다.
    with closing(open_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("PRAGMA user_version").fetchone()[0] >= 2:
            return

        conn.execute("""
            CREATE TABLE users (
                user_number INTEGER PRIMARY KEY,
                login_id TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                nickname TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('fan', 'manager'))
            )
        """)
        conn.execute("""
            CREATE TABLE tokens (
                token_hash TEXT PRIMARY KEY NOT NULL,
                user_number INTEGER NOT NULL REFERENCES users(user_number),
                expires_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE memos (
                memo_number INTEGER PRIMARY KEY AUTOINCREMENT,
                user_number INTEGER NOT NULL REFERENCES users(user_number),
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                content TEXT NOT NULL
            )
        """)
        conn.execute("PRAGMA user_version = 2")


def _init_catalog() -> None:
    # 테이블 생성과 초기 데이터 등록을 함께 처리해 실패하면 모두 되돌린다.
    with closing(open_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("PRAGMA user_version").fetchone()[0] >= 1:
            return

        conn.execute("""
            CREATE TABLE idols (
                idol_number INTEGER PRIMARY KEY CHECK (idol_number > 0),
                name TEXT NOT NULL,
                image TEXT NOT NULL,
                age INTEGER NOT NULL,
                personality TEXT NOT NULL,
                speaking_style TEXT NOT NULL,
                world TEXT NOT NULL,
                look TEXT NOT NULL,
                likes TEXT NOT NULL,
                catchphrase TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE schedules (
                schedule_number INTEGER PRIMARY KEY CHECK (schedule_number > 0),
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                title TEXT NOT NULL,
                kind TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                UNIQUE (idol_number, starts_at)
            )
        """)

        idols = json.loads(
            (settings.data_dir / "idols.json").read_text(encoding="utf-8")
        )
        schedules = json.loads(
            (settings.data_dir / "schedules.json").read_text(encoding="utf-8")
        )
        for idol in idols:
            image = settings.profiles_dir / idol["image"]
            if not image.is_file():
                raise FileNotFoundError(f"프로필 사진을 찾을 수 없습니다. {image}")
            idol["likes"] = json.dumps(idol["likes"], ensure_ascii=False)

        conn.executemany(
            """
            INSERT INTO idols (
                idol_number, name, image, age, personality, speaking_style,
                world, look, likes, catchphrase
            ) VALUES (
                :idol_number, :name, :image, :age, :personality, :speaking_style,
                :world, :look, :likes, :catchphrase
            )
            """,
            idols,
        )
        conn.executemany(
            """
            INSERT INTO schedules (schedule_number, idol_number, title, kind, starts_at)
            VALUES (:schedule_number, :idol_number, :title, :kind, :starts_at)
            """,
            schedules,
        )
        # 다음 실행부터는 JSON을 다시 넣지 않는다.
        conn.execute("PRAGMA user_version = 1")

    logger.info(
        "초기 데이터 등록 완료 (아이돌 %d명, 일정 %d건)", len(idols), len(schedules)
    )
