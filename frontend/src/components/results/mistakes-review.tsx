import { ChevronRight, Loader2, PenLine, TriangleAlert, XCircle } from "lucide-react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { MaterialMistakes } from "@/lib/api";
import {
  buildMistakeRow,
  countMistakes,
  describeWrongAttempts,
} from "@/lib/attempts";
import type { LoadState } from "@/lib/load-state";

type MistakesReviewProps = {
  state: LoadState;
  groups: MaterialMistakes[];
  errorMessage?: string;
  onRetry: () => void;
};

/**
 * Раздел «Что перечитать»: вопросы, на которые последний ответ был неверным.
 * Решение о том, что считать ошибкой, принимает сервер; компонент только
 * показывает готовые строки и ведёт в разбор исходной попытки.
 */
export function MistakesReview({
  state,
  groups,
  errorMessage,
  onRetry,
}: MistakesReviewProps) {
  const total = countMistakes(groups);

  return (
    <Card className="solid-surface">
      <CardHeader>
        <CardTitle className="font-heading text-base">Что перечитать</CardTitle>
        <CardDescription>
          Вопросы, на которые последний ответ был неверным. Правильный ответ или эталон —
          рядом.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {state === "loading" && (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" aria-hidden />
            Загружаем ошибки…
          </p>
        )}

        {state === "error" && (
          <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
            <span className="flex items-center gap-2 text-destructive">
              <TriangleAlert className="size-4" aria-hidden />
              {errorMessage ?? "Не удалось загрузить ошибки"}
            </span>
            <Button variant="outline" size="sm" onClick={onRetry}>
              Повторить
            </Button>
          </div>
        )}

        {state === "ready" && total === 0 && (
          <p className="text-sm text-muted-foreground">
            Ошибок нет: все последние ответы верные. Можно переходить к новому материалу.
          </p>
        )}

        {state === "ready" &&
          groups.map((group) => (
            <section key={group.material_id} className="space-y-2">
              <h3 className="flex items-center gap-2 text-sm font-semibold">
                {group.material_title}
                <span className="rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold text-muted-foreground">
                  {group.mistakes.length}
                </span>
              </h3>

              <ul className="space-y-2">
                {group.mistakes.map((mistake) => {
                  const row = buildMistakeRow(mistake);

                  return (
                    <li key={row.questionId} className="rounded-xl border p-3">
                      <div className="flex items-start justify-between gap-3">
                        <p className="flex items-start gap-2 text-sm font-medium">
                          {row.type === "choice" ? (
                            <XCircle className="mt-0.5 size-4 shrink-0 text-destructive" aria-hidden />
                          ) : (
                            <PenLine className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                          )}
                          {row.text}
                        </p>
                        <span className="shrink-0 text-xs text-muted-foreground">
                          {describeWrongAttempts(row.wrongAttempts)}
                        </span>
                      </div>

                      <p className="mt-2 pl-6 text-xs text-muted-foreground">
                        Ваш ответ:{" "}
                        {row.answered ? (
                          <span className="font-medium text-foreground">{row.given}</span>
                        ) : (
                          <span className="italic">не отвечен</span>
                        )}
                      </p>

                      {row.correct !== null && (
                        <p className="mt-1 pl-6 text-xs text-success">Верно: {row.correct}</p>
                      )}

                      {row.reference !== null && row.reference.length > 0 && (
                        <p className="mt-1 pl-6 text-xs text-muted-foreground">
                          Эталон: <span className="text-foreground">{row.reference}</span>
                        </p>
                      )}

                      <Link
                        to={`/results/${row.lastAttemptId}`}
                        className="mt-2 ml-6 inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                      >
                        Открыть разбор
                        <ChevronRight className="size-3" aria-hidden />
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
      </CardContent>
    </Card>
  );
}
