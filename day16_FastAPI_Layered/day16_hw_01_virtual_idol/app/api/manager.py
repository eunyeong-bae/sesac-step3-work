from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import ConnectionDep, require_manager
from app.api.schemas import ErrorResponse, Schedule, ScheduleRequest
from app.services import schedule_service
from app.services.idol_service import IdolNotFoundError

router = APIRouter(
    prefix="/manager",
    tags=["매니저"],
    dependencies=[Depends(require_manager)],
    responses={
        401: {"model": ErrorResponse, "description": "토큰 누락, 오류 또는 만료"},
        403: {"model": ErrorResponse, "description": "매니저 권한 없음"},
    },
)


@router.post(
    "/schedules",
    status_code=201,
    response_model=Schedule,
    summary="일정 등록하기",
    responses={
        404: {"model": ErrorResponse, "description": "없는 아이돌"},
        409: {
            "model": ErrorResponse,
            "description": "같은 아이돌의 같은 시각에 일정이 있음",
        },
        422: {"model": ErrorResponse, "description": "일정 정보 형식 오류"},
    },
)
def create_schedule(body: ScheduleRequest, conn: ConnectionDep):
    try:
        return schedule_service.create_schedule(
            conn, body.idol_number, body.title, body.kind, body.starts_at
        )
    except IdolNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except schedule_service.ScheduleConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
