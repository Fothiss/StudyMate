"""Чтение сохранённого теста и повторение без новой генерации.

Тест уже лежит в БД вместе с вариантами и эталонами, поэтому повторение — это
чтение или копирование строк, а не обращение к модели. Правильные ответы и
эталоны наружу не отдаются: чтение теста — ещё не сдача.
"""

from app.models.question import (
    QUESTION_CHOICE,
    ClosedQuestionOption,
    OpenQuestionRubric,
    Question,
)
from app.models.test import TEST_ORIGIN_RETAKE, Test
from app.models.user import User
from app.repositories.tests import TestRepository
from app.schemas.quiz import ChoiceQuestionRead, OpenQuestionRead, TestRead


class TestNotFound(Exception):
    """Тест не найден или принадлежит другому пользователю."""


class InvalidQuestionSelection(Exception):
    """Из выбранных вопросов нельзя собрать производный тест."""


def build_test_read(test: Test) -> TestRead:
    """Ответ API из сохранённого теста: идентификаторы, текст и оболочка вопросов.

    Один и тот же вид используется и после генерации, и при повторном чтении,
    чтобы у клиента не появилось второго контракта на те же данные.
    """
    return TestRead(
        test_id=test.id,
        summary=list(test.summary),
        questions=[_question_view(question) for question in test.questions],
    )


class TestService:
    """Чтение теста пользователя и создание теста из подмножества вопросов.

    Сервис владеет границей транзакции: репозиторий только готовит строки.
    """

    def __init__(self, tests: TestRepository) -> None:
        self._tests = tests

    def get(self, user: User, test_id: str) -> Test | None:
        """Тест пользователя; чужой тест неотличим от отсутствующего."""
        return self._tests.get_owned(user.id, test_id)

    def retake(
        self,
        user: User,
        test_id: str,
        question_ids: list[str],
    ) -> Test:
        """Создаёт независимый тест из выбранных вопросов исходного теста.

        Вопросы копируются вместе с вариантами и эталонами: попытка ссылается
        на тест, поэтому тест неизменяем, а порядок берётся из исходного, а не
        из тела запроса.
        """
        source = self._tests.get_owned(user.id, test_id)
        if source is None:
            raise TestNotFound

        selected = _selected_questions(source, question_ids)
        derived = Test(
            user_id=user.id,
            material_id=source.material_id,
            summary=list(source.summary),
            generation_params={
                "retake_of": source.id,
                "question_ids": [question.id for question in selected],
            },
            origin=TEST_ORIGIN_RETAKE,
        )
        for order_index, question in enumerate(selected):
            derived.questions.append(copy_question(question, order_index))

        try:
            self._tests.add(derived)
            self._tests.session.commit()
        except BaseException:
            self._tests.session.rollback()
            raise
        return derived


def _selected_questions(test: Test, question_ids: list[str]) -> list[Question]:
    """Вопросы теста в его собственном порядке после проверки выбора."""
    if not question_ids:
        raise InvalidQuestionSelection("At least one question must be selected")
    if len(set(question_ids)) != len(question_ids):
        raise InvalidQuestionSelection("Question identifiers must be unique")

    requested = set(question_ids)
    if not requested <= {question.id for question in test.questions}:
        raise InvalidQuestionSelection("Question does not belong to the test")

    return [question for question in test.questions if question.id in requested]


def copy_question(question: Question, order_index: int) -> Question:
    """Копия вопроса с вариантами и эталоном; корень указывает на исходный.

    Копия копии тоже ссылается на корень: личность вопроса не теряется при
    многократном повторении.
    """
    copy = Question(
        type=question.type,
        order_index=order_index,
        text=question.text,
        root_question_id=question.root_question_id or question.id,
    )
    if question.type == QUESTION_CHOICE:
        for option in question.options:
            copy.options.append(
                ClosedQuestionOption(
                    text=option.text,
                    is_correct=option.is_correct,
                    order_index=option.order_index,
                )
            )
        return copy

    if question.rubric is not None:
        copy.rubric = OpenQuestionRubric(
            reference_answer=question.rubric.reference_answer
        )
    return copy


def _question_view(question: Question) -> ChoiceQuestionRead | OpenQuestionRead:
    """Вопрос теста в том виде, в котором его получает клиент."""
    if question.type == QUESTION_CHOICE:
        return ChoiceQuestionRead(
            question_id=question.id,
            text=question.text,
            options=[option.text for option in question.options],
        )
    return OpenQuestionRead(question_id=question.id, text=question.text)
