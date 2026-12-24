"""Доступ к карточкам повторения и сессиям по ним."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.question import Question
from app.models.review import ReviewCard
from app.models.test import Test
from app.repositories.base import BaseRepository


class ReviewRepository(BaseRepository):
    """Карточки повторения пользователя и создание сессий."""

    def add(self, row: ReviewCard | Test) -> None:
        """Добавляет карточку или тест и делает строки видимыми в транзакции."""
        self._session.add(row)
        self._session.flush()

    def get_card(self, user_id: str, question_id: str) -> ReviewCard | None:
        """Карточка пользователя на корневой вопрос."""
        statement = select(ReviewCard).where(
            ReviewCard.user_id == user_id,
            ReviewCard.question_id == question_id,
        )
        return self._session.scalar(statement)

    def list_due_for_user(self, user_id: str, now: datetime) -> list[ReviewCard]:
        """Просроченные карточки пользователя вместе с материалом вопроса."""
        statement = (
            select(ReviewCard)
            .join(Question, ReviewCard.question_id == Question.id)
            .where(ReviewCard.user_id == user_id, ReviewCard.due_at <= now)
            .order_by(ReviewCard.due_at, ReviewCard.question_id)
            .options(
                selectinload(ReviewCard.question)
                .selectinload(Question.test)
                .selectinload(Test.material)
            )
        )
        return list(self._session.scalars(statement))

    def list_due_for_material(
        self,
        user_id: str,
        material_id: str,
        now: datetime,
    ) -> list[ReviewCard]:
        """Просроченные карточки одного материала: по сроку, затем по корню.

        Вопрос загружается с вариантами и эталоном: их нужно скопировать в
        сессию повторения без обращения к модели.
        """
        statement = (
            select(ReviewCard)
            .join(Question, ReviewCard.question_id == Question.id)
            .join(Test, Question.test_id == Test.id)
            .where(
                ReviewCard.user_id == user_id,
                Test.material_id == material_id,
                ReviewCard.due_at <= now,
            )
            .order_by(ReviewCard.due_at, ReviewCard.question_id)
            .options(
                selectinload(ReviewCard.question).selectinload(Question.options),
                selectinload(ReviewCard.question).selectinload(Question.rubric),
            )
        )
        return list(self._session.scalars(statement))
