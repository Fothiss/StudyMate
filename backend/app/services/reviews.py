"""Повторение: карточки, их расписание и сессии просроченных вопросов.

Запись качества и пересчёт расписания живут в транзакции сдачи/проверки
попытки, поэтому `record_answer` не завершает транзакцию сам. Создание сессии —
самостоятельная операция со своей границей транзакции.
"""

from datetime import UTC, datetime

from app.models.answer import Answer
from app.models.base import utc_now
from app.models.review import ReviewCard, ReviewEvent
from app.models.test import TEST_ORIGIN_REVIEW, Test
from app.models.user import User
from app.repositories.materials import MaterialRepository
from app.repositories.reviews import ReviewRepository
from app.schemas.review import DueReviewGroupRead
from app.services.quality import QUALITY_FAIL_THRESHOLD, answer_quality
from app.services.sm2 import INITIAL_EASE, ReviewEventSnapshot, project
from app.services.tests import copy_question


def _as_utc(value: datetime) -> datetime:
    """Приводит время к UTC: SQLite отдаёт наивное, PostgreSQL — с зоной."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class MaterialNotFound(Exception):
    """Материал не найден или принадлежит другому пользователю."""


class NothingToReview(Exception):
    """У материала пользователя нет просроченных карточек."""


class ReviewService:
    """Карточки повторения и сессии из просроченных вопросов."""

    def __init__(
        self,
        reviews: ReviewRepository,
        materials: MaterialRepository,
    ) -> None:
        self._reviews = reviews
        self._materials = materials

    def record_answer(self, user_id: str, answer: Answer) -> None:
        """Записывает качество ответа в карточку корневого вопроса.

        Участвует в транзакции вызывающего сервиса: ничего не коммитит.
        Неоценённый открытый ответ качества не имеет и расписание не меняет.
        Первый верный ответ карточку не создаёт; ошибка без карточки создаёт
        её вместе с первым событием. Повторная проверка обновляет событие по
        `answer_id`, а не добавляет второе.
        """
        quality = answer_quality(answer)
        if quality is None:
            return

        root_id = answer.question.root_question_id or answer.question.id
        card = self._reviews.get_card(user_id, root_id)
        if card is None:
            if quality >= QUALITY_FAIL_THRESHOLD:
                return
            card = ReviewCard(
                user_id=user_id,
                question_id=root_id,
                due_at=utc_now(),
                ease_factor=INITIAL_EASE,
                interval_days=0,
                repetitions=0,
                lapses=0,
                last_reviewed_at=None,
            )
            self._reviews.add(card)

        event = next(
            (item for item in card.events if item.answer_id == answer.id),
            None,
        )
        if event is None:
            card.events.append(
                ReviewEvent(
                    answer_id=answer.id,
                    quality=quality,
                    occurred_at=_as_utc(answer.created_at),
                )
            )
        else:
            event.quality = quality
            event.occurred_at = _as_utc(answer.created_at)

        self._reviews.flush()
        self._apply_projection(card)

    def list_due(self, user: User) -> list[DueReviewGroupRead]:
        """Просроченные карточки пользователя, сгруппированные по материалу."""
        cards = self._reviews.list_due_for_user(user.id, utc_now())
        groups: dict[str, DueReviewGroupRead] = {}
        for card in cards:
            material = card.question.test.material
            group = groups.get(material.id)
            if group is None:
                group = DueReviewGroupRead(
                    material_id=material.id,
                    material_title=material.title,
                    due_count=0,
                )
                groups[material.id] = group
            group.due_count += 1
        return list(groups.values())

    def create_session(self, user: User, material_id: str) -> Test:
        """Создаёт тест происхождения `review` из просроченных карточек.

        Копии вопросов не меняют исходные тесты, модель не вызывается, а
        расписание не трогается: карточки остаются просроченными до сдачи.
        """
        material = self._materials.get_owned(user.id, material_id)
        if material is None:
            raise MaterialNotFound
        cards = self._reviews.list_due_for_material(user.id, material_id, utc_now())
        if not cards:
            raise NothingToReview

        test = Test(
            user_id=user.id,
            material_id=material_id,
            summary=[],
            generation_params={"review_of": material_id},
            origin=TEST_ORIGIN_REVIEW,
        )
        for order_index, card in enumerate(cards):
            test.questions.append(copy_question(card.question, order_index))

        try:
            self._reviews.add(test)
            self._reviews.session.commit()
        except BaseException:
            self._reviews.session.rollback()
            raise
        return test

    def _apply_projection(self, card: ReviewCard) -> None:
        """Переносит пересчитанный из событий срок и показатели на карточку."""
        projection = project(
            [
                ReviewEventSnapshot(
                    occurred_at=_as_utc(event.occurred_at),
                    quality=event.quality,
                    key=event.id,
                )
                for event in card.events
            ]
        )
        card.due_at = projection.due_at
        card.ease_factor = projection.ease_factor
        card.interval_days = projection.interval_days
        card.repetitions = projection.repetitions
        card.lapses = projection.lapses
        card.last_reviewed_at = projection.last_reviewed_at
