"""Pydantic-схемы попыток прохождения теста."""

from datetime import datetime

from pydantic import BaseModel, Field


class AttemptAnswerInput(BaseModel):
    """Ответ пользователя на один вопрос.

    Вопрос адресуется идентификатором, а выбор варианта — его позицией в
    списке вариантов: клиент не получает идентификаторы вариантов и не должен
    ими оперировать. Присланный `correct_index` или эталон сервер не читает —
    верность берётся из БД.
    """

    question_id: str = Field(min_length=1, description="Вопрос, к которому относится ответ")
    selected_index: int | None = Field(
        default=None,
        ge=0,
        description="Позиция выбранного варианта в списке вариантов вопроса",
    )
    answer_text: str | None = Field(default=None, description="Текст ответа на открытый вопрос")


class AttemptSubmitRequest(BaseModel):
    """Тело запроса на сдачу теста.

    Пустой список допустим: сдача без единого ответа всё равно создаёт попытку
    со строкой на каждый вопрос теста.
    """

    answers: list[AttemptAnswerInput] = Field(
        default_factory=list, description="Ответы пользователя"
    )


class AttemptAnswerRead(BaseModel):
    """Сохранённый ответ одного вопроса."""

    question_id: str
    is_correct: bool | None = Field(
        default=None, description="Верность тестового ответа; у открытого вопроса пусто"
    )
    llm_score: int | None = Field(
        default=None, description="Оценка открытого ответа от 0 до 5"
    )
    llm_feedback: str | None = Field(default=None, description="Комментарий проверки")


class AttemptSubmitResponse(BaseModel):
    """Результат сдачи: счёт по тестовым вопросам известен сразу."""

    attempt_id: str
    status: str
    choice_correct: int
    choice_total: int
    answers: list[AttemptAnswerRead]


class CheckedOpenAnswer(BaseModel):
    """Оценка открытого ответа после проверки моделью."""

    question_id: str
    score: int
    feedback: str


class AttemptCheckResponse(BaseModel):
    """Результат проверки открытых ответов попытки."""

    attempt_id: str
    status: str
    answers: list[CheckedOpenAnswer]


class AttemptSummaryRead(BaseModel):
    """Попытка в истории: что проходили и с каким счётом."""

    id: str
    test_id: str
    material_id: str
    material_title: str
    status: str
    choice_correct: int
    choice_total: int
    origin: str = Field(
        description="Происхождение теста: generated, retake или review"
    )
    created_at: datetime
    checked_at: datetime | None


class AttemptQuestionRead(BaseModel):
    """Вопрос теста в разборе попытки: ответ, правильный вариант и оценка."""

    question_id: str
    type: str
    text: str
    options: list[str]
    correct_index: int | None = Field(
        default=None, description="Индекс правильного варианта у тестового вопроса"
    )
    selected_index: int | None = Field(
        default=None, description="Индекс выбранного варианта; пусто, если не отвечен"
    )
    answer_text: str | None = None
    reference: str | None = Field(
        default=None, description="Эталон открытого вопроса; у тестового вопроса пусто"
    )
    is_correct: bool | None = None
    llm_score: int | None = None
    llm_feedback: str | None = None
    is_mistake: bool = Field(
        default=False,
        description="Вопрос считается ошибкой по тем же правилам, что и в списке ошибок",
    )


class AttemptDetailRead(AttemptSummaryRead):
    """Разбор одной попытки: краткое содержание теста и все его вопросы."""

    summary: list[str]
    questions: list[AttemptQuestionRead]


class MistakeRead(BaseModel):
    """Ошибка по вопросу: последний неверный ответ и правильный вариант."""

    question_id: str
    type: str = Field(description="Тип вопроса: choice или open")
    text: str
    options: list[str] = Field(
        default_factory=list, description="Варианты тестового вопроса; у открытого пусто"
    )
    correct_index: int | None = Field(
        default=None, description="Индекс правильного варианта; у открытого пусто"
    )
    reference: str | None = Field(
        default=None, description="Эталон открытого вопроса; у тестового пусто"
    )
    given: str | None = Field(
        default=None, description="Последний ответ: текст варианта или открытый ответ"
    )
    answered: bool = Field(description="Был ли дан ответ на вопрос")
    wrong_attempts: int = Field(description="Сколько попыток ответили на вопрос неверно")
    last_attempt_id: str = Field(description="Попытка с последним ответом на вопрос")
    last_wrong_at: datetime = Field(description="Время последней такой попытки")


class MaterialMistakesRead(BaseModel):
    """Ошибки одного материала: сверху вопросы, проваленные недавно."""

    material_id: str
    material_title: str
    mistakes: list[MistakeRead]
