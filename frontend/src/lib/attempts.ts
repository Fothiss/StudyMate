import type {
  Attempt,
  AttemptDetail,
  AttemptQuestion,
  MaterialMistakes,
  Mistake,
} from "@/lib/api";

/** Сводка прогресса по одному материалу. */
export type ProgressEntry = {
  materialId: string;
  materialTitle: string;
  attemptCount: number;
  /** Счёт последней попытки; `null`, если в её тесте не было тестовых вопросов. */
  latest: { correct: number; total: number } | null;
};

/** Строка разбора попытки: всё, что нужно показать по одному вопросу. */
export type BreakdownRow = {
  position: number;
  questionId: string;
  type: "choice" | "open";
  text: string;
  options: string[];
  /** Отвечен ли вопрос: у тестового — выбран вариант, у открытого — есть текст. */
  answered: boolean;
  /** Ответ пользователя в готовом для показа виде. */
  given: string | null;
  /** Правильный вариант — только у тестового вопроса. */
  correct: string | null;
  /** Эталон открытого вопроса. */
  reference: string | null;
  /** Верность тестового ответа; `null`, если не отвечен или вопрос открытый. */
  isCorrect: boolean | null;
  score: number | null;
  feedback: string | null;
  /** Открытый ответ без сохранённой оценки: его ещё не проверяли. */
  unchecked: boolean;
};

type Group = {
  entry: ProgressEntry;
  latestAt: string;
};

/** Счёт по тестовым вопросам; у теста без них счёта нет, а не «0 из 0». */
function choiceScore(attempt: Attempt): ProgressEntry["latest"] {
  if (attempt.choice_total === 0) {
    return null;
  }
  return { correct: attempt.choice_correct, total: attempt.choice_total };
}

/**
 * Собирает сводку по материалам из истории попыток.
 *
 * Материал попадает в сводку только через свою попытку, поэтому материал без
 * прохождений в ней не появляется. Счёта последней попытки достаточно: полная
 * история лежит рядом, в списке попыток.
 */
export function summarizeProgress(attempts: Attempt[]): ProgressEntry[] {
  const groups = new Map<string, Group>();

  for (const attempt of attempts) {
    const group = groups.get(attempt.material_id);
    if (group === undefined) {
      groups.set(attempt.material_id, {
        entry: {
          materialId: attempt.material_id,
          materialTitle: attempt.material_title,
          attemptCount: 1,
          latest: choiceScore(attempt),
        },
        latestAt: attempt.created_at,
      });
      continue;
    }

    group.entry.attemptCount += 1;
    if (attempt.created_at > group.latestAt) {
      group.latestAt = attempt.created_at;
      group.entry.latest = choiceScore(attempt);
    }
  }

  return [...groups.values()].map((group) => group.entry);
}

/** Строка разбора для тестового вопроса. */
function choiceRow(question: AttemptQuestion, position: number): BreakdownRow {
  const selected = question.selected_index;
  const answered =
    selected !== null && selected >= 0 && selected < question.options.length;

  return {
    position,
    questionId: question.question_id,
    type: "choice",
    text: question.text,
    options: question.options,
    answered,
    given: answered && selected !== null ? question.options[selected] : null,
    correct:
      question.correct_index === null
        ? null
        : (question.options[question.correct_index] ?? null),
    reference: null,
    isCorrect: answered ? question.is_correct === true : null,
    score: null,
    feedback: null,
    unchecked: false,
  };
}

/** Строка разбора для открытого вопроса: эталон и сохранённая оценка модели. */
function openRow(question: AttemptQuestion, position: number): BreakdownRow {
  const given = (question.answer_text ?? "").trim();

  return {
    position,
    questionId: question.question_id,
    type: "open",
    text: question.text,
    options: [],
    answered: given.length > 0,
    given: given.length > 0 ? given : null,
    correct: null,
    reference: question.reference,
    isCorrect: null,
    score: question.llm_score,
    feedback: question.llm_feedback,
    unchecked: question.llm_score === null,
  };
}

/**
 * Разбирает попытку на строки в порядке вопросов теста.
 *
 * Неотвеченный вопрос остаётся в разборе: пропуск — это тоже ответ, и
 * пользователь должен видеть, что именно он не заполнил.
 */
export function buildBreakdownRows(detail: AttemptDetail): BreakdownRow[] {
  return detail.questions.map((question, position) =>
    question.type === "choice" ? choiceRow(question, position) : openRow(question, position),
  );
}

/** Есть ли в попытке открытые ответы, которые ещё не проверяли. */
export function hasUncheckedOpenAnswers(detail: AttemptDetail): boolean {
  return detail.questions.some(
    (question) => question.type === "open" && question.llm_score === null,
  );
}

/**
 * Порог, ниже которого открытый ответ считается ошибкой.
 *
 * Должен совпадать с `OPEN_MISTAKE_THRESHOLD` на backend: иначе клиент предложит
 * повторить не те вопросы, которые сервер считает ошибками.
 */
export const OPEN_MISTAKE_THRESHOLD = 60;

/**
 * Вопросы попытки, которые провалены: неверный тестовый ответ или открытый
 * ответ с оценкой ниже порога.
 *
 * Неотвеченный тестовый вопрос уже сохранён как неверный, поэтому попадает в
 * список. Неоценённый открытый ответ ошибкой не считается — судить не о чем.
 */
export function failedQuestionIds(detail: AttemptDetail): string[] {
  return detail.questions
    .filter((question) =>
      question.type === "choice"
        ? question.is_correct === false
        : question.llm_score !== null && question.llm_score < OPEN_MISTAKE_THRESHOLD,
    )
    .map((question) => question.question_id);
}

/**
 * Счёт по тестовым вопросам словами. Отдельная функция нужна, чтобы «0 из 0»
 * не выдавался за результат: у теста без тестовых вопросов счёта нет.
 */
export function describeChoiceScore(
  score: { correct: number; total: number } | null,
): string {
  if (score === null) {
    return "тестовых вопросов не было";
  }
  return `${score.correct} из ${score.total}`;
}

/** Строка ошибки, готовая к показу: ответ, правильный вариант и число промахов. */
export type MistakeRow = {
  questionId: string;
  type: "choice" | "open";
  text: string;
  given: string | null;
  answered: boolean;
  /** Правильный вариант — только у тестового вопроса. */
  correct: string | null;
  reference: string | null;
  wrongAttempts: number;
  lastAttemptId: string;
};

/** Готовит ошибку к показу, не полагаясь на согласованность полей ответа. */
export function buildMistakeRow(mistake: Mistake): MistakeRow {
  const given = mistake.answered ? mistake.given : null;
  const correct =
    mistake.correct_index === null
      ? null
      : (mistake.options[mistake.correct_index] ?? null);

  return {
    questionId: mistake.question_id,
    type: mistake.type,
    text: mistake.text,
    given,
    answered: given !== null,
    correct,
    reference: mistake.reference,
    wrongAttempts: mistake.wrong_attempts,
    lastAttemptId: mistake.last_attempt_id,
  };
}

/** Подпись числа промахов: 1 промах, 2 промаха, 5 промахов. */
export function describeWrongAttempts(count: number): string {
  const mod10 = count % 10;
  const mod100 = count % 100;

  if (mod10 === 1 && mod100 !== 11) {
    return `${count} промах`;
  }
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) {
    return `${count} промаха`;
  }
  return `${count} промахов`;
}

/** Сколько всего ошибок во всех материалах. */
export function countMistakes(groups: MaterialMistakes[]): number {
  return groups.reduce((total, group) => total + group.mistakes.length, 0);
}
