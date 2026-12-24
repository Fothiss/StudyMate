import { CalendarClock, Loader2, Play, TriangleAlert } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { DueReviewGroup } from "@/lib/api";
import type { LoadState } from "@/lib/load-state";

type ReviewDueProps = {
  state: LoadState;
  groups: DueReviewGroup[];
  errorMessage?: string;
  onRetry: () => void;
  /** Незавершённый черновик в этой вкладке: запуск повторения недоступен. */
  draftBlocked: boolean;
  /** Материал, для которого сейчас создаётся сессия. */
  startingId: string | null;
  startError: string | null;
  onStart: (group: DueReviewGroup) => void;
};

/** Склонение числа карточек: 1 карточка, 2 карточки, 5 карточек. */
function describeDueCount(count: number): string {
  const mod10 = count % 10;
  const mod100 = count % 100;

  if (mod10 === 1 && mod100 !== 11) {
    return `${count} карточка`;
  }
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) {
    return `${count} карточки`;
  }
  return `${count} карточек`;
}

/**
 * Раздел «К повторению» на дашборде: просроченные карточки по материалам и
 * запуск сессии одним действием.
 *
 * Блок виден всегда: без просроченных карточек он объясняет, что повторять
 * пока нечего. При незавершённом черновике кнопки не предлагаются, а блок
 * объясняет причину — иначе старт молча перезаписал бы `sessionStorage`.
 */
export function ReviewDue({
  state,
  groups,
  errorMessage,
  onRetry,
  draftBlocked,
  startingId,
  startError,
  onStart,
}: ReviewDueProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 font-heading text-base">
          <CalendarClock className="size-4 text-primary" aria-hidden />
          К повторению
        </CardTitle>
        <CardDescription>
          Вопросы, которые пора повторить: карточка приходит в свой срок.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-3">
        {state === "loading" && (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" aria-hidden />
            Загружаем повторения…
          </p>
        )}

        {state === "error" && (
          <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
            <span className="flex items-center gap-2 text-destructive">
              <TriangleAlert className="size-4" aria-hidden />
              {errorMessage ?? "Не удалось загрузить повторения"}
            </span>
            <Button variant="outline" size="sm" onClick={onRetry}>
              Повторить
            </Button>
          </div>
        )}

        {state === "ready" && groups.length === 0 && (
          <p className="text-sm text-muted-foreground">
            Пока нечего повторять. Ошибки в тестах станут карточками, и они появятся
            здесь в свой срок.
          </p>
        )}

        {state === "ready" && groups.length > 0 && (
          <>
            {draftBlocked && (
              <p className="rounded-xl border border-warning/40 bg-warning/10 px-4 py-3 text-sm">
                Сначала завершите или сбросьте текущую практику: незавершённый тест не
                должен потеряться.
              </p>
            )}

            {startError && (
              <p className="flex items-center gap-2 text-sm text-destructive">
                <TriangleAlert className="size-4" aria-hidden />
                {startError}
              </p>
            )}

            <ul className="space-y-2">
              {groups.map((group) => (
                <li
                  key={group.material_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3"
                >
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium">
                      {group.material_title}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      Просрочено: {describeDueCount(group.due_count)}
                    </span>
                  </span>

                  {!draftBlocked && (
                    <Button
                      size="sm"
                      onClick={() => onStart(group)}
                      disabled={startingId !== null}
                    >
                      {startingId === group.material_id ? (
                        <Loader2 className="size-3.5 animate-spin" aria-hidden />
                      ) : (
                        <Play className="size-3.5" aria-hidden />
                      )}
                      Повторить
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
      </CardContent>
    </Card>
  );
}
