"""Модели повторения: карточка корневого вопроса и её события."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IdCreatedAtMixin


class ReviewCard(IdCreatedAtMixin, Base):
    """Карточка повторения: одна на пару «пользователь + корневой вопрос».

    Хранит проекцию расписания, восстановимую из событий: `due_at`,
    `ease_factor`, `interval_days`, `repetitions`, `lapses`,
    `last_reviewed_at`. Источник истины — `review_events`.
    """

    __tablename__ = "review_cards"
    __table_args__ = (
        UniqueConstraint("user_id", "question_id", name="uq_review_cards_user_question"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("questions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ease_factor: Mapped[float] = mapped_column(Float, nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False)
    repetitions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lapses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    question: Mapped["Question"] = relationship()  # noqa: F821
    events: Mapped[list["ReviewEvent"]] = relationship(
        back_populates="card",
        cascade="all, delete-orphan",
    )


class ReviewEvent(IdCreatedAtMixin, Base):
    """Одно событие повторения: качество ответа на корневой вопрос."""

    __tablename__ = "review_events"
    __table_args__ = (
        CheckConstraint("quality >= 0 AND quality <= 5", name="ck_review_events_quality"),
    )

    card_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("review_cards.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    answer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("answers.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    quality: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    card: Mapped[ReviewCard] = relationship(back_populates="events")
