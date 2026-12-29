from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request

from app.api.deps import ConnectionDep, UserDep
from app.api.schemas import ChatReply, ErrorResponse, MessageHistory, MessageRequest
from app.core.deps import AgentDep
from app.services import chat_service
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
