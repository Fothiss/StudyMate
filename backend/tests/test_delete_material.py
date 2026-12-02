"""Удаление материала: запись, каскад связанных строк и файл на диске."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.answer import Answer
from app.models.attempt import Attempt
from app.models.material import Material
from app.models.question import ClosedQuestionOption, OpenQuestionRubric, Question
from app.models.test import Test
from app.repositories.materials import MaterialRepository
from app.repositories.tests import TestRepository
from app.services.gigachat import QuizGenerationError
from app.services.materials import MaterialService
from app.services.storage import material_directory
from tests.helpers import (
    FakeAI,
    generate_test,
    make_material,
    make_user,
    question_rows,
    store_test,
    upload_material,
)


def _delete(api: TestClient, headers: dict[str, str], material_id: str) -> Any:
    return api.delete(f"/materials/{material_id}", headers=headers)


def _count(session: Session, model: type[object]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def test_delete_returns_204_and_hides_material(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
) -> None:
    material_id = str(material["id"])

    response = _delete(api, auth, material_id)

    assert response.status_code == 204
    assert api.get("/materials", headers=auth).json() == []
    assert api.get(f"/materials/{material_id}", headers=auth).status_code == 404


def test_delete_cascades_tests_attempts_and_answers(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    material_id = str(material["id"])
    generated = generate_test(api, auth, material_id)
    test_id = generated["test_id"]
    choice = next(
        question for question in generated["questions"] if question["kind"] == "choice"
    )
    attempt = api.post(
        f"/tests/{test_id}/attempts",
        json={"answers": [{"question_id": choice["question_id"], "selected_index": 0}]},
        headers=auth,
    )
    assert attempt.status_code == 201

    assert _delete(api, auth, material_id).status_code == 204

    for model in (
        Material,
        Test,
        Question,
        ClosedQuestionOption,
        OpenQuestionRubric,
        Attempt,
        Answer,
    ):
        assert _count(session, model) == 0, model.__name__
    # История попыток и файл материала тоже больше не видны.
    assert api.get("/attempts", headers=auth).json() == []
    assert not material_directory(material_id).exists()


def test_delete_foreign_material_is_404_and_keeps_it(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
) -> None:
    material_id = str(material["id"])

    assert _delete(api, other_auth, material_id).status_code == 404

    assert api.get(f"/materials/{material_id}", headers=auth).status_code == 200
    assert material_directory(material_id).exists()


def test_repeated_delete_is_404(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
) -> None:
    material_id = str(material["id"])

    assert _delete(api, auth, material_id).status_code == 204
    assert _delete(api, auth, material_id).status_code == 404


def test_delete_unknown_material_is_404(api: TestClient, auth: dict[str, str]) -> None:
    assert _delete(api, auth, "missing-material").status_code == 404


def test_delete_does_not_need_model(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
) -> None:
    fake_ai.error = QuizGenerationError("model is offline")

    assert _delete(api, auth, str(material["id"])).status_code == 204


def test_delete_keeps_other_materials(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
) -> None:
    first_id = str(material["id"])
    second = upload_material(api, auth, title="Второй конспект")

    assert _delete(api, auth, first_id).status_code == 204

    remaining = api.get("/materials", headers=auth).json()
    assert [stored["id"] for stored in remaining] == [second["id"]]
    assert not material_directory(first_id).exists()
    assert material_directory(str(second["id"])).exists()


def test_service_delete_removes_rows_and_directory(
    session: Session,
    workdir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "storage_dir", workdir / "storage")
    owner = make_user(session, "owner")
    material = make_material(session, owner)
    test = store_test(session, owner, material)
    attempt = Attempt(user_id=owner.id, test_id=test.id, choice_correct=0, choice_total=1)
    for question in question_rows(session, test.id):
        attempt.answers.append(Answer(question=question))
    session.add(attempt)
    session.commit()
    directory = material_directory(material.id)
    directory.mkdir(parents=True)
    (directory / "guide.pdf").write_bytes(b"%PDF-1.4")
    service = MaterialService(
        MaterialRepository(session), TestRepository(session), FakeAI()
    )

    assert service.delete(owner, material.id) is True

    assert session.get(Material, material.id) is None
    for model in (
        Test,
        Question,
        ClosedQuestionOption,
        OpenQuestionRubric,
        Attempt,
        Answer,
    ):
        assert _count(session, model) == 0, model.__name__
    assert not directory.exists()


def test_service_delete_unknown_returns_false(
    session: Session,
    workdir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "storage_dir", workdir / "storage")
    service = MaterialService(
        MaterialRepository(session), TestRepository(session), FakeAI()
    )

    assert service.delete(make_user(session, "owner"), "missing-material") is False
