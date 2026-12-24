"""Качество ответа: единая граница ошибки для разбора и SM-2."""

from app.models.answer import Answer
from app.models.question import QUESTION_CHOICE, QUESTION_OPEN, Question
from app.services.quality import QUALITY_FAIL_THRESHOLD, answer_quality, is_mistake


def _open(score: int | None) -> Answer:
    """Открытый ответ с заданной оценкой модели."""
    return Answer(question=Question(type=QUESTION_OPEN), llm_score=score)


def _choice(*, correct: bool, selected: bool = True) -> Answer:
    """Тестовый ответ: верный, неверный или пропущенный."""
    return Answer(
        question=Question(type=QUESTION_CHOICE),
        is_correct_auto=correct,
        selected_option_id="option-1" if selected else None,
    )


def test_open_answer_uses_its_score() -> None:
    for score in range(0, 6):
        assert answer_quality(_open(score)) == score


def test_unevaluated_open_answer_has_no_quality() -> None:
    assert answer_quality(_open(None)) is None
    assert is_mistake(_open(None)) is False


def test_correct_choice_has_quality_four() -> None:
    assert answer_quality(_choice(correct=True)) == 4
    assert is_mistake(_choice(correct=True)) is False


def test_wrong_choice_has_quality_two() -> None:
    answer = _choice(correct=False, selected=True)

    assert answer_quality(answer) == 2
    assert is_mistake(answer) is True


def test_unanswered_choice_has_quality_zero() -> None:
    answer = _choice(correct=False, selected=False)

    assert answer_quality(answer) == 0
    assert is_mistake(answer) is True


def test_quality_below_threshold_is_a_mistake() -> None:
    assert QUALITY_FAIL_THRESHOLD == 3
    assert is_mistake(_open(2)) is True
    assert is_mistake(_open(3)) is False
