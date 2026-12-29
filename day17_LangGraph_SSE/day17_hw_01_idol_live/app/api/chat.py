import json
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.api.deps import ConnectionDep, UserDep
from app.api.schemas import ChatReply, ErrorResponse, MessageHistory, MessageRequest
from app.core.deps import AgentDep
from app.services import chat_service, idol_service
from app.services.idol_service import IdolNotFoundError

router = APIRouter(
    prefix="/idols/{idol_number}/messages",
    tags=["대화"],
    responses={
        401: {"model": ErrorResponse, "description": "토큰 누락, 오류 또는 만료"},
        404: {"model": ErrorResponse, "description": "등록되지 않은 아이돌"},
        422: {"model": ErrorResponse, "description": "아이돌 번호 또는 입력값 오류"},
    },
)
IdolNumber = Annotated[int, Path(gt=0)]


def _photo_url(request: Request, filename: str | None) -> str | None:
    return str(request.url_for("photos", path=filename)) if filename else None


@router.post("", response_model=ChatReply, summary="메시지 보내고 답 받기")
def send_message(
    request: Request,
    idol_number: IdolNumber,
    body: MessageRequest,
    conn: ConnectionDep,
    user: UserDep,
    agent: AgentDep,
):
    try:
        result = chat_service.send_message(
            conn, agent, user["user_number"], idol_number, body.message
        )
    except IdolNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "reply": result["reply"],
        "photo_url": _photo_url(request, result["photo_filename"]),
    }


def _stream_idol(idol_number: IdolNumber, conn: ConnectionDep) -> dict[str, Any]:
    # SSE 응답이 시작된 뒤에는 404로 바꿀 수 없으므로 의존성에서 먼저 확인한다.
    try:
        return idol_service.get_idol(conn, idol_number)
    except IdolNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/stream", response_class=EventSourceResponse, summary="실시간으로 답 받기"
)
async def stream_message(
    request: Request,
    body: MessageRequest,
    conn: ConnectionDep,
    user: UserDep,
    idol: Annotated[dict[str, Any], Depends(_stream_idol)],
    agent: AgentDep,
) -> AsyncIterator[ServerSentEvent]:
    async for event, value in chat_service.stream(
        conn, agent, user["user_number"], idol, body.message
    ):
        if event == "done":
            data = {"photo_url": _photo_url(request, value)}
        else:
            data = {"text": value}
        yield ServerSentEvent(
            event=event, raw_data=json.dumps(data, ensure_ascii=False)
        )


@router.get(
    "", response_model=list[MessageHistory], summary="지난 대화와 받은 사진 보기"
)
def history(
    request: Request, idol_number: IdolNumber, conn: ConnectionDep, user: UserDep
):
    try:
        rows = chat_service.history(conn, user["user_number"], idol_number)
    except IdolNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    for row in rows:
        row["photo_url"] = _photo_url(request, row.pop("photo_filename"))
    return rows
