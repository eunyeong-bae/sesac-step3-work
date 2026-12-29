from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import ConnectionDep
from app.api.schemas import ErrorResponse, Schedule
from app.services import schedule_service

router = APIRouter(prefix="/schedules", tags=["일정"])


@router.get(
    "",
    response_model=list[Schedule],
    summary="아이돌별 · 월별 일정 보기",
    responses={
        422: {"model": ErrorResponse, "description": "잘못된 아이돌 번호 또는 연월"},
    },
)
def list_schedules(
    conn: ConnectionDep,
    idol_number: Annotated[int | None, Query(gt=0)] = None,
    month: Annotated[str | None, Query(description="조회할 연월 (YYYY-MM)")] = None,
):
    try:
        return schedule_service.list_schedules(conn, idol_number, month)
    except schedule_service.InvalidMonthError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
