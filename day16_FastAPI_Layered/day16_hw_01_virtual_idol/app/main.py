import logging
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat, idols, manager, memos, schedules
from app.core.config import settings
from app.db.connection import open_connection
from app.db.init_db import init_db
from app.services import auth_service

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    settings.photos_dir.mkdir(parents=True, exist_ok=True)
    with closing(open_connection()) as conn:
        auth_service.ensure_manager(conn)
    yield


app = FastAPI(title="버추얼 아이돌 챗봇 API", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memos.router)
app.include_router(manager.router)
app.include_router(chat.router)
app.mount(
    "/photos",
    StaticFiles(directory=settings.photos_dir, check_dir=False),
    name="photos",
)
app.mount("/profiles", StaticFiles(directory=settings.profiles_dir), name="profiles")


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # 원본 입력값은 노출하지 않고 명세에 맞춰 오류 이유만 문자열로 전달한다.
    messages = {
        "idol_number": "아이돌 번호는 양의 정수여야 합니다.",
        "memo_number": "메모 번호는 양의 정수여야 합니다.",
        "starts_at": "실제 존재하는 한국 시각을 YYYY-MM-DDTHH:mm 형식으로 입력해 주세요.",
        "login_id": "아이디를 입력해 주세요.",
        "password": "비밀번호를 입력해 주세요.",
        "nickname": "닉네임을 입력해 주세요.",
        "message": "공백이 아닌 메시지를 입력해 주세요.",
        "title": "일정 제목을 입력해 주세요.",
        "kind": "일정 종류를 입력해 주세요.",
    }
    detail = messages.get(exc.errors()[0]["loc"][-1], "요청 값을 확인해 주세요.")
    return JSONResponse(status_code=422, content={"detail": detail})
