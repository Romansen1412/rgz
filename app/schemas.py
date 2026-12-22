from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["draft", "designing", "reviewing", "ready", "approved", "rejected", "expired"]
Result = Literal["approved", "revise", "reject"]


class LayoutCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    campaign: str = Field(min_length=1, max_length=200)
    channel: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1)


class ActionBody(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    comment: str | None = None
    layout_url: str | None = Field(default=None, min_length=1)
    result: Result | None = None


class LayoutRead(LayoutCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    number: str
    status: Status
    created_at: datetime
    updated_at: datetime
    layout_url: str | None
    legal_result: Result | None
    brand_result: Result | None


class LayoutList(BaseModel):
    items: list[LayoutRead]
    total: int


class HistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    layout_id: UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime


class HealthRead(BaseModel):
    status: str
    db: str


class ErrorRead(BaseModel):
    error: str
    detail: str
