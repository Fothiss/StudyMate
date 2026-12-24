"""Повторение: карточки, SM-2, просроченные по материалам и сессии."""

from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.base import utc_now
from app.models.question import QUESTION_CHOICE, QUESTION_OPEN
from app.models.review import ReviewCard, ReviewEvent
from app.models.test import TEST_ORIGIN_REVIEW, Test
from app.models.user import User
from app.schemas.quiz import ChoiceQuestion, OpenQuestion, Quiz
from app.schemas.quiz_check import AnswerEvaluation
from app.services.gigachat import QuizGenerationError
from tests.helpers import (
    FakeAI,
    generate_test,
    question_rows,
    upload_material,
)


def _user(session: Session, username: str = "student") -> User:
    session.expire_all()
    user = session.scalar(select(User).where(User.username == username))
    assert user is not None
    return user


def _cards(session: Session) -> list[ReviewCard]:
    session.expire_all()
    return list(session.scalars(select(ReviewCard)))


def _events(session: Session) -> list[ReviewEvent]:
    session.expire_all()
    return list(session.scalars(select(ReviewEvent)))


def _make_due(session: Session, due: timedelta = timedelta(days=1)) -> None:
    """Переносит срок всех карточек в прошлое."""
    session.expire_all()
    for card in session.scalars(select(ReviewCard)).all():
        card.due_at = utc_now() - due
    session.commit()


def _questions(session: Session, test_id: str) -> dict[str, Any]:
    return {question.type: question for question in question_rows(session, test_id)}


def _two_choice_quiz() -> Quiz:
    """Тест из двух тестовых вопросов: нужен для проверки порядка сессии."""
    return Quiz(
        summary=["Кратко"],
        questions=[
            ChoiceQuestion(
                kind="choice",
                text=f"Вопрос {number}",
                options=["Да", "Нет"],
                correct_index=0,
            )
            for number in (1, 2)
        ],
    )


def _open_quiz() -> Quiz:
    """Тест только из открытого вопроса: тестовый не мешает расписанию."""
    return Quiz(
        summary=["Кратко"],
        questions=[
            OpenQuestion(kind="open", text="Открытый вопрос", reference="Эталон")
        ],
    )


def _submit(
    api: TestClient,
    headers: dict[str, str],
    test_id: str,
    answers: list[dict[str, Any]],
) -> str:
    response = api.post(
        f"/tests/{test_id}/attempts", json={"answers": answers}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["attempt_id"]


def _check(api: TestClient, headers: dict[str, str], attempt_id: str) -> Any:
    return api.post(f"/attempts/{attempt_id}/check", headers=headers)


def _due(api: TestClient, headers: dict[str, str]) -> list[dict[str, Any]]:
    response = api.get("/review/due", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _mistakes(api: TestClient, headers: dict[str, str]) -> list[dict[str, Any]]:
    response = api.get("/review/mistakes", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


# --- Запись качества из сдачи и проверки ---------------------------------


def test_wrong_choice_creates_card_and_event(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    attempt_id = _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )
    attempt = api.get(f"/attempts/{attempt_id}", headers=auth).json()

    cards = _cards(session)
    assert len(cards) == 1
    card = cards[0]
    assert card.question_id == choice.id
    assert card.user_id == _user(session).id
    assert card.lapses == 1
    assert card.interval_days == 1
    assert card.due_at is not None

    events = _events(session)
    assert len(events) == 1
    assert events[0].quality == 2
    assert events[0].card_id == card.id
    assert events[0].answer_id
    assert events[0].occurred_at is not None
    assert attempt["origin"] == "generated"


def test_correct_first_choice_creates_no_card(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]

    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 0}])

    assert _cards(session) == []
    assert _events(session) == []


def test_unanswered_choice_creates_card_with_zero_quality(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]

    _submit(api, auth, test_id, [])

    events = _events(session)
    assert len(events) == 1
    assert events[0].quality == 0
    assert _cards(session)[0].question_id == choice.id


def test_open_answer_waits_for_check(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    fake_ai.quiz = _open_quiz()
    test_id = generate_test(
        api, auth, str(material["id"]), choice_count=0, open_count=1
    )["test_id"]
    opened = _questions(session, test_id)[QUESTION_OPEN]

    attempt_id = _submit(
        api, auth, test_id, [{"question_id": opened.id, "answer_text": "Ответ"}]
    )
    assert _cards(session) == []
    assert _events(session) == []

    fake_ai.evaluations = [AnswerEvaluation(score=2, feedback="Мало")]
    assert _check(api, auth, attempt_id).status_code == 200

    events = _events(session)
    assert len(events) == 1
    assert events[0].quality == 2
    assert _cards(session)[0].question_id == opened.id


def test_correct_open_answer_creates_no_card(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    fake_ai.quiz = _open_quiz()
    test_id = generate_test(
        api, auth, str(material["id"]), choice_count=0, open_count=1
    )["test_id"]
    opened = _questions(session, test_id)[QUESTION_OPEN]
    fake_ai.evaluations = [AnswerEvaluation(score=4, feedback="Хорошо")]

    attempt_id = _submit(
        api, auth, test_id, [{"question_id": opened.id, "answer_text": "Ответ"}]
    )
    assert _check(api, auth, attempt_id).status_code == 200

    assert _cards(session) == []


def test_existing_card_updates_on_repeated_answers(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 0}])

    cards = _cards(session)
    assert len(cards) == 1
    assert cards[0].repetitions == 1
    assert cards[0].interval_days == 1
    assert [event.quality for event in _events(session)] == [2, 4]


def test_check_error_leaves_schedule_untouched(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    fake_ai.quiz = _open_quiz()
    test_id = generate_test(
        api, auth, str(material["id"]), choice_count=0, open_count=1
    )["test_id"]
    opened = _questions(session, test_id)[QUESTION_OPEN]
    fake_ai.evaluations = [AnswerEvaluation(score=2, feedback="Мало")]
    attempt_id = _submit(
        api, auth, test_id, [{"question_id": opened.id, "answer_text": "Ответ"}]
    )
    assert _check(api, auth, attempt_id).status_code == 200
    before = _cards(session)[0]
    before_due = before.due_at

    fake_ai.error = QuizGenerationError("model is down")
    assert _check(api, auth, attempt_id).status_code == 502

    after = _cards(session)[0]
    assert after.due_at == before_due
    assert len(_events(session)) == 1


def test_repeated_check_updates_one_event(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    fake_ai.quiz = _open_quiz()
    test_id = generate_test(
        api, auth, str(material["id"]), choice_count=0, open_count=1
    )["test_id"]
    opened = _questions(session, test_id)[QUESTION_OPEN]
    fake_ai.evaluations = [AnswerEvaluation(score=2, feedback="Мало")]
    attempt_id = _submit(
        api, auth, test_id, [{"question_id": opened.id, "answer_text": "Ответ"}]
    )
    _check(api, auth, attempt_id)

    fake_ai.evaluations = [AnswerEvaluation(score=4, feedback="Хорошо")]
    _check(api, auth, attempt_id)

    events = _events(session)
    assert len(events) == 1
    assert events[0].quality == 4
    card = _cards(session)[0]
    # Проекция пересчитана из единственного события: провала больше нет.
    assert card.lapses == 0
    assert card.repetitions == 1


def test_copies_share_one_card(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])

    derived = api.post(
        f"/tests/{test_id}/retake",
        json={"question_ids": [choice.id]},
        headers=auth,
    ).json()
    derived_question = question_rows(session, derived["test_id"])[0]
    assert derived_question.root_question_id == choice.id
    assert derived_question.id != choice.id

    _submit(
        api,
        auth,
        derived["test_id"],
        [{"question_id": derived_question.id, "selected_index": 0}],
    )

    cards = _cards(session)
    assert len(cards) == 1
    assert cards[0].question_id == choice.id
    assert [event.quality for event in _events(session)] == [2, 4]


# --- Просроченные карточки ------------------------------------------------


def test_due_groups_by_material_and_excludes_future(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    second = upload_material(api, auth, title="Второй конспект")
    first_test = generate_test(api, auth, str(material["id"]), open_count=0)
    second_test = generate_test(api, auth, str(second["id"]), open_count=0)
    first_choice = _questions(session, first_test["test_id"])[QUESTION_CHOICE]
    second_choice = _questions(session, second_test["test_id"])[QUESTION_CHOICE]
    _submit(
        api, auth, first_test["test_id"], [{"question_id": first_choice.id, "selected_index": 1}]
    )
    _submit(
        api,
        auth,
        second_test["test_id"],
        [{"question_id": second_choice.id, "selected_index": 1}],
    )

    # Пока карточки в будущем, список пуст.
    assert _due(api, auth) == []
    _make_due(session)

    groups = _due(api, auth)
    assert {group["material_id"] for group in groups} == {
        str(material["id"]),
        str(second["id"]),
    }
    assert all(group["due_count"] == 1 for group in groups)


def test_due_excludes_other_users_and_future_cards(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    _make_due(session)

    assert len(_due(api, auth)) == 1
    assert _due(api, other_auth) == []

    # Возвращаем срок в будущее — карточка пропадает из списка.
    card = _cards(session)[0]
    card.due_at = utc_now() + timedelta(days=3)
    session.commit()
    assert _due(api, auth) == []


def test_due_needs_no_model(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    _make_due(session)
    fake_ai.error = QuizGenerationError("model is down")

    assert len(_due(api, auth)) == 1


def test_due_empty_list(api: TestClient, auth: dict[str, str]) -> None:
    assert _due(api, auth) == []


# --- Сессии повторения ----------------------------------------------------


def test_review_session_builds_copies_without_answers(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    questions = question_rows(session, test_id)
    choice = next(question for question in questions if question.type == QUESTION_CHOICE)
    original_ids = [question.id for question in questions]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    _make_due(session)
    generate_calls = fake_ai.generate_calls
    evaluate_calls = len(fake_ai.evaluate_calls)

    response = api.post(
        "/review/sessions",
        json={"material_id": str(material["id"])},
        headers=auth,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["summary"] == []
    assert len(body["questions"]) == 1
    assert body["questions"][0]["kind"] == "choice"
    assert body["questions"][0]["question_id"] != choice.id
    assert "correct_index" not in body["questions"][0]
    assert "reference" not in body["questions"][0]
    assert fake_ai.generate_calls == generate_calls
    assert len(fake_ai.evaluate_calls) == evaluate_calls

    stored = session.get(Test, body["test_id"])
    assert stored is not None
    assert stored.origin == TEST_ORIGIN_REVIEW
    copied = question_rows(session, stored.id)[0]
    assert copied.root_question_id == choice.id

    # Исходный тест не меняется, карточка остаётся просроченной.
    original = question_rows(session, test_id)
    assert [question.id for question in original] == original_ids
    assert len(_events(session)) == 1
    assert len(_due(api, auth)) == 1


def test_review_session_orders_by_due_date(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    fake_ai.quiz = _two_choice_quiz()
    test_id = generate_test(
        api, auth, str(material["id"]), choice_count=2, open_count=0
    )["test_id"]
    first, second = question_rows(session, test_id)
    _submit(
        api,
        auth,
        test_id,
        [
            {"question_id": first.id, "selected_index": 1},
            {"question_id": second.id, "selected_index": 1},
        ],
    )
    session.expire_all()
    cards = {card.question_id: card for card in session.scalars(select(ReviewCard))}
    cards[second.id].due_at = utc_now() - timedelta(days=5)
    cards[first.id].due_at = utc_now() - timedelta(days=2)
    session.commit()

    body = api.post(
        "/review/sessions",
        json={"material_id": str(material["id"])},
        headers=auth,
    ).json()

    assert [question["text"] for question in body["questions"]] == [
        second.text,
        first.text,
    ]


def test_review_session_excludes_future_and_other_material(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    second = upload_material(api, auth, title="Второй конспект")
    first_test = generate_test(api, auth, str(material["id"]), open_count=0)
    second_test = generate_test(api, auth, str(second["id"]), open_count=0)
    first_choice = _questions(session, first_test["test_id"])[QUESTION_CHOICE]
    second_choice = _questions(session, second_test["test_id"])[QUESTION_CHOICE]
    _submit(
        api,
        auth,
        first_test["test_id"],
        [{"question_id": first_choice.id, "selected_index": 1}],
    )
    _submit(
        api,
        auth,
        second_test["test_id"],
        [{"question_id": second_choice.id, "selected_index": 1}],
    )
    _make_due(session)

    body = api.post(
        "/review/sessions",
        json={"material_id": str(material["id"])},
        headers=auth,
    ).json()
    assert len(body["questions"]) == 1
    assert body["questions"][0]["text"] == first_choice.text


def test_review_session_without_due_cards_is_422(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    before = session.scalar(select(func.count()).select_from(Test))

    response = api.post(
        "/review/sessions",
        json={"material_id": str(material["id"])},
        headers=auth,
    )

    assert response.status_code == 422
    assert session.scalar(select(func.count()).select_from(Test)) == before


def test_review_session_foreign_and_unknown_material_is_404(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    _make_due(session)

    foreign = api.post(
        "/review/sessions",
        json={"material_id": str(material["id"])},
        headers=other_auth,
    )
    unknown = api.post(
        "/review/sessions",
        json={"material_id": "missing-material"},
        headers=auth,
    )
    assert foreign.status_code == 404
    assert unknown.status_code == 404


def test_review_session_is_submitted_as_new_attempt(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    first_attempt = _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )
    _make_due(session)

    body = api.post(
        "/review/sessions",
        json={"material_id": str(material["id"])},
        headers=auth,
    ).json()
    copied = question_rows(session, body["test_id"])[0]
    second_attempt = _submit(
        api,
        auth,
        body["test_id"],
        [{"question_id": copied.id, "selected_index": 0}],
    )

    history = api.get("/attempts", headers=auth).json()
    assert [item["origin"] for item in history] == ["review", "generated"]
    assert history[0]["id"] == second_attempt
    assert history[1]["id"] == first_attempt
    detail = api.get(f"/attempts/{second_attempt}", headers=auth).json()
    assert detail["origin"] == "review"


# --- Происхождение и разметка ошибок --------------------------------------


def test_origin_generated_and_retake(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    generated_attempt = _submit(api, auth, test_id, [])
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    derived = api.post(
        f"/tests/{test_id}/retake",
        json={"question_ids": [choice.id]},
        headers=auth,
    ).json()
    derived_question = question_rows(session, derived["test_id"])[0]
    retake_attempt = _submit(
        api,
        auth,
        derived["test_id"],
        [{"question_id": derived_question.id, "selected_index": 0}],
    )

    history = api.get("/attempts", headers=auth).json()
    origins = {item["id"]: item["origin"] for item in history}
    assert origins[generated_attempt] == "generated"
    assert origins[retake_attempt] == "retake"

    detail = api.get(f"/attempts/{retake_attempt}", headers=auth).json()
    assert detail["origin"] == "retake"


def test_detail_marks_mistakes_by_quality(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
    fake_ai: FakeAI,
) -> None:
    fake_ai.evaluations = [AnswerEvaluation(score=2, feedback="Мало")]
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    questions = _questions(session, test_id)
    attempt_id = _submit(
        api,
        auth,
        test_id,
        [
            {"question_id": questions[QUESTION_CHOICE].id, "selected_index": 1},
            {"question_id": questions[QUESTION_OPEN].id, "answer_text": "Ответ"},
        ],
    )
    assert _check(api, auth, attempt_id).status_code == 200

    detail = api.get(f"/attempts/{attempt_id}", headers=auth).json()
    flags = {question["type"]: question["is_mistake"] for question in detail["questions"]}
    assert flags == {QUESTION_CHOICE: True, QUESTION_OPEN: True}

    fake_ai.evaluations = [AnswerEvaluation(score=3, feedback="Зачёт")]
    attempt_id = _submit(
        api,
        auth,
        test_id,
        [
            {"question_id": questions[QUESTION_CHOICE].id, "selected_index": 0},
            {"question_id": questions[QUESTION_OPEN].id, "answer_text": "Ответ"},
        ],
    )
    assert _check(api, auth, attempt_id).status_code == 200
    detail = api.get(f"/attempts/{attempt_id}", headers=auth).json()
    assert all(not question["is_mistake"] for question in detail["questions"])


def test_unevaluated_open_and_unanswered_choice_flags(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    attempt_id = _submit(api, auth, test_id, [])

    detail = api.get(f"/attempts/{attempt_id}", headers=auth).json()
    flags = {question["type"]: question["is_mistake"] for question in detail["questions"]}
    # Пропущенный тестовый — ошибка, неоценённый открытый — нет.
    assert flags == {QUESTION_CHOICE: True, QUESTION_OPEN: False}


def test_mistake_fixed_through_copy_disappears(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    assert len(_mistakes(api, auth)) == 1

    derived = api.post(
        f"/tests/{test_id}/retake",
        json={"question_ids": [choice.id]},
        headers=auth,
    ).json()
    derived_question = question_rows(session, derived["test_id"])[0]
    _submit(
        api,
        auth,
        derived["test_id"],
        [{"question_id": derived_question.id, "selected_index": 0}],
    )

    assert _mistakes(api, auth) == []


def test_later_failure_on_copy_is_latest_mistake(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 0}])
    derived = api.post(
        f"/tests/{test_id}/retake",
        json={"question_ids": [choice.id]},
        headers=auth,
    ).json()
    derived_question = question_rows(session, derived["test_id"])[0]
    latest = _submit(
        api,
        auth,
        derived["test_id"],
        [{"question_id": derived_question.id, "selected_index": 1}],
    )

    body = _mistakes(api, auth)
    assert len(body) == 1
    mistake = body[0]["mistakes"][0]
    assert mistake["question_id"] == choice.id
    assert mistake["last_attempt_id"] == latest
    assert mistake["wrong_attempts"] == 1


def test_repeated_failure_counts_across_copies(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    derived = api.post(
        f"/tests/{test_id}/retake",
        json={"question_ids": [choice.id]},
        headers=auth,
    ).json()
    derived_question = question_rows(session, derived["test_id"])[0]
    latest = _submit(
        api,
        auth,
        derived["test_id"],
        [{"question_id": derived_question.id, "selected_index": 1}],
    )

    body = _mistakes(api, auth)
    assert len(body) == 1
    assert len(body[0]["mistakes"]) == 1
    mistake = body[0]["mistakes"][0]
    assert mistake["question_id"] == choice.id
    assert mistake["last_attempt_id"] == latest
    assert mistake["wrong_attempts"] == 2


# --- Изоляция и удаление --------------------------------------------------


def test_other_user_answers_do_not_touch_card(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])

    # Второй пользователь не может сдать чужой тест.
    response = api.post(
        f"/tests/{test_id}/attempts",
        json={"answers": [{"question_id": choice.id, "selected_index": 0}]},
        headers=other_auth,
    )
    assert response.status_code == 404
    assert len(_cards(session)) == 1
    assert len(_events(session)) == 1


def test_deleting_material_removes_due_cards(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}])
    _make_due(session)
    assert len(_due(api, auth)) == 1

    response = api.delete(f"/materials/{material['id']}", headers=auth)

    assert response.status_code == 204
    assert _due(api, auth) == []
    assert _mistakes(api, auth) == []
