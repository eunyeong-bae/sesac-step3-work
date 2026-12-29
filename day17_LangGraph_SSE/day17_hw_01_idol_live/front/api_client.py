"""화면에서 쓰는 API 요청과 오류 처리. 서버의 app 패키지에 의존하지 않는다."""

import json
import os
from collections.abc import Iterator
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

    _check_error(response)
    if response.status_code == 204:
        return None
    return response.json()


def _check_error(response: httpx.Response):
    if response.is_error:
        response.read()  # 스트리밍 요청도 오류일 때는 JSON 본문을 먼저 읽는다.
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None
        raise APIError(
            detail or "요청을 처리하지 못했어요. 잠시 후 다시 확인해 주세요.",
            response.status_code,
        )


def stream_message(
    number: int, message: str, token: str
) -> Iterator[tuple[str, str | None]]:
    """SSE의 빈 줄까지 모아서 완성된 이벤트를 하나씩 전달한다."""
    try:
        with httpx.stream(
            "POST",
            f"{BASE_URL}/idols/{number}/messages/stream",
            headers={"Authorization": f"Bearer {token}", "Accept": "text/event-stream"},
            json={"message": message},
            timeout=httpx.Timeout(10, connect=3, read=300),
            trust_env=False,
        ) as response:
            _check_error(response)
            event = ""
            data = []
            for line in response.iter_lines():
                if line:
                    field, _, value = line.partition(":")
                    if field == "event":
                        event = value.strip()
                    elif field == "data":
                        data.append(value.removeprefix(" "))
                    continue  # 연결 유지를 위한 주석 줄도 건너뛴다.

                if data and event in ("status", "token", "done"):
                    payload = json.loads("\n".join(data))
                    if event == "done":
                        yield event, payload["photo_url"]
                        return
                    yield event, payload["text"]
                event = ""
                data.clear()
    except httpx.TimeoutException as exc:
        raise APIError(
            "응답이 늦어지고 있어요. 다시 보내기 전에 대화 내역을 확인해 주세요."
        ) from exc
    except httpx.ConnectError as exc:
        raise APIError(
            "서버에 연결할 수 없어요. FastAPI 서버를 확인해 주세요."
        ) from exc
    except httpx.RequestError as exc:
        raise APIError(
            "연결이 끊겼어요. 다시 보내기 전에 대화 내역을 확인해 주세요."
        ) from exc
    except (ValueError, KeyError, TypeError) as exc:
        raise APIError(
            "실시간 답변을 읽지 못했어요. 대화 내역을 확인해 주세요."
        ) from exc
    raise APIError("답변이 끝나기 전에 연결이 끊겼어요. 대화 내역을 확인해 주세요.")


def idols() -> dict[int, str]:
    names = {row["idol_number"]: row["name"] for row in request("GET", "/idols")}
    return {i: names[i] for i in sorted(names, key=lambda i: i not in MEMBERS)}


def profile(number: int) -> dict:
    return request("GET", f"/idols/{number}")


def schedules(number: int, month: str) -> list[dict]:
    return request("GET", "/schedules", params={"idol_number": number, "month": month})


def current_month() -> str:
    return datetime.now(KST).strftime("%Y-%m")
