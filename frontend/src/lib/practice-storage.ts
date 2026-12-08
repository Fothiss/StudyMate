import type { GeneratedTest, QuizQuestion } from "@/lib/api";

export const PRACTICE_STORAGE_KEY = "studymate:practice:v2";

/** Старый ключ первой версии: в таком черновике нет `test_id`, продолжить нельзя. */
export const LEGACY_PRACTICE_STORAGE_KEY = "studymate:practice:v1";

const VERSION = 2;

/** Ответы по индексу вопроса: номер варианта или текст открытого ответа. */
export type PracticeAnswers = Record<number, number | string>;

/**
 * Вопрос черновика: только то, что нужно показать при прохождении, плюс
 * идентификатор для сдачи. Правильных вариантов и эталонов здесь нет и быть не
 * может — до сдачи их не знает и клиент.
 */
export type DraftQuestion =
  | { question_id: string; kind: "choice"; text: string; options: string[] }
  | { question_id: string; kind: "open"; text: string };

export type StoredPractice = {
  version: number;
  testId: string;
  materialId: string;
  materialTitle: string;
  summary: string[];
  questions: DraftQuestion[];
  answers: PracticeAnswers;
  questionIndex: number;
  /** Сколько вопросов было запрошено: модель может вернуть меньше. */
  requestedTotal: number;
};

/** Материал, к которому относится черновик. */
export type DraftMaterial = {
  id: string;
  title: string;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isDraftQuestion(value: unknown): value is DraftQuestion {
  if (!isRecord(value)) return false;
  if (typeof value.question_id !== "string" || value.question_id.length === 0) return false;
  if (typeof value.text !== "string" || value.text.length === 0) return false;
  if (value.kind === "open") return true;
  if (value.kind !== "choice") return false;
  return Array.isArray(value.options) && value.options.every((option) => typeof option === "string");
}

function looksLikePractice(value: unknown): value is StoredPractice {
  if (!isRecord(value)) return false;
  if (value.version !== VERSION) return false;
  if (typeof value.testId !== "string" || value.testId.length === 0) return false;
  if (typeof value.materialId !== "string" || typeof value.materialTitle !== "string") return false;
  if (typeof value.questionIndex !== "number" || value.questionIndex < 0) return false;
  if (typeof value.requestedTotal !== "number" || value.requestedTotal < 0) return false;
  if (!isRecord(value.answers)) return false;
  if (!Array.isArray(value.summary)) return false;
  if (!Array.isArray(value.questions) || value.questions.length === 0) return false;
  return value.questions.every(isDraftQuestion);
}

/** Переводит вопрос ответа генерации в вопрос черновика, отбрасывая ответы. */
function toDraftQuestion(question: QuizQuestion): DraftQuestion {
  return question.kind === "choice"
    ? {
        question_id: question.question_id,
        kind: "choice",
        text: question.text,
        options: [...question.options],
      }
    : {
        question_id: question.question_id,
        kind: "open",
        text: question.text,
      };
}

/** Собирает черновик из ответа генерации: результат сдачи в него не попадает. */
export function createDraft(
  generated: GeneratedTest,
  material: DraftMaterial,
  requestedTotal: number,
): StoredPractice {
  return {
    version: VERSION,
    testId: generated.test_id,
    materialId: material.id,
    materialTitle: material.title,
    summary: [...generated.summary],
    questions: generated.questions.map(toDraftQuestion),
    answers: {},
    questionIndex: 0,
    requestedTotal,
  };
}

export function loadPractice(): StoredPractice | null {
  try {
    const raw = window.sessionStorage.getItem(PRACTICE_STORAGE_KEY);
    if (raw === null) {
      return null;
    }

    const parsed: unknown = JSON.parse(raw);
    if (!looksLikePractice(parsed)) {
      clearPractice();
      return null;
    }

    return parsed;
  } catch {
    clearPractice();
    return null;
  }
}

export function savePractice(state: StoredPractice): void {
  try {
    window.sessionStorage.setItem(
      PRACTICE_STORAGE_KEY,
      JSON.stringify({ ...state, version: VERSION }),
    );
  } catch {
    // Хранилище переполнено или запрещено: тест продолжит жить в памяти.
  }
}

export function clearPractice(): void {
  try {
    window.sessionStorage.removeItem(PRACTICE_STORAGE_KEY);
  } catch {
    // Ничего страшного: запись просто останется.
  }
}

/** То, что карточка на дашборде знает о незавершённой практике. */
export type PracticeSummary = {
  materialId: string;
  materialTitle: string;
  /** Номер текущего вопроса, начиная с единицы. */
  position: number;
  /** Сколько вопросов в тесте. */
  total: number;
};

/**
 * Сводка черновика; `null` означает, что незавершённой практики нет.
 *
 * Индекс может выйти за пределы вопросов после ручной правки хранилища,
 * поэтому позиция ограничивается границами теста: «вопрос 8 из 7» невозможен.
 * Функция чистая: хранилище и сеть она не трогает.
 */
export function summarizePractice(draft: StoredPractice | null): PracticeSummary | null {
  if (draft === null) {
    return null;
  }

  const total = draft.questions.length;
  const position = Math.min(Math.max(draft.questionIndex, 0), total - 1) + 1;

  return {
    materialId: draft.materialId,
    materialTitle: draft.materialTitle,
    position,
    total,
  };
}
