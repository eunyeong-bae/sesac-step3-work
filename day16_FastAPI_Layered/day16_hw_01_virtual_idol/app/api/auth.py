from fastapi import APIRouter, HTTPException

from app.api.deps import ConnectionDep, UserDep
from app.api.schemas import (
    ErrorResponse,
    LoginRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["회원"])


@router.post(
    "/signup",
    status_code=201,
    response_model=UserResponse,
    summary="팬으로 가입하기",
    responses={
        409: {"model": ErrorResponse, "description": "이미 사용 중인 아이디"},
        422: {"model": ErrorResponse, "description": "가입 정보 형식 오류"},
    },
)
def signup(body: SignupRequest, conn: ConnectionDep):
    try:
        return auth_service.signup(conn, body.login_id, body.password, body.nickname)
    except auth_service.DuplicateLoginIdError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="로그인하고 토큰 받기",
    responses={
        401: {"model": ErrorResponse, "description": "아이디 또는 비밀번호 오류"},
        422: {"model": ErrorResponse, "description": "로그인 정보 형식 오류"},
    },
)
def login(body: LoginRequest, conn: ConnectionDep):
    try:
        token = auth_service.login(conn, body.login_id, body.password)
    except auth_service.InvalidLoginError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"token": token}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="내 닉네임과 역할 보기",
    responses={
        401: {"model": ErrorResponse, "description": "토큰 누락, 오류 또는 만료"}
    },
)
def get_me(user: UserDep):
    return user
