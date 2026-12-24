"""Разбор ошибок: группировка по материалам и вердикт по последнему ответу."""

import time
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.question import QUESTION_CHOICE, QUESTION_OPEN, Question
from app.models.user import User
from app.repositories.attempts import AttemptRepository
from app.repositories.materials import MaterialRepository
from app.repositories.reviews import ReviewRepository
from app.repositories.tests import TestRepository
from app.schemas.quiz import ChoiceQuestion, OpenQuestion, Quiz
from app.schemas.quiz_check import AnswerEvaluation
from app.services.attempts import AttemptService
from app.services.gigachat import QuizGenerationError
from app.services.reviews import ReviewService
from tests.helpers import FakeAI, generate_test, question_rows

OPEN_TEXT = "Фотосинтез превращает свет в химическую энергию"


def _quiz(choice_count: int = 1, open_count: int = 1) -> Quiz:
    """Тест нужного состава с предсказуемыми текстами."""
    questions: list[ChoiceQuestion | OpenQuestion] = []
    for number in range(choice_count):
        questions.append(
            ChoiceQuestion(
                kind="choice",
                text=f"Тестовый вопрос {number}",
                options=["Верно", "Неверно"],
                correct_index=0,
            )
        )
    for number in range(open_count):
        questions.append(
            OpenQuestion(
                kind="open",
                text=f"Открытый вопрос {number}",
                reference=f"Эталон {number}",
            )
        )
    return Quiz(summary=["Кратко"], questions=questions)


def _questions(session: Session, test_id: str) -> dict[str, Question]:
    """Вопросы теста по типу."""
    return {question.type: question for question in question_rows(session, test_id)}


def _submit(
    api: TestClient,
    headers: dict[str, str],
    test_id: str,
    answers: list[dict[str, Any]],
) -> dict[str, Any]:
    """Сдаёт тест и возвращает тело ответа."""
    response = api.post(
        f"/tests/{test_id}/attempts", json={"answers": answers}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


def _mistakes(api: TestClient, headers: dict[str, str]) -> list[dict[str, Any]]:
    """Читает разбор ошибок."""
    response = api.get("/review/mistakes", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_mistakes_are_grouped_with_answers_and_references(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz()
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    questions = _questions(session, test_id)
    attempt_id = _submit(
        api,
        auth,
        test_id,
        [
            {"question_id": questions[QUESTION_CHOICE].id, "selected_index": 1},
            {
                "question_id": questions[QUESTION_OPEN].id,
                "answer_text": "Неполный ответ",
            },
        ],
    )["attempt_id"]
    fake_ai.evaluations = [AnswerEvaluation(score=2, feedback="Мало")]
    assert api.post(f"/attempts/{attempt_id}/check", headers=auth).status_code == 200

    body = _mistakes(api, auth)

    assert len(body) == 1
    group = body[0]
    assert group["material_id"] == material["id"]
    assert group["material_title"] == "Конспект"
    assert [mistake["type"] for mistake in group["mistakes"]] == [
        QUESTION_CHOICE,
        QUESTION_OPEN,
    ]

    choice, opened = group["mistakes"]
    assert choice["text"] == "Тестовый вопрос 0"
    assert choice["options"] == ["Верно", "Неверно"]
    assert choice["given"] == "Неверно"
    assert choice["answered"] is True
    assert choice["correct_index"] == 0
    assert choice["reference"] is None
    assert choice["wrong_attempts"] == 1
    assert choice["last_attempt_id"] == attempt_id

    assert opened["text"] == "Открытый вопрос 0"
    assert opened["options"] == []
    assert opened["correct_index"] is None
    assert opened["reference"] == "Эталон 0"
    assert opened["given"] == "Неполный ответ"
    assert opened["answered"] is True
    assert opened["wrong_attempts"] == 1


def test_unanswered_choice_is_a_mistake(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(open_count=0)
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    _submit(api, auth, test_id, [])

    body = _mistakes(api, auth)

    assert len(body) == 1
    mistake = body[0]["mistakes"][0]
    assert mistake["answered"] is False
    assert mistake["given"] is None
    assert mistake["correct_index"] == 0
    assert mistake["wrong_attempts"] == 1


def test_unevaluated_open_answer_is_not_a_mistake(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(choice_count=0)
    test_id = generate_test(
        api, auth, str(material["id"]), choice_count=0, open_count=1
    )["test_id"]
    questions = _questions(session, test_id)
    _submit(
        api,
        auth,
        test_id,
        [{"question_id": questions[QUESTION_OPEN].id, "answer_text": OPEN_TEXT}],
    )

    assert _mistakes(api, auth) == []


def test_fixed_mistake_disappears(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(open_count=0)
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]

    _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )
    _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 0}]
    )

    assert _mistakes(api, auth) == []


def test_repeated_failure_is_reported_once_with_count(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(open_count=0)
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]

    first = _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )["attempt_id"]
    time.sleep(0.01)
    second = _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )["attempt_id"]

    body = _mistakes(api, auth)

    assert len(body) == 1
    mistakes = body[0]["mistakes"]
    assert len(mistakes) == 1
    assert mistakes[0]["wrong_attempts"] == 2
    assert mistakes[0]["last_attempt_id"] == second
    assert mistakes[0]["last_attempt_id"] != first


def test_mistakes_are_isolated_between_users(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(open_count=0)
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )

    assert _mistakes(api, auth)
    assert _mistakes(api, other_auth) == []


def test_empty_mistakes(api: TestClient, auth: dict[str, str]) -> None:
    assert _mistakes(api, auth) == []


def test_review_needs_no_model(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(open_count=0)
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )
    fake_ai.error = QuizGenerationError("model is down")

    body = _mistakes(api, auth)

    assert len(body) == 1
    assert fake_ai.evaluate_calls == []


def test_service_uses_latest_answer(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
    session: Session,
) -> None:
    fake_ai.quiz = _quiz(open_count=0)
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    choice = _questions(session, test_id)[QUESTION_CHOICE]
    _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 1}]
    )

    session.rollback()
    user = session.scalar(select(User).where(User.username == "student"))
    assert user is not None
    service = AttemptService(
        AttemptRepository(session),
        TestRepository(session),
        fake_ai,
        ReviewService(ReviewRepository(session), MaterialRepository(session)),
    )
    grouped = service.list_mistakes(user)
    assert len(grouped) == 1
    assert grouped[0].mistakes[0].wrong_attempts == 1

    _submit(
        api, auth, test_id, [{"question_id": choice.id, "selected_index": 0}]
    )

    session.rollback()
    assert service.list_mistakes(user) == []
