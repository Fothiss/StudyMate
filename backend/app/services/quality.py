"""Качество ответа для повторения: одна граница ошибки для разбора и SM-2.

Чистый модуль: не обращается к базе и модели, поэтому правило проверяется
тестами напрямую. Оценка ниже порога считается ошибкой и провалом повторения.
"""

from app.models.answer import Answer
from app.models.question import QUESTION_CHOICE

#: Качество ниже этой границы — ошибка и провал повторения.
QUALITY_FAIL_THRESHOLD = 3
#: Качество верного тестового ответа.
CHOICE_CORRECT_QUALITY = 4
#: Качество неверного тестового ответа.
CHOICE_WRONG_QUALITY = 2
#: Качество неотвеченного тестового вопроса.
CHOICE_UNANSWERED_QUALITY = 0


def answer_quality(answer: Answer) -> int | None:
    """Качество повторения для ответа; у неоценённого открытого ответа его нет.

    Тестовый верный ответ даёт 4, неверный — 2, пропущенный — 0. Открытый
    ответ изначально не имеет качества: оно появляется только после проверки
    модели и равно сохранённой оценке 0–5.
    """
    if answer.question.type == QUESTION_CHOICE:
        if answer.is_correct_auto is True:
            return CHOICE_CORRECT_QUALITY
        if answer.selected_option_id is None:
            return CHOICE_UNANSWERED_QUALITY
        return CHOICE_WRONG_QUALITY
    if answer.llm_score is None:
        return None
    return answer.llm_score


def is_mistake(answer: Answer) -> bool:
    """Ответ считается ошибкой, если его качество ниже порога.

    Неоценённый открытый ответ качества не имеет и ошибкой не считается.
    """
    quality = answer_quality(answer)
    return quality is not None and quality < QUALITY_FAIL_THRESHOLD
