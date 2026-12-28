"""화면에서 쓰는 API 요청과 오류 처리. 서버의 app 패키지에 의존하지 않는다."""

import os
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

BASE_URL = os.getenv("IDOL_API_URL", "http://127.0.0.1:8000").rstrip("/")
KST = ZoneInfo("Asia/Seoul")
MEMBERS = (4, 5, 6)


class APIError(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def request(method: str, path: str, *, token: str = "", params=None, body=None) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    sending = method == "POST" and path.endswith("/messages")
    try:
        response = httpx.request(
            method,
            BASE_URL + path,
            headers=headers,
            params=params,
            json=body,
            timeout=httpx.Timeout(10, connect=3, read=300 if sending else 10),
            trust_env=False,
        )
    except httpx.TimeoutException as exc:
        message = (
            "응답이 늦어지고 있어요. 다시 보내기 전에 대화 내역을 확인해 주세요."
            if sending
            else "응답 시간이 초과됐어요. 잠시 후 다시 확인해 주세요."
        )
        raise APIError(message) from exc
    except httpx.RequestError as exc:
        raise APIError(
            "서버에 연결할 수 없어요. FastAPI 서버가 실행 중인지 확인해 주세요."
        ) from exc

    if response.is_error:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None
        raise APIError(
            detail or "요청을 처리하지 못했어요. 잠시 후 다시 확인해 주세요.",
            response.status_code,
        )
    if response.status_code == 204:
        return None
    return response.json()


def idols() -> dict[int, str]:
    names = {row["idol_number"]: row["name"] for row in request("GET", "/idols")}
    return {i: names[i] for i in sorted(names, key=lambda i: i not in MEMBERS)}


def profile(number: int) -> dict:
    return request("GET", f"/idols/{number}")


def schedules(number: int, month: str) -> list[dict]:
    return request("GET", "/schedules", params={"idol_number": number, "month": month})


def current_month() -> str:
    return datetime.now(KST).strftime("%Y-%m")
