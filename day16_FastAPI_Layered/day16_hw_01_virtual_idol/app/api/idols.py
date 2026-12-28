from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request

from app.api.deps import ConnectionDep
from app.api.schemas import ErrorResponse, IdolProfile, IdolSummary
from app.services import idol_service

router = APIRouter(prefix="/idols", tags=["아이돌"])


@router.get("", response_model=list[IdolSummary], summary="아이돌 목록 보기")
def list_idols(conn: ConnectionDep):
    return idol_service.list_idols(conn)


@router.get(
    "/{idol_number}",
    response_model=IdolProfile,
    summary="프로필과 사진 주소 보기",
    responses={
        404: {"model": ErrorResponse, "description": "해당 번호의 아이돌이 없음"},
        422: {"model": ErrorResponse, "description": "아이돌 번호가 양의 정수가 아님"},
    },
)
def get_idol(
    request: Request, idol_number: Annotated[int, Path(gt=0)], conn: ConnectionDep
):
    try:
        idol = idol_service.get_idol(conn, idol_number)
    except idol_service.IdolNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    idol["image_url"] = str(request.url_for("profiles", path=idol.pop("image")))
    return idol
