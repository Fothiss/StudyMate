import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { ResumeCard } from "@/components/practice/resume-card";
import type { PracticeSummary } from "@/lib/practice-storage";

function summary(overrides: Partial<PracticeSummary> = {}): PracticeSummary {
  return {
    materialId: "material-1",
    materialTitle: "Конспект",
    position: 3,
    total: 7,
    ...overrides,
  };
}

function render(overrides: Partial<PracticeSummary> = {}): string {
  return renderToStaticMarkup(
    <MemoryRouter>
      <ResumeCard summary={summary(overrides)} onDiscard={() => {}} />
    </MemoryRouter>,
  );
}

describe("ResumeCard", () => {
  it("называет материал и текущий вопрос в тесте", () => {
    const markup = render();

    expect(markup).toContain("Незавершённый тест");
    expect(markup).toContain("Конспект");
    expect(markup).toContain("Вопрос 3 из 7");
  });

  it("ведёт на страницу практики ссылкой, без собственного перехода", () => {
    const markup = render();

    expect(markup).toContain('href="/quiz"');
    expect(markup).toContain("Продолжить");
  });

  it("сначала только предлагает сброс, не подтверждая его", () => {
    const markup = render();

    expect(markup).toContain("Сбросить");
    expect(markup).not.toContain("Да, сбросить");
    expect(markup).not.toContain("Черновик удалится");
  });
});
