import json
import logging
import re
import sqlite3
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app.agents import prompts
from app.agents.idol_agent import Agent
from app.agents.tools import ChatContext
from app.db import memo_store, message_store
from app.services import idol_service

logger = logging.getLogger(__name__)
KST = ZoneInfo("Asia/Seoul")


def history(
    conn: sqlite3.Connection, user_number: int, idol_number: int
) -> list[dict[str, Any]]:
    idol_service.get_idol(conn, idol_number)
    return message_store.list_messages(conn, user_number, idol_number)


def _messages(ctx: ChatContext) -> list[BaseMessage]:
    idol_number = ctx.idol["idol_number"]
    memos = memo_store.list_memos(ctx.conn, ctx.user_number, idol_number)
    recent = message_store.list_messages(
        ctx.conn, ctx.user_number, idol_number, limit=10
    )
    messages: list[BaseMessage] = []
    for row in recent:
        if row["sender"] == "user":
            messages.append(HumanMessage(content=row["content"]))
        elif content := prompts.natural_reply(ctx.idol["name"], row["content"]):
            messages.append(AIMessage(content=content))

    # 저장한 메모를 시스템 지침과 분리하고 이번 메시지는 딱 한 번만 전달한다.
    facts = [m["content"] for m in memos]
    messages.append(
        HumanMessage(
            content=json.dumps(
                {"참고용 팬 메모": facts, "이번 팬 메시지": ctx.message},
                ensure_ascii=False,
            )
        )
    )
    return messages


def _answer(agent: Agent | None, ctx: ChatContext) -> str:
    if prompts.forbidden(ctx.message):
        return prompts.decline(ctx.idol, ctx.message)

    fallback = "지금은 답을 준비하기 어려워요. 잠시 후에 다시 이야기해 주세요."
    if agent is None:
        return fallback
    messages = _messages(ctx)
    try:
        # 한 요청의 도구들이 같은 SQLite 연결을 동시에 쓰지 않도록 직렬 실행한다.
        result = agent.invoke(
            {"messages": messages}, context=ctx, config={"max_concurrency": 1}
        )
        reply = result["messages"][-1].text.strip()
    except Exception as exc:
        logger.warning("대화 모델 실행 실패 (%s)", type(exc).__name__)
        return ctx.photo_status or fallback

    if ctx.photo_status and not ctx.photo_filename:
        return ctx.photo_status
    # 모델이 지어낸 링크 대신 실제로 생성된 파일만 API 계층에서 주소로 바꾼다.
    reply = re.sub(r"https?://\S+|/photos/\S+", "", reply).strip()
    return (
        prompts.natural_reply(ctx.idol["name"], reply) or ctx.photo_status or fallback
    )


def send_message(
    conn: sqlite3.Connection,
    agent: Agent | None,
    user_number: int,
    idol_number: int,
    message: str,
) -> dict[str, Any]:
    idol = idol_service.get_idol(conn, idol_number)
    ctx = ChatContext(conn, user_number, idol, datetime.now(KST), message)
    reply = _answer(agent, ctx)
    message_store.save_turn(
        conn,
        user_number,
        idol_number,
        message,
        reply,
        ctx.photo_filename,
        ctx.now.isoformat(),
    )
    return {"reply": reply, "photo_filename": ctx.photo_filename}
