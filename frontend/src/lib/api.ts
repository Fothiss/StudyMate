import { getToken } from "@/lib/token";

const API_URL = (import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000").replace(
  /\/+$/,
  "",
);

/**
 * Зеркалит `MAX_UPLOAD_MB` из backend: нужно только для читаемого текста
 * ошибки, ограничение размера всё равно проверяет сервер.
 */
export const MAX_UPLOAD_MB = 20;

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

let unauthorizedHandler: (() => void) | null = null;

/** Один обработчик на всё приложение: истёкшая сессия чистится в одном месте. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

function detailToMessage(detail: unknown): string | null {
  if (typeof detail === "string" && detail.length > 0) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const first: unknown = detail[0];
    if (typeof first === "object" && first !== null && "msg" in first) {
      const message = (first as { msg?: unknown }).msg;
      if (typeof message === "string") {
        return message;
      }
    }
  }
  return null;
}

/** Переводит код ответа в понятный пользователю текст. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 401:
        return "Неверное имя или пароль";
      case 409:
        return "Такое имя уже занято";
      case 413:
        return `Файл больше ${MAX_UPLOAD_MB} МБ`;
      case 415:
        return "Поддерживается только PDF";
      case 502:
        return "Не удалось сгенерировать тест, попробуйте ещё раз";
      case 422:
        return "Проверьте правильность заполнения полей";
    }
  }
  if (error instanceof TypeError) {
    return "Сервер недоступен. Проверьте, что backend запущен";
  }
  return "Не удалось выполнить запрос, попробуйте ещё раз";
}

export type User = {
  id: string;
  username: string;
  created_at: string;
};

export type Material = {
  id: string;
  title: string;
  filename: string;
  created_at: string;
};

/** Извлечённый текст материала и оценка его размера в токенах. */
export type MaterialText = {
  text: string;
  tokens: number;
};

export type ChoiceQuestion = {
  question_id: string;
  kind: "choice";
  text: string;
  options: string[];
};

export type OpenQuestion = {
  question_id: string;
  kind: "open";
  text: string;
};

export type QuizQuestion = ChoiceQuestion | OpenQuestion;

export type Quiz = {
  summary: string[];
  questions: QuizQuestion[];
};

/** Сохранённый тест: те же вопросы плюс идентификатор для сдачи. */
export type GeneratedTest = Quiz & { test_id: string };

/** Откуда взялся тест: обычная генерация, повторение ошибок или сессия повторения. */
export type AttemptOrigin = "generated" | "retake" | "review";

/** Попытка в истории: что проходили, когда и с каким счётом. */
export type Attempt = {
  id: string;
  test_id: string;
  material_id: string;
  material_title: string;
  status: "submitted" | "checked";
  choice_correct: number;
  choice_total: number;
  origin: AttemptOrigin;
  created_at: string;
  checked_at: string | null;
};

/** Вопрос теста в разборе попытки: ответ, правильный вариант, эталон и балл. */
export type AttemptQuestion = {
  question_id: string;
  type: "choice" | "open";
  text: string;
  options: string[];
  correct_index: number | null;
  selected_index: number | null;
  answer_text: string | null;
  reference: string | null;
  is_correct: boolean | null;
  llm_score: number | null;
  llm_feedback: string | null;
  /** Ошибка по тем же правилам, что и в списке «Что перечитать». */
  is_mistake: boolean;
};

export type AttemptDetail = Attempt & {
  summary: string[];
  questions: AttemptQuestion[];
};

/** Ошибка по вопросу: последний неверный ответ и правильный вариант. */
export type Mistake = {
  question_id: string;
  type: "choice" | "open";
  text: string;
  options: string[];
  correct_index: number | null;
  reference: string | null;
  /** Последний ответ: текст варианта или открытый ответ; null — не отвечен. */
  given: string | null;
  answered: boolean;
  /** Сколько попыток ответили на вопрос неверно. */
  wrong_attempts: number;
  last_attempt_id: string;
  last_wrong_at: string;
};

/** Ошибки одного материала. */
export type MaterialMistakes = {
  material_id: string;
  material_title: string;
  mistakes: Mistake[];
};

/** Просроченные карточки одного материала. */
export type DueReviewGroup = {
  material_id: string;
  material_title: string;
  due_count: number;
};

/** Ответ на вопрос при сдаче: вариант выбирается позицией в списке. */
export type AttemptAnswerInput = {
  question_id: string;
  selected_index?: number | null;
  answer_text?: string | null;
};

/** Сохранённый ответ одного вопроса после сдачи. */
export type AttemptAnswer = {
  question_id: string;
  is_correct: boolean | null;
  llm_score: number | null;
  llm_feedback: string | null;
};

export type AttemptSubmitResult = {
  attempt_id: string;
  status: Attempt["status"];
  choice_correct: number;
  choice_total: number;
  answers: AttemptAnswer[];
};

export type AttemptCheckAnswer = {
  question_id: string;
  score: number;
  feedback: string;
};

export type AttemptCheckResult = {
  attempt_id: string;
  status: Attempt["status"];
  answers: AttemptCheckAnswer[];
};

/** Сколько вопросов каждого типа запросить у генерации. */
export type QuizCounts = {
  choiceCount: number;
  openCount: number;
};

type TokenResponse = {
  access_token: string;
  token_type: string;
};

type RequestOptions = {
  method?: string;
  body?: BodyInit;
  headers?: Record<string, string>;
  /** Добавлять ли заголовок Authorization. Для входа и регистрации — false. */
  auth?: boolean;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, headers = {}, auth = true } = options;
  const requestHeaders: Record<string, string> = { ...headers };

  if (auth) {
    const token = getToken();
    if (token) {
      requestHeaders.Authorization = `Bearer ${token}`;
    }
  }

  const response = await fetch(`${API_URL}${path}`, {
    method,
    body,
    headers: requestHeaders,
  });

  if (!response.ok) {
    let detail: unknown = null;
    try {
      detail = ((await response.json()) as { detail?: unknown }).detail;
    } catch {
      detail = null;
    }

    // На входе и регистрации токена ещё нет — сбрасывать нечего.
    if (response.status === 401 && auth) {
      unauthorizedHandler?.();
    }

    throw new ApiError(response.status, detailToMessage(detail) ?? "");
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export async function login(username: string, password: string): Promise<TokenResponse> {
  const body = new URLSearchParams({ username, password });
  return request<TokenResponse>("/auth/login", {
    method: "POST",
    body,
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    auth: false,
  });
}

export type RegisterPayload = {
  username: string;
  password: string;
};

export async function register(payload: RegisterPayload): Promise<User> {
  return request<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
    headers: { "Content-Type": "application/json" },
    auth: false,
  });
}

export async function fetchMe(): Promise<User> {
  return request<User>("/users/me");
}

export async function fetchMaterials(): Promise<Material[]> {
  return request<Material[]>("/materials");
}

export async function uploadMaterial(title: string, file: File): Promise<Material> {
  const body = new FormData();
  body.append("title", title);
  body.append("file", file);
  return request<Material>("/materials", { method: "POST", body });
}

/** Удаляет материал вместе с его тестами, попытками и файлом на диске. */
export async function deleteMaterial(materialId: string): Promise<void> {
  await request<void>(`/materials/${materialId}`, { method: "DELETE" });
}

/** Читает текст материала по требованию: в список материалов он не попадает. */
export async function fetchMaterialText(materialId: string): Promise<MaterialText> {
  return request<MaterialText>(`/materials/${materialId}/text`);
}

/** Генерирует тест по материалу. Может занять до минуты: отвечает LLM. */
export async function generateQuiz(
  materialId: string,
  counts: QuizCounts,
): Promise<GeneratedTest> {
  return request<GeneratedTest>(`/materials/${materialId}/quiz`, {
    method: "POST",
    body: JSON.stringify({
      choice_count: counts.choiceCount,
      open_count: counts.openCount,
    }),
    headers: { "Content-Type": "application/json" },
  });
}

/** Читает сохранённый тест: новая генерация не запускается. */
export async function fetchTest(testId: string): Promise<GeneratedTest> {
  return request<GeneratedTest>(`/tests/${testId}`);
}

/** Создаёт тест из подмножества вопросов сохранённого теста. */
export async function retakeTest(
  testId: string,
  questionIds: string[],
): Promise<GeneratedTest> {
  return request<GeneratedTest>(`/tests/${testId}/retake`, {
    method: "POST",
    body: JSON.stringify({ question_ids: questionIds }),
    headers: { "Content-Type": "application/json" },
  });
}

/** Сдаёт сохранённый тест: результат по тестовым вопросам приходит сразу. */
export async function submitAttempt(
  testId: string,
  answers: AttemptAnswerInput[],
): Promise<AttemptSubmitResult> {
  return request<AttemptSubmitResult>(`/tests/${testId}/attempts`, {
    method: "POST",
    body: JSON.stringify({ answers }),
    headers: { "Content-Type": "application/json" },
  });
}

/** Проверяет открытые ответы сохранённой попытки: может занять до минуты. */
export async function checkAttempt(attemptId: string): Promise<AttemptCheckResult> {
  return request<AttemptCheckResult>(`/attempts/${attemptId}/check`, { method: "POST" });
}

export async function fetchAttempts(): Promise<Attempt[]> {
  return request<Attempt[]>("/attempts");
}

export async function fetchAttempt(attemptId: string): Promise<AttemptDetail> {
  return request<AttemptDetail>(`/attempts/${attemptId}`);
}

/** Ошибки по материалам: только чтение, модель не вызывается. */
export async function fetchMistakes(): Promise<MaterialMistakes[]> {
  return request<MaterialMistakes[]>("/review/mistakes");
}

/** Просроченные карточки по материалам: модель не вызывается. */
export async function fetchDueReviews(): Promise<DueReviewGroup[]> {
  return request<DueReviewGroup[]>("/review/due");
}

/** Создаёт сессию повторения по материалу: без новой генерации. */
export async function createReviewSession(materialId: string): Promise<GeneratedTest> {
  return request<GeneratedTest>("/review/sessions", {
    method: "POST",
    body: JSON.stringify({ material_id: materialId }),
    headers: { "Content-Type": "application/json" },
  });
}

type QuizFlow = "generate" | "check" | "attempt";

/** Тексты ошибок для страницы теста: одни и те же коды значат разное. */
export function describeQuizError(error: unknown, flow: QuizFlow): string {
  if (error instanceof ApiError) {
    if (error.status === 422) {
      return "По этому материалу нельзя составить тест: в нём нет извлекаемого текста";
    }
    if (error.status === 404) {
      return flow === "attempt"
        ? "Попытка не найдена — возможно, она была удалена"
        : "Материал не найден — возможно, он был удалён";
    }
    if (error.status === 502) {
      return flow === "generate"
        ? "Не удалось сгенерировать тест, попробуйте ещё раз"
        : "Не удалось проверить открытые ответы, попробуйте ещё раз";
    }
  }
  return describeError(error);
}
