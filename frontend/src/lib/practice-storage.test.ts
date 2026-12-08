import { beforeEach, describe, expect, it, vi } from "vitest";

import type { GeneratedTest } from "@/lib/api";
import {
  LEGACY_PRACTICE_STORAGE_KEY,
  PRACTICE_STORAGE_KEY,
  clearPractice,
  createDraft,
  loadPractice,
  savePractice,
  summarizePractice,
} from "@/lib/practice-storage";

const storage = new Map<string, string>();

const MATERIAL = { id: "material-1", title: "Конспект" };

function generated(): GeneratedTest {
  return {
    test_id: "test-1",
    summary: ["Краткое содержание"],
    questions: [
      {
        question_id: "question-1",
        kind: "choice",
        text: "Что запасает энергию?",
        options: ["Глюкоза", "Кислород"],
      },
      {
        question_id: "question-2",
        kind: "open",
        text: "Что такое фотосинтез?",
      },
    ],
  };
}

beforeEach(() => {
  storage.clear();
  vi.stubGlobal("window", {
    sessionStorage: {
      getItem: (key: string) => storage.get(key) ?? null,
      setItem: (key: string, value: string) => {
        storage.set(key, value);
      },
      removeItem: (key: string) => {
        storage.delete(key);
      },
    },
  });
});

describe("createDraft", () => {
  it("оставляет вопросы, но не правильные ответы и эталоны", () => {
    const draft = createDraft(generated(), MATERIAL, 2);
    const serialized = JSON.stringify(draft);

    expect(draft.testId).toBe("test-1");
    expect(draft.questions).toHaveLength(2);
    expect(draft.questions[0].text).toBe("Что запасает энергию?");
    // Черновик собирается по полям, а не копированием вопроса: даже если сервер
    // когда-нибудь вернёт ответы, в хранилище они не попадут.
    expect(serialized).not.toContain("correct_index");
    expect(serialized).not.toContain("reference");
  });

  it("не сохраняет результат прохождения", () => {
    const draft = createDraft(generated(), MATERIAL, 2);

    expect(Object.keys(draft)).not.toContain("evaluation");
    expect(Object.keys(draft)).not.toContain("submitted");
    expect(draft.answers).toEqual({});
  });
});

describe("хранилище черновика", () => {
  it("возвращает сохранённый черновик с вопросами", () => {
    savePractice(createDraft(generated(), MATERIAL, 2));

    const loaded = loadPractice();

    expect(loaded).not.toBeNull();
    expect(loaded?.testId).toBe("test-1");
    expect(loaded?.questions[1]).toEqual({
      question_id: "question-2",
      kind: "open",
      text: "Что такое фотосинтез?",
    });
  });

  it("игнорирует черновик первой версии", () => {
    storage.set(
      LEGACY_PRACTICE_STORAGE_KEY,
      JSON.stringify({
        version: 1,
        materialId: "material-1",
        materialTitle: "Конспект",
        summary: ["Краткое содержание"],
        quiz: { summary: ["Краткое содержание"], questions: [] },
        answers: {},
        questionIndex: 0,
        requestedTotal: 5,
        submitted: true,
        evaluation: [],
      }),
    );

    expect(loadPractice()).toBeNull();
  });

  it("отбрасывает запись без test_id", () => {
    storage.set(
      PRACTICE_STORAGE_KEY,
      JSON.stringify({
        version: 2,
        materialId: "material-1",
        materialTitle: "Конспект",
        summary: [],
        questions: [{ question_id: "question-1", kind: "open", text: "Почему?" }],
        answers: {},
        questionIndex: 0,
        requestedTotal: 1,
      }),
    );

    expect(loadPractice()).toBeNull();
  });
});

describe("summarizePractice", () => {
  function sevenQuestions(): GeneratedTest {
    return {
      test_id: "test-7",
      summary: ["Краткое содержание"],
      questions: Array.from({ length: 7 }, (_, index) => ({
        question_id: `question-${index + 1}`,
        kind: "open",
        text: `Вопрос ${index + 1}`,
      })),
    };
  }

  it("без черновика сводки нет", () => {
    expect(summarizePractice(loadPractice())).toBeNull();
  });

  it("повреждённый черновик не даёт сводки", () => {
    storage.set(PRACTICE_STORAGE_KEY, "{не json");

    expect(summarizePractice(loadPractice())).toBeNull();
  });

  it("после сброса и сдачи черновика нет", () => {
    savePractice(createDraft(generated(), MATERIAL, 2));
    clearPractice();

    expect(summarizePractice(loadPractice())).toBeNull();
  });

  it("называет материал и текущую позицию в тесте", () => {
    const draft = createDraft(sevenQuestions(), MATERIAL, 7);
    savePractice({ ...draft, questionIndex: 2 });

    expect(summarizePractice(loadPractice())).toEqual({
      materialId: "material-1",
      materialTitle: "Конспект",
      position: 3,
      total: 7,
    });
  });

  it("не выходит за границы, если индекс больше числа вопросов", () => {
    const draft = { ...createDraft(sevenQuestions(), MATERIAL, 7), questionIndex: 42 };

    expect(summarizePractice(draft)?.position).toBe(7);
  });

  it("не опускается ниже первого вопроса", () => {
    const draft = { ...createDraft(sevenQuestions(), MATERIAL, 7), questionIndex: -1 };

    expect(summarizePractice(draft)?.position).toBe(1);
  });
});
