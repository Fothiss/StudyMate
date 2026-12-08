import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { MaterialsBlock } from "@/components/materials-block";
import type { Material } from "@/lib/api";

function material(index: number): Material {
  return {
    id: `material-${index}`,
    title: `Конспект ${index}`,
    filename: "guide.pdf",
    created_at: `2026-11-2${index}T10:00:00`,
  };
}

function render(props: Partial<Parameters<typeof MaterialsBlock>[0]> = {}): string {
  return renderToStaticMarkup(
    <MaterialsBlock
      state="ready"
      materials={[material(1), material(2)]}
      onRetry={() => {}}
      onUploaded={() => {}}
      onDeleted={() => {}}
      {...props}
    />,
  );
}

describe("MaterialsBlock", () => {
  it("у каждой строки есть кнопка, раскрывающая текст материала", () => {
    const markup = render();

    expect(markup).toContain("Показать текст «Конспект 1»");
    expect(markup).toContain("Показать текст «Конспект 2»");
  });

  it("до нажатия текст не показан: блоки свёрнуты", () => {
    const markup = render();

    expect(markup).not.toContain("Загружаем текст");
    expect(markup).not.toContain('aria-expanded="true"');
    expect(markup.match(/aria-expanded="false"/g)).toHaveLength(2);
  });
});
