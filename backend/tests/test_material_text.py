"""Чтение извлечённого текста материала и оценка его размера."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.material import Material
from app.services.gigachat import QuizGenerationError
from app.services.pdf import estimate_tokens
from tests.helpers import FakeAI


def _text_url(material: dict[str, object]) -> str:
    return f"/materials/{material['id']}/text"


def test_text_of_own_material_is_returned(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
) -> None:
    response = api.get(_text_url(material), headers=auth)

    assert response.status_code == 200
    body = response.json()
    assert body["text"]
    assert body["tokens"] == estimate_tokens(body["text"])
    assert body["tokens"] > 0


def test_text_matches_stored_extracted_text(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    session: Session,
) -> None:
    stored = session.get(Material, str(material["id"]))
    assert stored is not None

    body = api.get(_text_url(material), headers=auth).json()

    assert body["text"] == stored.extracted_text


def test_foreign_material_text_is_404(
    api: TestClient,
    auth: dict[str, str],
    other_auth: dict[str, str],
    material: dict[str, object],
) -> None:
    response = api.get(_text_url(material), headers=other_auth)

    assert response.status_code == 404
    assert response.json()["detail"] == "Material not found"
    # Чужое чтение ничего не изменило: владелец по-прежнему видит свой текст.
    assert api.get(_text_url(material), headers=auth).status_code == 200


def test_unknown_material_text_is_404(api: TestClient, auth: dict[str, str]) -> None:
    assert api.get("/materials/missing-material/text", headers=auth).status_code == 404


def test_text_without_token_is_401(
    api: TestClient,
    material: dict[str, object],
) -> None:
    assert api.get(_text_url(material)).status_code == 401


def test_reading_text_does_not_need_model(
    api: TestClient,
    auth: dict[str, str],
    material: dict[str, object],
    fake_ai: FakeAI,
) -> None:
    fake_ai.error = QuizGenerationError("model is offline")

    response = api.get(_text_url(material), headers=auth)

    assert response.status_code == 200
    assert response.json()["text"]
