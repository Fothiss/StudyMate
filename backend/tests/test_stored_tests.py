"""Чтение сохранённого теста и повторение без новой генерации."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.test import Test
from app.schemas.quiz import ChoiceQuestion, Quiz
from app.services.gigachat import QuizGenerationError
from tests.helpers import FakeAI, generate_test, question_rows


def _read(api: TestClient, headers: dict[str, str], test_id: str) -> Any:
    return api.get(f"/tests/{test_id}", headers=headers)


def _retake(
    api: TestClient,
    headers: dict[str, str],
    test_id: str,
    question_ids: list[str],
) -> Any:
    return api.post(
        f"/tests/{test_id}/retake",
        json={"question_ids": question_ids},
        headers=headers,
    )


def _test_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Test)) or 0


def _two_choice_quiz() -> Quiz:
    """Тест из двух тестовых вопросов: нужен, чтобы проверить порядок."""
    return Quiz(
        summary=["Краткое содержание"],
        questions=[
            ChoiceQuestion(
                kind="choice",
                text=f"Вопрос {number}",
                options=["Верный", "Неверный"],
                correct_index=0,
            )
            for number in (1, 2)
        ],
    )


def test_read_returns_questions_without_answers(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    test_id = generated["test_id"]

    response = _read(api, auth, test_id)

    assert response.status_code == 200
    body = response.json()
    assert body["test_id"] == test_id
    assert body["summary"] == generated["summary"]
    assert [question["kind"] for question in body["questions"]] == ["choice", "open"]
    assert [question["question_id"] for question in body["questions"]] == [
        question["question_id"] for question in generated["questions"]
    ]
    for question in body["questions"]:
        assert "correct_index" not in question
        assert "reference" not in question
    assert body["questions"][0]["options"] == ["Глюкозу", "Кислород", "Воду"]


def test_read_keeps_question_order(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]

    body = _read(api, auth, test_id).json()

    assert [question["question_id"] for question in body["questions"]] == [
        question.id for question in question_rows(session, test_id)
    ]


def test_read_other_user_test_is_404(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]

    assert _read(api, other_auth, test_id).status_code == 404


def test_read_unknown_test_is_404(api: TestClient, auth: dict[str, str]) -> None:
    assert _read(api, auth, "missing-test").status_code == 404


def test_read_does_not_call_model(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]
    fake_ai.error = QuizGenerationError("model is offline")

    assert _read(api, auth, test_id).status_code == 200


def test_retake_copies_selected_question(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    test_id = generated["test_id"]
    choice = generated["questions"][0]

    response = _retake(api, auth, test_id, [choice["question_id"]])

    assert response.status_code == 200
    body = response.json()
    assert body["test_id"] != test_id
    assert body["summary"] == generated["summary"]
    assert len(body["questions"]) == 1
    assert body["questions"][0]["kind"] == "choice"
    assert body["questions"][0]["text"] == choice["text"]
    assert body["questions"][0]["options"] == choice["options"]
    assert "correct_index" not in body["questions"][0]

    # Исходный тест не меняется, а производный сохранён отдельной строкой.
    source = _read(api, auth, test_id).json()
    assert len(source["questions"]) == 2
    assert _test_count(session) == 2


def test_retake_copies_answer_data_and_remembers_source(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    test_id = generated["test_id"]
    question_ids = [question["question_id"] for question in generated["questions"]]

    derived_id = _retake(api, auth, test_id, question_ids).json()["test_id"]

    derived = session.get(Test, derived_id)
    assert derived is not None
    assert derived.generation_params == {
        "retake_of": test_id,
        "question_ids": question_ids,
    }
    choice = next(question for question in derived.questions if question.type == "choice")
    assert [option.is_correct for option in choice.options] == [True, False, False]
    assert choice.options[0].text == "Глюкозу"
    opened = next(question for question in derived.questions if question.type == "open")
    assert opened.rubric is not None
    assert opened.rubric.reference_answer.startswith("Процесс превращения")


def test_retake_keeps_source_order(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
) -> None:
    fake_ai.quiz = _two_choice_quiz()
    generated = generate_test(
        api, auth, str(material["id"]), choice_count=2, open_count=0
    )
    test_id = generated["test_id"]
    first, second = generated["questions"]
    assert first["text"] == "Вопрос 1"

    body = _retake(
        api, auth, test_id, [second["question_id"], first["question_id"]]
    ).json()

    assert [question["text"] for question in body["questions"]] == [
        "Вопрос 1",
        "Вопрос 2",
    ]


def test_retake_with_empty_selection_is_rejected(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    test_id = generate_test(api, auth, str(material["id"]))["test_id"]

    response = _retake(api, auth, test_id, [])

    assert response.status_code == 422
    assert _test_count(session) == 1


def test_retake_with_duplicate_is_rejected(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    test_id = generated["test_id"]
    question_id = generated["questions"][0]["question_id"]

    response = _retake(api, auth, test_id, [question_id, question_id])

    assert response.status_code == 422
    assert _test_count(session) == 1


def test_retake_with_question_from_another_test_is_rejected(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    first = generate_test(api, auth, str(material["id"]))
    second = generate_test(api, auth, str(material["id"]))
    foreign_question = second["questions"][0]["question_id"]

    response = _retake(api, auth, first["test_id"], [foreign_question])

    assert response.status_code == 422
    assert _test_count(session) == 2


def test_retake_of_another_user_test_is_404(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    test_id = generated["test_id"]
    question_id = generated["questions"][0]["question_id"]

    response = _retake(api, other_auth, test_id, [question_id])

    assert response.status_code == 404
    assert _test_count(session) == 1


def test_retake_of_unknown_test_is_404(api: TestClient, auth: dict[str, str]) -> None:
    response = _retake(api, auth, "missing-test", ["question"])

    assert response.status_code == 404


def test_retake_does_not_call_model(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    fake_ai.error = QuizGenerationError("model is offline")

    response = _retake(
        api,
        auth,
        generated["test_id"],
        [generated["questions"][0]["question_id"]],
    )

    assert response.status_code == 200


def test_retake_is_submitted_as_a_new_attempt(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
) -> None:
    generated = generate_test(api, auth, str(material["id"]))
    test_id = generated["test_id"]
    choice = generated["questions"][0]

    first = api.post(
        f"/tests/{test_id}/attempts",
        json={"answers": [{"question_id": choice["question_id"], "selected_index": 1}]},
        headers=auth,
    )
    assert first.status_code == 201
    assert first.json()["choice_correct"] == 0

    derived = _retake(api, auth, test_id, [choice["question_id"]]).json()
    derived_question_id = derived["questions"][0]["question_id"]
    second = api.post(
        f"/tests/{derived['test_id']}/attempts",
        json={"answers": [{"question_id": derived_question_id, "selected_index": 0}]},
        headers=auth,
    )

    assert second.status_code == 201
    assert second.json()["choice_total"] == 1
    assert second.json()["choice_correct"] == 1
    attempts = api.get("/attempts", headers=auth).json()
    assert len(attempts) == 2
    assert {attempt["test_id"] for attempt in attempts} == {
        test_id,
        derived["test_id"],
    }
