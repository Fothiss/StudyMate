"""Чистый расчёт расписания SM-2 по истории событий повторения.

Проекция не хранит состояние между вызовами: карточка всегда пересчитывается
из событий в хронологическом порядке, поэтому повторная проверка открытого
ответа правит событие, а не добавляет второе повторение.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import floor

#: Начальное значение ease.
INITIAL_EASE = 2.5
#: Нижняя граница ease.
MIN_EASE = 1.3
#: Интервал после провала повторения, дней.
FAIL_INTERVAL_DAYS = 1
#: Интервал после первой успешной проверки, дней.
FIRST_SUCCESS_INTERVAL_DAYS = 1
#: Интервал после второй успешной проверки, дней.
SECOND_SUCCESS_INTERVAL_DAYS = 6
#: Качество ниже этой границы — провал повторения.
FAIL_QUALITY_THRESHOLD = 3


@dataclass(frozen=True)
class ReviewEventSnapshot:
    """Снимок события для расчёта: без привязки к ORM.

    `key` разрешает порядок событий с одинаковым временем: проекция
    применяет их по `(occurred_at, key)`, как `(occurred_at, id)` в базе.
    """

    occurred_at: datetime
    quality: int
    key: object = 0


@dataclass(frozen=True)
class CardProjection:
    """Проекция карточки: срок и показатели, восстановленные из событий."""

    due_at: datetime
    ease_factor: float
    interval_days: int
    repetitions: int
    lapses: int
    last_reviewed_at: datetime


def project(events: list[ReviewEventSnapshot]) -> CardProjection:
    """Пересчитывает расписание, применяя события в хронологическом порядке."""
    if not events:
        raise ValueError("Cannot project a schedule without events")

    ordered = sorted(events, key=lambda event: (event.occurred_at, event.key))
    ease = INITIAL_EASE
    repetitions = 0
    interval = 0
    lapses = 0
    last_reviewed_at: datetime | None = None

    for event in ordered:
        quality = event.quality
        if quality < FAIL_QUALITY_THRESHOLD:
            repetitions = 0
            interval = FAIL_INTERVAL_DAYS
            lapses += 1
        elif repetitions == 0:
            interval = FIRST_SUCCESS_INTERVAL_DAYS
            repetitions = 1
        elif repetitions == 1:
            interval = SECOND_SUCCESS_INTERVAL_DAYS
            repetitions = 2
        else:
            interval = max(1, floor(interval * ease + 0.5))
            repetitions += 1

        ease = max(
            MIN_EASE,
            ease + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02),
        )
        last_reviewed_at = event.occurred_at

    if last_reviewed_at is None:
        raise ValueError("Cannot project a schedule without events")

    return CardProjection(
        due_at=last_reviewed_at + timedelta(days=interval),
        ease_factor=ease,
        interval_days=interval,
        repetitions=repetitions,
        lapses=lapses,
        last_reviewed_at=last_reviewed_at,
    )
