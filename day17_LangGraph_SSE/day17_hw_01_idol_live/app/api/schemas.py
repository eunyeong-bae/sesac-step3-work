from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class IdolSummary(BaseModel):
    idol_number: int
    name: str


class IdolProfile(IdolSummary):
    age: int
    personality: str
    speaking_style: str
    world: str
    look: str
    likes: list[str]
    catchphrase: str
    image_url: str


class Schedule(BaseModel):
    schedule_number: int
    idol_number: int
    title: str
    kind: str
    starts_at: str


class ErrorResponse(BaseModel):
    detail: str


# 공백뿐인 값은 거부하되 비밀번호에 포함된 공백은 보존한다.
NonBlank = Annotated[str, Field(pattern=r"\S")]


class MessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: NonBlank


class ChatReply(BaseModel):
    reply: str
    photo_url: str | None


class MessageHistory(BaseModel):
    sender: Literal["user", "idol"]
    content: str
    photo_url: str | None


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login_id: NonBlank
    password: Annotated[
        NonBlank, Field(json_schema_extra={"format": "password"}, repr=False)
    ]


class SignupRequest(LoginRequest):
    nickname: NonBlank


class UserResponse(BaseModel):
    nickname: str
    role: Literal["fan", "manager"]


class TokenResponse(BaseModel):
    token: str


class Memo(BaseModel):
    memo_number: int
    idol_number: int
    content: str


class ScheduleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idol_number: int = Field(gt=0, strict=True)
    title: NonBlank
    kind: NonBlank
    starts_at: str = Field(
        pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}$",
        description="한국 시각 (YYYY-MM-DDTHH:mm)",
    )

    @field_validator("starts_at")
    @classmethod
    def validate_starts_at(cls, value: str) -> str:
        # 형식이 맞아도 2월 30일처럼 존재하지 않는 날짜는 거부한다.
        datetime.fromisoformat(value)
        return value
