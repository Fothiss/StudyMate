"""Попытки прохождения тестов: сдача, проверка открытых ответов, чтение."""

from app.models.answer import Answer
from app.models.attempt import ATTEMPT_CHECKED, ATTEMPT_SUBMITTED, Attempt
from app.models.base import utc_now
from app.models.question import (
    QUESTION_CHOICE,
    QUESTION_OPEN,
    ClosedQuestionOption,
    Question,
)
from app.models.user import User
from app.repositories.attempts import AttemptRepository
from app.repositories.tests import TestRepository
from app.schemas.attempt import AttemptAnswerInput, MaterialMistakesRead, MistakeRead
from app.schemas.quiz_check import OpenAnswer
from app.services.ai import AIService
from app.services.open_answers import grade_open_answers
from app.services.quality import is_mistake
from app.services.reviews import ReviewService


class AttemptService:
    """Сдача сохранённого теста и проверка её открытых ответов.

    Сервис владеет границей транзакции: репозиторий только готовит строки.
    """

    def __init__(
        self,
        attempts: AttemptRepository,
        tests: TestRepository,
        ai: AIService,
        reviews: ReviewService,
    ) -> None:
        self._attempts = attempts
        self._tests = tests
        self._ai = ai
        self._reviews = reviews

    def submit(
        self,
        user: User,
        test_id: str,
        answers: list[AttemptAnswerInput],
    ) -> Attempt | None:
        """Создаёт попытку и оценивает её тестовые вопросы по данным БД.

        Отвеченным считается только индекс в пределах списка вариантов: такой
        ответ нельзя привязать к чужому вопросу, а индекс вне диапазона
        сохраняется как пропуск.
        """
        test = self._tests.get_owned(user.id, test_id)
        if test is None:
            return None

        given = {answer.question_id: answer for answer in answers}
        attempt = Attempt(
            user_id=user.id,
            test_id=test.id,
            status=ATTEMPT_SUBMITTED,
        )

        choice_total = 0
        choice_correct = 0
        for question in test.questions:
            incoming = given.get(question.id)
            if question.type == QUESTION_CHOICE:
                choice_total += 1
                option = _selected_option(question, incoming)
                is_correct = option.is_correct if option is not None else False
                choice_correct += int(is_correct)
                attempt.answers.append(
                    Answer(
                        question=question,
                        selected_option_id=option.id if option is not None else None,
                        is_correct_auto=is_correct,
                    )
                )
                continue

            text = (incoming.answer_text or "").strip() if incoming is not None else ""
            attempt.answers.append(
                Answer(question=question, answer_text=text or None)
            )

        attempt.choice_total = choice_total
        attempt.choice_correct = choice_correct

        try:
            self._attempts.add(attempt)
            for answer in attempt.answers:
                if answer.question.type == QUESTION_CHOICE:
                    self._reviews.record_answer(user.id, answer)
            self._attempts.session.commit()
        except BaseException:
            self._attempts.session.rollback()
            raise
        return attempt

    def check(self, user: User, attempt_id: str) -> Attempt | None:
        """Проверяет открытые ответы по эталонам из БД и сохраняет оценки.

        Эталоны берутся из `open_question_rubrics`, поэтому клиент не может
        подставить выгодный ему ответ-эталон. Пока модель не ответила, в базу
        ничего не пишется: ошибка оставляет попытку в прежнем состоянии.
        """
        attempt = self._attempts.get_owned(user.id, attempt_id)
        if attempt is None:
            return None

        open_answers = [
            answer for answer in attempt.answers if answer.question.type == QUESTION_OPEN
        ]
        payload = [
            OpenAnswer(
                question=answer.question.text,
                reference=answer.question.rubric.reference_answer,
                answer=answer.answer_text or "",
            )
            for answer in open_answers
        ]
        # Текст материала обязателен для генерации, поэтому пустая строка здесь
        # возможна только при ручной правке базы.
        grades = grade_open_answers(attempt.test.material.extracted_text or "", payload, self._ai)

        self._attempts.apply_open_grades(
            open_answers,
            {answer.id: grade for answer, grade in zip(open_answers, grades, strict=True)},
        )
        attempt.status = ATTEMPT_CHECKED
        attempt.checked_at = utc_now()

        try:
            for answer in open_answers:
                self._reviews.record_answer(user.id, answer)
            self._attempts.session.commit()
        except BaseException:
            self._attempts.session.rollback()
            raise
        return attempt

    def list(self, user: User) -> list[Attempt]:
        """Попытки пользователя, новые сверху."""
        return self._attempts.list_for_user(user.id)

    def get(self, user: User, attempt_id: str) -> Attempt | None:
        """Попытка пользователя; чужая неотличима от отсутствующей."""
        return self._attempts.get_owned(user.id, attempt_id)

    def list_mistakes(self, user: User) -> "list[MaterialMistakesRead]":
        """Ошибки пользователя, сгруппированные по материалам.

        Судьба вопроса решается по последнему ответу: если он верный, вопрос в
        список не попадает, поэтому исправленная ошибка исчезает. Промахи по
        истории считаются справочно. Модель не вызывается: читаются уже
        сохранённые верность тестовых ответов и оценки открытых.
        """
        answers = self._attempts.list_answers_for_review(user.id)

        latest: dict[str, Answer] = {}
        failures: dict[str, int] = {}
        for answer in answers:
            root_id = _root_question_id(answer.question)
            latest.setdefault(root_id, answer)
            if is_mistake(answer):
                failures[root_id] = failures.get(root_id, 0) + 1

        groups: dict[str, MaterialMistakesRead] = {}
        for root_id, answer in latest.items():
            if not is_mistake(answer):
                continue
            material = answer.question.test.material
            group = groups.get(material.id)
            if group is None:
                group = MaterialMistakesRead(
                    material_id=material.id,
                    material_title=material.title,
                    mistakes=[],
                )
                groups[material.id] = group
            group.mistakes.append(
                _mistake_view(root_id, answer, failures.get(root_id, 1))
            )

        return list(groups.values())


def _root_question_id(question: Question) -> str:
    """Корневой вопрос — устойчивая личность вопроса и его копий."""
    return question.root_question_id or question.id


def _mistake_view(root_id: str, answer: Answer, wrong_attempts: int) -> MistakeRead:
    """Строка ошибки: данный ответ и правильный вариант либо эталон."""
    question = answer.question
    reference: str | None = None
    correct_index: int | None = None

    if question.type == QUESTION_CHOICE:
        selected = next(
            (
                option
                for option in question.options
                if option.id == answer.selected_option_id
            ),
            None,
        )
        given = selected.text if selected is not None else None
        correct_index = next(
            (
                index
                for index, option in enumerate(question.options)
                if option.is_correct
            ),
            None,
        )
    else:
        text = (answer.answer_text or "").strip()
        given = text or None
        reference = question.rubric.reference_answer if question.rubric else None

    return MistakeRead(
        question_id=root_id,
        type=question.type,
        text=question.text,
        options=[option.text for option in question.options],
        correct_index=correct_index,
        reference=reference,
        given=given,
        answered=given is not None,
        wrong_attempts=wrong_attempts,
        last_attempt_id=answer.attempt_id,
        last_wrong_at=answer.attempt.created_at,
    )


def _selected_option(
    question: Question,
    incoming: AttemptAnswerInput | None,
) -> ClosedQuestionOption | None:
    """Вариант по присланной позиции: индекс вне диапазона — пропуск."""
    if incoming is None or incoming.selected_index is None:
        return None
    if incoming.selected_index >= len(question.options):
        return None
    return question.options[incoming.selected_index]
