import { describe, expect, it } from "vitest";

import { formatDate } from "@/lib/format";

describe("formatDate", () => {
  it("читает время без смещения как UTC и форматирует дату", () => {
    expect(formatDate("2026-11-25T10:25:09.023456")).toBe("25.11.2026");
  });

  it("не падает на нечитаемом значении", () => {
    expect(formatDate("не дата")).toBe("—");
  });
});
