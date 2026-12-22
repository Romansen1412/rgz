from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def now():
    return datetime.now(timezone.utc)


class Layout(Base):
    __tablename__ = "layouts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','designing','reviewing','ready','approved','rejected','expired')",
            name="valid_status",
        ),
        CheckConstraint(
            "legal_result IN ('approved','revise','reject')",
            name="valid_legal_result",
        ),
        CheckConstraint(
            "brand_result IN ('approved','revise','reject')",
            name="valid_brand_result",
        ),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    number: Mapped[str] = mapped_column(String(40), unique=True)
    status: Mapped[str] = mapped_column(String(20), index=True, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    title: Mapped[str] = mapped_column(String(200))
    campaign: Mapped[str] = mapped_column(String(200))
    channel: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    layout_url: Mapped[str | None] = mapped_column(Text)
    legal_result: Mapped[str | None] = mapped_column(String(20))
    brand_result: Mapped[str | None] = mapped_column(String(20))


class History(Base):
    __tablename__ = "layout_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    layout_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("layouts.id"), index=True
    )
    action: Mapped[str] = mapped_column(String(30))
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    actor_role: Mapped[str] = mapped_column(String(30))
    actor: Mapped[str] = mapped_column(String(100))
    comment: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
