from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response

from app.api.deps import ConnectionDep, UserDep
from app.api.schemas import ErrorResponse, Memo
from app.services import memo_service

router = APIRouter(
    prefix="/memos",
    tags=["메모"],
    responses={
        401: {"model": ErrorResponse, "description": "토큰 누락, 오류 또는 만료"}
    },
)


@router.get(
    "",
    response_model=list[Memo],
    summary="나에 대한 메모 보기",
    responses={422: {"model": ErrorResponse, "description": "잘못된 아이돌 번호"}},
)
def list_memos(
    conn: ConnectionDep,
    user: UserDep,
    idol_number: Annotated[int | None, Query(gt=0)] = None,
):
    return memo_service.list_memos(conn, user["user_number"], idol_number)


@router.delete(
    "/{memo_number}",
    status_code=204,
    response_class=Response,
    summary="내 메모 한 건 지우기",
    responses={
        403: {"model": ErrorResponse, "description": "다른 회원의 메모"},
        404: {"model": ErrorResponse, "description": "없거나 이미 삭제한 메모"},
        422: {"model": ErrorResponse, "description": "잘못된 메모 번호"},
    },
)
def delete_memo(
    memo_number: Annotated[int, Path(gt=0)], conn: ConnectionDep, user: UserDep
):
    try:
        memo_service.delete_memo(conn, user["user_number"], memo_number)
    except memo_service.MemoForbiddenError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except memo_service.MemoNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(status_code=204)
