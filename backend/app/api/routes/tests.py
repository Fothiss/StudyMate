"""Чтение сохранённого теста и повторение без новой генерации.

Сдача живёт в `attempts.py`: здесь только чтение теста и создание его копии из
подмножества вопросов.
"""

from fastapi import APIRouter, HTTPException, status

from app.dependencies.security import CurrentUser
from app.dependencies.services import TestServiceDep
from app.schemas.quiz import RetakeRequest, TestRead
from app.services.tests import (
    InvalidQuestionSelection,
    TestNotFound,
    build_test_read,
)

router = APIRouter(prefix="/tests", tags=["tests"])


@router.get(
    "/{test_id}",
    response_model=TestRead,
    summary="Чтение сохранённого теста",
)
def read_test(
    test_id: str,
    service: TestServiceDep,
    current_user: CurrentUser,
) -> TestRead:
    """Отдаёт сохранённый тест в том же виде, что и генерация.

    Правильные варианты и эталоны не попадают в ответ: до сдачи клиент не
    должен знать ответы. Модель не вызывается.
    """
    test = service.get(current_user, test_id)
    if test is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test not found",
        )
    return build_test_read(test)


@router.post(
    "/{test_id}/retake",
    response_model=TestRead,
    summary="Тест из выбранных вопросов",
)
def retake_test(
    test_id: str,
    payload: RetakeRequest,
    service: TestServiceDep,
    current_user: CurrentUser,
) -> TestRead:
    """Создаёт независимый тест из подмножества вопросов сохранённого теста.

    Порядок вопросов берётся из исходного теста, исходный тест не меняется,
    модель не вызывается.
    """
    try:
        test = service.retake(current_user, test_id, payload.question_ids)
    except TestNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test not found",
        ) from error
    except InvalidQuestionSelection as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    return build_test_read(test)
