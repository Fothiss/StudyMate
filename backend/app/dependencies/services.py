"""Сервисы как зависимости FastAPI.

Провайдеры только собирают объект: ни условий, ни запросов, ни чтения настроек.
"""

from typing import Annotated

from fastapi import Depends

from app.dependencies.repositories import (
    AttemptRepo,
    MaterialRepo,
    ReviewRepo,
    TestRepo,
    UserRepo,
)
from app.services.ai import AIService
from app.services.attempts import AttemptService
from app.services.materials import MaterialService
from app.services.reviews import ReviewService
from app.services.tests import TestService
from app.services.users import AccountService


def get_account_service(users: UserRepo) -> AccountService:
    return AccountService(users)


AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]


def get_ai_service() -> AIService:
    return AIService()


AIServiceDep = Annotated[AIService, Depends(get_ai_service)]


def get_material_service(
    materials: MaterialRepo,
    tests: TestRepo,
    ai: AIServiceDep,
) -> MaterialService:
    return MaterialService(materials, tests, ai)


MaterialServiceDep = Annotated[MaterialService, Depends(get_material_service)]


def get_review_service(
    reviews: ReviewRepo,
    materials: MaterialRepo,
) -> ReviewService:
    return ReviewService(reviews, materials)


ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]


def get_attempt_service(
    attempts: AttemptRepo,
    tests: TestRepo,
    ai: AIServiceDep,
    reviews: ReviewServiceDep,
) -> AttemptService:
    return AttemptService(attempts, tests, ai, reviews)


AttemptServiceDep = Annotated[AttemptService, Depends(get_attempt_service)]


def get_test_service(tests: TestRepo) -> TestService:
    return TestService(tests)


TestServiceDep = Annotated[TestService, Depends(get_test_service)]
