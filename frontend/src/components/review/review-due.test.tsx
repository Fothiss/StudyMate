import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { ReviewDue } from "@/components/review/review-due";
import type { DueReviewGroup } from "@/lib/api";

const group: DueReviewGroup = {
  material_id: "material-1",
  material_title: "Конспект",
  due_count: 2,
};

function render(
  overrides: Partial<Parameters<typeof ReviewDue>[0]> = {},
): string {
  return renderToStaticMarkup(
    <ReviewDue
      state="ready"
      groups={[group]}
      onRetry={() => {}}
      draftBlocked={false}
      startingId={null}
      startError={null}
      onStart={() => {}}
      {...overrides}
    />,
  );
}

describe("ReviewDue", () => {
  it("показывает материал и число карточек", () => {
    const markup = render();

    expect(markup).toContain("К повторению");
    expect(markup).toContain("Конспект");
    expect(markup).toContain("2 карточки");
    expect(markup).toContain("Повторить");
  });

  it("показывает пустое состояние, когда повторять нечего", () => {
    const markup = render({ groups: [] });

    expect(markup).toContain("К повторению");
    expect(markup).toContain("Пока нечего повторять");
  });

  it("показывает загрузку вместо пустого состояния", () => {
    const markup = render({ state: "loading", groups: [] });

    expect(markup).toContain("Загружаем повторения");
  });

  it("показывает ошибку с повтором", () => {
    const markup = render({
      state: "error",
      groups: [],
      errorMessage: "Сервер недоступен",
    });

    expect(markup).toContain("Сервер недоступен");
    expect(markup).toContain("Повторить");
  });

  it("при незавершённом черновике не предлагает запуск и объясняет причину", () => {
    const markup = render({ draftBlocked: true });

    expect(markup).not.toContain("Повторить");
    expect(markup).toContain("завершите или сбросьте");
  });

  it("отключает запуск, пока сессия создаётся", () => {
    const markup = render({ startingId: "material-1" });

    expect(markup).toContain("disabled");
  });
});
