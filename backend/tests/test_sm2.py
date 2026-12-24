"""SM-2: проекция расписания из событий повторения."""

from datetime import UTC, datetime, timedelta

from app.services.sm2 import ReviewEventSnapshot, project

START = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)


def _event(day: int, quality: int) -> ReviewEventSnapshot:
    """Событие на `day`-й день от старта."""
    return ReviewEventSnapshot(
        occurred_at=START + timedelta(days=day),
        quality=quality,
    )


def test_first_failure_schedules_the_next_day() -> None:
    projection = project([_event(0, 2)])

    assert projection.interval_days == 1
    assert projection.repetitions == 0
    assert projection.lapses == 1
    assert projection.due_at == START + timedelta(days=1)
    assert projection.ease_factor < 2.5


def test_two_successes_give_one_and_six_days() -> None:
    first = project([_event(0, 4)])
    assert first.interval_days == 1

    second = project([_event(0, 4), _event(1, 4)])
    assert second.interval_days == 6
    assert second.repetitions == 2
    assert second.due_at == START + timedelta(days=1) + timedelta(days=6)


def test_later_success_multiplies_interval() -> None:
    projection = project([_event(0, 4), _event(1, 4), _event(7, 4)])

    # 6 * 2.5 = 15, ease не меняется при качестве 4.
    assert projection.interval_days == 15
    assert projection.due_at == START + timedelta(days=7) + timedelta(days=15)


def test_rounding_is_half_up() -> None:
    # 15 * 2.5 = 37.5: половина вверх даёт 38, а не 37.
    projection = project([_event(0, 4), _event(1, 4), _event(7, 4), _event(22, 4)])

    assert projection.interval_days == 38


def test_failure_resets_interval_and_repetitions() -> None:
    projection = project([_event(0, 4), _event(1, 4), _event(7, 4), _event(22, 2)])

    assert projection.repetitions == 0
    assert projection.interval_days == 1
    assert projection.lapses == 1
    assert projection.due_at == START + timedelta(days=22) + timedelta(days=1)


def test_ease_has_a_floor() -> None:
    projection = project([_event(day, 0) for day in range(20)])

    assert projection.ease_factor == 1.3


def test_editing_an_event_recomputes_schedule() -> None:
    passed = project([_event(0, 4)])
    failed = project([_event(0, 2)])
    assert failed.ease_factor < passed.ease_factor

    events = [_event(0, 4), _event(1, 4), _event(7, 2)]
    edited = [_event(0, 4), _event(1, 4), _event(7, 4)]
    assert project(events).interval_days == 1
    assert project(edited).interval_days == 15


def test_events_are_applied_in_chronological_order() -> None:
    ordered = project([_event(0, 4), _event(1, 4)])
    shuffled = project([_event(1, 4), _event(0, 4)])

    assert shuffled.interval_days == ordered.interval_days
    assert shuffled.due_at == ordered.due_at
