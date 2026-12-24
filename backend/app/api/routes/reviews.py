"""Повторение: просроченные карточки и запуск сессий по материалу."""

from fastapi import APIRouter, HTTPException, status

from app.dependencies.security import CurrentUser
from app.dependencies.services import ReviewServiceDep
from app.schemas.quiz import TestRead
from app.schemas.review import DueReviewGroupRead, ReviewSessionRequest
from app.services.reviews import MaterialNotFound, NothingToReview
from app.services.tests import build_test_read

router = APIRouter(prefix="/review", tags=["review"])


@router.get(
    "/due",
    response_model=list[DueReviewGroupRead],
    summary="Просроченные карточки по материалам",
)
def list_due_reviews(
    service: ReviewServiceDep,
    current_user: CurrentUser,
) -> list[DueReviewGroupRead]:
    """Отдаёт просроченные карточки пользователя, сгруппированные по материалу.

    Модель не вызывается: читаются только карточки и материалы.
    """
    return service.list_due(current_user)


@router.post(
    "/sessions",
    response_model=TestRead,
    summary="Сессия повторения по материалу",
)
def create_review_session(
    payload: ReviewSessionRequest,
    service: ReviewServiceDep,
    current_user: CurrentUser,
) -> TestRead:
    """Создаёт тест происхождения `review` из просроченных карточек материала.

    Вопросы копируются, ответы не отдаются, исходные тесты не меняются,
    расписание до сдачи и проверки не сдвигается. Модель не вызывается.
    """
    try:
        test = service.create_session(current_user, payload.material_id)
    except MaterialNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found",
        ) from error
    except NothingToReview as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No cards to review",
        ) from error
    return build_test_read(test)
