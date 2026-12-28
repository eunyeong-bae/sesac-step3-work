from pydantic import BaseModel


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
