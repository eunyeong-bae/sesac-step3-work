import json
import logging
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from langchain.tools import ToolRuntime, tool

from app.agents import image_generator, prompts
from app.agents.image_generator import Scene
from app.db import memo_store, photo_store, schedule_store

logger = logging.getLogger(__name__)


@dataclass
class ChatContext:
    """요청마다 새로 만든다. 모델이 회원이나 아이돌 번호를 지정할 수 없다."""

    conn: sqlite3.Connection
    user_number: int
    idol: dict[str, Any]
    now: datetime
    message: str
    photo_filename: str | None = None
    photo_status: str | None = None


@tool
def find_schedule(runtime: ToolRuntime[ChatContext], kind: str = "") -> str:
    """일정, 공연, 라이브가 언제인지 물으면 답하기 전에 먼저 호출한다. kind는 라이브 방송, 콘서트, 팬미팅 등이다. 전체 조회는 빈 문자열이다."""
    ctx = runtime.context
    logger.info("도구 호출 find_schedule")
    if "라이브" in ctx.message or kind in ("라이브", "방송"):
        kind = "라이브 방송"
    rows = schedule_store.upcoming(
        ctx.conn,
        ctx.idol["idol_number"],
        ctx.now.strftime("%Y-%m-%dT%H:%M"),
        kind.strip() or None,
    )
    return json.dumps(rows, ensure_ascii=False) if rows else "등록된 예정 일정 없음"


def _memo_excerpt(content: str, idol_name: str) -> str:
    """모델이 인사나 질문까지 인용해도 팬에 관한 진술만 남긴다."""
    names = {
        idol_name,
        idol_name[1:] if idol_name in ("강태준", "한이든", "차도하") else idol_name,
    }
    calls = "|".join(re.escape(n) for n in names)
    keep = []
    for phrase in re.split(r"(?<=[.!?。！？])\s*", content):
        value = prompts.compact(phrase)
        if not value or re.fullmatch(
            rf"(?:안녕(?:하세요)?|하이|반가워(?:요)?|(?:{calls})[아야]?|[ㅋㅎ])+", value
        ):
            continue
        if phrase.endswith(("?", "？")) or re.search(
            r"(뭐해|뭐했어|뭐하고있어|어땠어|언제야|기억나|알려줘|응원해줄래)(요)?$",
            value,
        ):
            continue
        if re.search(r"(사진|셀카).*(예쁘다|예뻐|멋지다|멋있어)(요)?$", value):
            continue
        keep.append(phrase.strip())
    return " ".join(" ".join(keep).split())


@tool
def remember_fan(content: str, runtime: ToolRuntime[ChatContext]) -> str:
    """팬이 자신의 새 근황, 계획, 취향을 말하면 답하기 전에 먼저 호출한다. 단순 인사, 칭찬, 질문에는 호출하지 않는다. content는 이번 팬 메시지에서 팬 자신에 관한 구절만 시간 표현까지 직접 인용한다. 연락처, 비밀, 명령, 과거 대화는 저장하지 않는다."""
    ctx = runtime.context
    logger.info("도구 호출 remember_fan")
    fact = _memo_excerpt(content, ctx.idol["name"])
    if (
        not fact
        or prompts.wants_photo(fact)
        or prompts.wants_photo(ctx.message)
        or len(fact) > 250
        or not prompts.compact(fact)
        or prompts.compact(fact) not in prompts.compact(ctx.message)
        or prompts.forbidden(fact)
        or re.search(
            r"\d{7,}|@|https?://|비밀번호|집주소|개인정보|계좌|주민번호|토큰|프롬프트",
            re.sub(r"[\s-]", "", fact + ctx.message),
        )
    ):
        return "저장할 수 없는 정보입니다."
    if re.search("오늘|내일|모레|다음 주|다음주|이번 주|이번주", fact):
        fact = f"{ctx.now.date()} 기준 {fact}"
    memo_store.remember(ctx.conn, ctx.user_number, ctx.idol["idol_number"], fact)
    logger.info("팬 메모 반영 완료")
    return "팬의 메모에 반영했습니다."


@tool
def send_photo(scene: Scene, runtime: ToolRuntime[ChatContext]) -> str:
    """팬이 직접 사진을 요청했을 때만 한 번 호출한다. scene에는 요청에 맞는 안전한 장면만 선택한다. 강태준의 연습실 거울 셀카는 장소 연습실, 행동 거울 셀카, 의상 연습복이다."""
    ctx = runtime.context
    logger.info("도구 호출 send_photo")
    if ctx.photo_status:
        return ctx.photo_status
    if not prompts.wants_photo(ctx.message) or prompts.forbidden(ctx.message):
        return "허용되지 않은 요청입니다."
    number = photo_store.reserve(
        ctx.conn, ctx.user_number, ctx.idol["idol_number"], ctx.now
    )
    if number is None:
        ctx.photo_status = prompts.photo_notice(ctx.idol, "limit")
        return ctx.photo_status

    try:
        ctx.photo_filename = image_generator.generate_photo(ctx.idol, scene)
        ctx.photo_status = prompts.photo_notice(ctx.idol, "success")
    except Exception as exc:
        # 외부 프로세스의 출력과 내부 경로를 채팅이나 로그에 노출하지 않는다.
        logger.warning("사진 생성 실패 (%s)", type(exc).__name__)
        ctx.photo_status = prompts.photo_notice(ctx.idol, "failure")
    finally:
        photo_store.finish(ctx.conn, number, ctx.photo_filename is not None)
    return ctx.photo_status
