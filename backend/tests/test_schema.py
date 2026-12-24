"""Схема БД: новые таблицы, уникальность ответа и каскадные удаления."""

import pytest
from sqlalchemy import Engine, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.attempt import Attempt
from app.models.base import utc_now
from app.models.material import Material
from app.models.question import ClosedQuestionOption, OpenQuestionRubric, Question
from app.models.review import ReviewCard, ReviewEvent
from app.models.test import Test
from tests.helpers import make_material, make_user, question_rows, store_test

EXPECTED_TABLES = {
    "answers",
    "attempts",
    "closed_question_options",
    "materials",
    "open_question_rubrics",
    "questions",
    "review_cards",
    "review_events",
    "tests",
    "users",
}


def test_create_all_adds_new_tables(engine: Engine) -> None:
    assert EXPECTED_TABLES <= set(inspect(engine).get_table_names())


def test_unanswered_answer_is_stored_once(session: Session) -> None:
    user = make_user(session, "owner")
    material = make_material(session, user)
    test = store_test(session, user, material)
    question = question_rows(session, test.id)[0]

    attempt = Attempt(
        user_id=user.id,
        test_id=test.id,
        choice_correct=0,
        choice_total=1,
    )
    attempt.answers.append(Answer(question_id=question.id))
    session.add(attempt)
    session.commit()

    stored = session.scalars(select(Answer)).one()
    assert stored.answer_text is None
    assert stored.selected_option_id is None

    session.add(Answer(attempt_id=attempt.id, question_id=question.id))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_deleting_test_removes_related_rows(session: Session) -> None:
    user = make_user(session, "owner")
    material = make_material(session, user)
    test = store_test(session, user, material)
    questions = question_rows(session, test.id)
    attempt = Attempt(user_id=user.id, test_id=test.id)
    for question in questions:
        attempt.answers.append(Answer(question_id=question.id))
    session.add(attempt)
    session.commit()

    session.delete(test)
    session.commit()

    for model in (Question, ClosedQuestionOption, OpenQuestionRubric, Attempt, Answer):
        assert session.scalars(select(model)).all() == []


def test_deleting_material_removes_tests(session: Session) -> None:
    user = make_user(session, "owner")
    material = make_material(session, user)
    store_test(session, user, material)
    session.commit()

    session.delete(material)
    session.commit()

    assert session.scalars(select(Test)).all() == []
    assert session.scalars(select(Question)).all() == []


def _card(user, question) -> ReviewCard:
    """Карточка повторения с минимально заполненной проекцией."""
    return ReviewCard(
        user_id=user.id,
        question_id=question.id,
        due_at=utc_now(),
        ease_factor=2.5,
        interval_days=1,
        repetitions=0,
        lapses=1,
        last_reviewed_at=None,
    )


def _reviewed_material(
    session: Session,
) -> tuple[Material, ReviewCard, Answer]:
    """Материал с карточкой и событием по ответу на её вопрос."""
    user = make_user(session, "owner")
    material = make_material(session, user)
    test = store_test(session, user, material)
    question = question_rows(session, test.id)[0]
    attempt = Attempt(user_id=user.id, test_id=test.id)
    answer = Answer(question_id=question.id)
    attempt.answers.append(answer)
    session.add(attempt)
    session.flush()

    card = _card(user, question)
    session.add(card)
    session.flush()
    session.add(
        ReviewEvent(
            card_id=card.id,
            answer_id=answer.id,
            quality=2,
            occurred_at=utc_now(),
        )
    )
    session.commit()
    return material, card, answer


def test_one_review_card_per_user_and_question(session: Session) -> None:
    user = make_user(session, "owner")
    material = make_material(session, user)
    test = store_test(session, user, material)
    question = question_rows(session, test.id)[0]
    session.add(_card(user, question))
    session.commit()

    session.add(_card(user, question))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_one_review_event_per_answer(session: Session) -> None:
    _material, card, answer = _reviewed_material(session)

    session.add(
        ReviewEvent(
            card_id=card.id,
            answer_id=answer.id,
            quality=4,
            occurred_at=utc_now(),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_deleting_material_removes_review_rows(session: Session) -> None:
    material, _card, _answer = _reviewed_material(session)

    session.delete(material)
    session.commit()

    assert session.scalars(select(ReviewCard)).all() == []
    assert session.scalars(select(ReviewEvent)).all() == []
