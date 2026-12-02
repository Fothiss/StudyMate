import { beforeEach, describe, expect, it, vi } from "vitest";

import type { GeneratedTest } from "@/lib/api";
import {
  LEGACY_PRACTICE_STORAGE_KEY,
  PRACTICE_STORAGE_KEY,
  createDraft,
  loadPractice,
  savePractice,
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
