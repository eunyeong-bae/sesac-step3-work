import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import idols, schedules
from app.core.config import settings
from app.db.init_db import init_db

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="버추얼 아이돌 챗봇 API", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.mount("/profiles", StaticFiles(directory=settings.profiles_dir), name="profiles")


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # 원본 입력값은 노출하지 않고 명세에 맞춰 오류 이유만 문자열로 전달한다.
    detail = "요청 값을 확인해 주세요."
    if exc.errors()[0]["loc"][-1] == "idol_number":
        detail = "아이돌 번호는 양의 정수여야 합니다."
    return JSONResponse(status_code=422, content={"detail": detail})
