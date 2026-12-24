import { describe, expect, it } from "vitest";

import type { Attempt, AttemptDetail, AttemptQuestion, Mistake } from "@/lib/api";
import {
  buildBreakdownRows,
  buildMistakeRow,
  describeWrongAttempts,
  failedQuestionIds,
  hasUncheckedOpenAnswers,
  summarizeProgress,
} from "@/lib/attempts";

/** Попытка с предсказуемыми полями: важны только материал, время и счёт. */
function attempt(overrides: Partial<Attempt> = {}): Attempt {
  return {
    id: "attempt-1",
    test_id: "test-1",
    material_id: "material-1",
    material_title: "Конспект",
    status: "submitted",
    choice_correct: 1,
    choice_total: 1,
    origin: "generated",
    created_at: "2026-11-25T10:00:00",
    checked_at: null,
    ...overrides,
  };
}

describe("summarizeProgress", () => {
  it("не показывает материал без попыток", () => {
    const summary = summarizeProgress([attempt({ material_id: "material-1" })]);

    expect(summary).toHaveLength(1);
    expect(summary[0].materialId).toBe("material-1");
  });

  it("считает попытки материала и берёт счёт последней", () => {
    const summary = summarizeProgress([
      attempt({
        id: "early",
        created_at: "2026-11-24T09:00:00",
        choice_correct: 0,
        choice_total: 2,
      }),
      attempt({
        id: "late",
        created_at: "2026-11-25T11:00:00",
        choice_correct: 2,
        choice_total: 2,
      }),
    ]);

    expect(summary).toEqual([
      {
        materialId: "material-1",
        materialTitle: "Конспект",
        attemptCount: 2,
        latest: { correct: 2, total: 2 },
      },
    ]);
  });

  it("не подставляет нулевой счёт тесту без тестовых вопросов", () => {
    const summary = summarizeProgress([
      attempt({ choice_correct: 0, choice_total: 0 }),
    ]);

    expect(summary[0].latest).toBeNull();
  });

  it("ведёт отдельную строку на каждый материал", () => {
    const summary = summarizeProgress([
      attempt({ id: "a", material_id: "material-1", material_title: "Конспект" }),
      attempt({ id: "b", material_id: "material-2", material_title: "Лекция" }),
    ]);

    expect(summary.map((entry) => entry.materialId)).toEqual([
      "material-1",
      "material-2",
    ]);
    expect(summary.map((entry) => entry.attemptCount)).toEqual([1, 1]);
  });

  it("не учитывает сессии повторения в сводке", () => {
    const summary = summarizeProgress([
      attempt({
        id: "practice",
        origin: "generated",
        choice_correct: 1,
        choice_total: 2,
      }),
      attempt({
        id: "review",
        origin: "review",
        created_at: "2026-12-01T10:00:00",
        choice_correct: 1,
        choice_total: 1,
      }),
    ]);

    expect(summary).toEqual([
      {
        materialId: "material-1",
        materialTitle: "Конспект",
        attemptCount: 1,
        latest: { correct: 1, total: 2 },
      },
    ]);
  });
});

/** Вопрос разбора с предсказуемыми полями. */
function question(overrides: Partial<AttemptQuestion> = {}): AttemptQuestion {
  return {
    question_id: "question-1",
    type: "choice",
    text: "Что запасает энергию?",
    options: ["Глюкоза", "Кислород", "Вода"],
    correct_index: 0,
    selected_index: null,
    answer_text: null,
    reference: null,
    is_correct: null,
    llm_score: null,
    llm_feedback: null,
    is_mistake: false,
    ...overrides,
  };
}

function detail(questions: AttemptQuestion[]): AttemptDetail {
  return {
    ...attempt({ status: "checked" }),
    summary: ["Краткое содержание"],
    questions,
  };
}

describe("buildBreakdownRows", () => {
  it("показывает неотвеченный тестовый вопрос, а не пропускает его", () => {
    const [row] = buildBreakdownRows(detail([question({ is_correct: false })]));

    expect(row.answered).toBe(false);
    expect(row.given).toBeNull();
    expect(row.isCorrect).toBeNull();
    expect(row.correct).toBe("Глюкоза");
  });

  it("показывает выбранный вариант и верность ответа", () => {
    const [row] = buildBreakdownRows(
      detail([question({ selected_index: 1, is_correct: false })]),
    );

    expect(row.answered).toBe(true);
    expect(row.given).toBe("Кислород");
    expect(row.isCorrect).toBe(false);
  });

  it("помечает открытый ответ без оценки как непроверенный", () => {
    const [row] = buildBreakdownRows(
      detail([
        question({
          type: "open",
          options: [],
          correct_index: null,
          answer_text: "Фотосинтез",
          reference: "Эталон",
        }),
      ]),
    );

    expect(row.unchecked).toBe(true);
    expect(row.answered).toBe(true);
    expect(row.given).toBe("Фотосинтез");
    expect(row.reference).toBe("Эталон");
    expect(row.score).toBeNull();
    expect(hasUncheckedOpenAnswers(detail([
      question({ type: "open", options: [], correct_index: null, answer_text: "Фотосинтез" }),
    ]))).toBe(true);
  });

  it("отдаёт балл и фидбек проверенного открытого ответа", () => {
    const [row] = buildBreakdownRows(
      detail([
        question({
          type: "open",
          options: [],
          correct_index: null,
          answer_text: "Фотосинтез",
          llm_score: 4,
          llm_feedback: "Смысл передан верно",
        }),
      ]),
    );

    expect(row.unchecked).toBe(false);
    expect(row.score).toBe(4);
    expect(row.feedback).toBe("Смысл передан верно");
  });

  it("считает неотвеченный открытый вопрос неотвеченным", () => {
    const [row] = buildBreakdownRows(
      detail([
        question({
          type: "open",
          options: [],
          correct_index: null,
          answer_text: "   ",
          llm_score: 0,
          llm_feedback: "Ответ не дан",
        }),
      ]),
    );

    expect(row.answered).toBe(false);
    expect(row.given).toBeNull();
    expect(row.unchecked).toBe(false);
  });
});

/** Ошибка с предсказуемыми полями. */
function mistake(overrides: Partial<Mistake> = {}): Mistake {
  return {
    question_id: "question-1",
    type: "choice",
    text: "Что запасает энергию?",
    options: ["Глюкоза", "Кислород", "Вода"],
    correct_index: 0,
    reference: null,
    given: "Кислород",
    answered: true,
    wrong_attempts: 1,
    last_attempt_id: "attempt-1",
    last_wrong_at: "2026-11-25T10:00:00",
    ...overrides,
  };
}

describe("buildMistakeRow", () => {
  it("показывает выбранный вариант и правильный ответ", () => {
    const row = buildMistakeRow(mistake());

    expect(row.given).toBe("Кислород");
    expect(row.answered).toBe(true);
    expect(row.correct).toBe("Глюкоза");
    expect(row.reference).toBeNull();
    expect(row.wrongAttempts).toBe(1);
  });

  it("помечает неотвеченный вопрос, даже если текст ответа пустой", () => {
    const row = buildMistakeRow(mistake({ given: null, answered: false }));

    expect(row.answered).toBe(false);
    expect(row.given).toBeNull();
  });

  it("отдаёт эталон открытого вопроса вместо правильного варианта", () => {
    const row = buildMistakeRow(
      mistake({
        type: "open",
        options: [],
        correct_index: null,
        reference: "Процесс превращения света в энергию",
        given: "Фотосинтез",
        wrong_attempts: 2,
      }),
    );

    expect(row.correct).toBeNull();
    expect(row.reference).toBe("Процесс превращения света в энергию");
    expect(row.given).toBe("Фотосинтез");
    expect(row.wrongAttempts).toBe(2);
  });
});

describe("failedQuestionIds", () => {
  it("берёт вопросы, помеченные ошибкой", () => {
    const ids = failedQuestionIds(
      detail([
        question({ question_id: "wrong", is_mistake: true }),
        question({ question_id: "right", is_mistake: false }),
      ]),
    );

    expect(ids).toEqual(["wrong"]);
  });

  it("не считает ошибкой неоценённый открытый ответ", () => {
    const ids = failedQuestionIds(
      detail([
        question({
          question_id: "pending",
          type: "open",
          options: [],
          correct_index: null,
          llm_score: null,
          is_mistake: false,
        }),
      ]),
    );

    expect(ids).toEqual([]);
  });

  it("считает неотвеченный тестовый вопрос ошибкой, если так решил сервер", () => {
    const ids = failedQuestionIds(
      detail([
        question({ question_id: "skipped", is_correct: false, is_mistake: true }),
      ]),
    );

    expect(ids).toEqual(["skipped"]);
  });
});

describe("describeWrongAttempts", () => {
  it("склоняет число промахов", () => {
    expect(describeWrongAttempts(1)).toBe("1 промах");
    expect(describeWrongAttempts(2)).toBe("2 промаха");
    expect(describeWrongAttempts(5)).toBe("5 промахов");
    expect(describeWrongAttempts(11)).toBe("11 промахов");
    expect(describeWrongAttempts(21)).toBe("21 промах");
  });
});

