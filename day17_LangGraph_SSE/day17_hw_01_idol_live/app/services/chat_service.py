import asyncio
import json
import logging
import re
import sqlite3
from collections.abc import AsyncIterator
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
FALLBACK = "지금은 답을 준비하기 어려워요. 잠시 후에 다시 이야기해 주세요."
STATUS_TEXT = {
    "find_schedule": "일정을 찾고 있습니다",
    "remember_fan": "메모를 남기고 있습니다",
    "send_photo": "사진을 그리고 있습니다",
}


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


def _clean_reply(ctx: ChatContext, text: str) -> str:
    # 사진 주소는 모델이 쓴 링크 대신 실제 파일명으로 API 계층에서 만든다.
    text = re.sub(r"https?://\S+|/photos/\S+", "", text).strip()
    return prompts.natural_reply(ctx.idol["name"], text)


def _answer(agent: Agent | None, ctx: ChatContext) -> str:
    if prompts.forbidden(ctx.message):
        return prompts.decline(ctx.idol, ctx.message)

    if agent is None:
        return FALLBACK
    messages = _messages(ctx)
    try:
        # 한 요청의 도구들이 같은 SQLite 연결을 동시에 쓰지 않도록 직렬 실행한다.
        result = agent.invoke(
            {"messages": messages}, context=ctx, config={"max_concurrency": 1}
        )
        reply = result["messages"][-1].text.strip()
    except Exception as exc:
        logger.warning("대화 모델 실행 실패 (%s)", type(exc).__name__)
        return ctx.photo_status or FALLBACK

    if ctx.photo_status and not ctx.photo_filename:
        return ctx.photo_status
    return _clean_reply(ctx, reply) or ctx.photo_status or FALLBACK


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


def _ready_text(ctx: ChatContext, text: str) -> str:
    """링크나 호칭이 여러 조각으로 나뉘면 판단할 수 있는 부분까지만 보낸다."""
    # 누적한 원문을 먼저 정리한다. 이미 전송한 글은 나중에 지울 수 없다.
    text = _clean_reply(ctx, text)
    prefixes = ("http://", "https://", "/photos/")
    for size in range(min(len(text), max(map(len, prefixes))), 0, -1):
        if any(prefix.startswith(text[-size:]) for prefix in prefixes):
            return text[:-size].rstrip()

    name = ctx.idol["name"]
    if name == "한이든" and "잠" in text:
        start = text.rfind("잠")
        suffix = re.sub(r"[!,.~…?\s]", "", text[start:])
        phrases = ("잠깐만요이거진짜웃긴데요", "잠깐만요이거진짜웃긴대요")
        if any(phrase.startswith(suffix) for phrase in phrases):
            return text[:start].rstrip()

    # 예를 들어 "팬님," 다음에 공백이 오면 기존 호칭 정리 규칙이 적용된다.
    word = re.search(r"[가-힣]+,?$", text)
    forms = ("팬님은", "팬님도", "팬님,", name, name[1:])
    if word and any(form.startswith(word[0]) for form in forms):
        return text[: word.start()].rstrip()
    return text


async def _stream_answer(
    agent: Agent, ctx: ChatContext
) -> AsyncIterator[tuple[str, str]]:
    messages = await asyncio.to_thread(_messages, ctx)
    events = agent.astream(
        {"messages": messages},
        context=ctx,
        config={"max_concurrency": 1},
        stream_mode=["updates", "messages"],
    )
    raw = sent = ""
    async for mode, value in events:
        if mode == "updates":
            # 도구의 결과를 기다리지 않고 모델이 호출을 결정했을 때 안내한다.
            model = value.get("model")
            if model and model.get("messages"):
                for call in model["messages"][-1].tool_calls:
                    if status := STATUS_TEXT.get(call["name"]):
                        yield "status", status
            continue

        chunk, info = value
        # 도구의 반환값, 호출 인자, 빈 조각은 팬의 말풍선에 섞지 않는다.
        if info.get("langgraph_node") != "model" or not isinstance(chunk, AIMessage):
            continue
        if (
            chunk.tool_calls
            or getattr(chunk, "tool_call_chunks", None)
            or not chunk.text
        ):
            continue
        if ctx.photo_status and not ctx.photo_filename:
            continue
        raw += chunk.text
        ready = _ready_text(ctx, raw)
        if ready.startswith(sent) and len(ready) > len(sent):
            yield "token", ready[len(sent) :]
            sent = ready

    final = _clean_reply(ctx, raw)
    if final.startswith(sent) and len(final) > len(sent):
        yield "token", final[len(sent) :]


async def stream(
    conn: sqlite3.Connection,
    agent: Agent | None,
    user_number: int,
    idol: dict[str, Any],
    message: str,
) -> AsyncIterator[tuple[str, str | None]]:
    """한 요청의 안내와 답변을 보내고, 저장이 끝나면 실제 사진 파일명을 넘긴다."""
    ctx = ChatContext(conn, user_number, idol, datetime.now(KST), message)
    reply = ""
    if prompts.forbidden(message):
        reply = prompts.decline(idol, message)
        yield "token", reply
    elif agent is not None:
        try:
            async for event, text in _stream_answer(agent, ctx):
                if event == "token":
                    reply += text
                yield event, text
        except Exception as exc:
            logger.warning("실시간 대화 모델 실행 실패 (%s)", type(exc).__name__)
            if reply:
                raise

    if not reply:
        reply = ctx.photo_status or FALLBACK
        yield "token", reply

    await asyncio.to_thread(
        message_store.save_turn,
        conn,
        user_number,
        idol["idol_number"],
        message,
        reply,
        ctx.photo_filename,
        ctx.now.isoformat(),
    )
    yield "done", ctx.photo_filename
