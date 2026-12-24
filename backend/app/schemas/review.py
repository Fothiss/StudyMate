"""Pydantic-схемы повторения: просроченные карточки и запуск сессии."""

from pydantic import BaseModel, Field


class DueReviewGroupRead(BaseModel):
    """Просроченные карточки одного материала."""

    material_id: str = Field(description="Материал, по которому есть просроченные карточки")
    material_title: str = Field(description="Название материала")
    due_count: int = Field(description="Сколько карточек материала просрочено")


class ReviewSessionRequest(BaseModel):
    """Запрос сессии повторения по одному материалу."""

    material_id: str = Field(min_length=1, description="Материал, для которого собрать сессию")
