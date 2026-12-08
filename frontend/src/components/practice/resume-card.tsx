import { Play, Trash2, Wand2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { PracticeSummary } from "@/lib/practice-storage";

type ResumeCardProps = {
  summary: PracticeSummary;
  /** Вызывается только после подтверждения: стирает черновик и убирает карточку. */
  onDiscard: () => void;
};

/**
 * Карточка незавершённого теста на дашборде.
 *
 * Продолжение — обычная ссылка на `/quiz`: страница читает черновик из
 * `sessionStorage` сама, поэтому повторная генерация не запускается.
 * Сброс двухшаговый: черновик уже сгенерированного теста одним нажатием не
 * восстановить, поэтому первый клик только спрашивает подтверждение.
 */
export function ResumeCard({ summary, onDiscard }: ResumeCardProps) {
  const [confirming, setConfirming] = useState(false);

  return (
    <Card>
      <CardContent className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-primary/12 text-primary">
            <Wand2 className="size-4" aria-hidden />
          </span>

          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium">Незавершённый тест</p>
            <p className="truncate text-sm text-muted-foreground">{summary.materialTitle}</p>
          </div>

          <span className="shrink-0 rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold text-muted-foreground">
            Вопрос {summary.position} из {summary.total}
          </span>

          {!confirming && (
            <div className="flex shrink-0 items-center gap-1.5">
              <Link to="/quiz" className={buttonVariants({ size: "sm" })}>
                <Play className="size-3.5" aria-hidden />
                Продолжить
              </Link>
              <Button variant="ghost" size="sm" onClick={() => setConfirming(true)}>
                Сбросить
              </Button>
            </div>
          )}
        </div>

        {confirming && (
          <div className="space-y-2 rounded-xl border border-destructive/30 bg-destructive/10 px-3 py-2">
            <p className="text-sm">
              Сбросить тест? Черновик удалится, и вопросы придётся сгенерировать заново.
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <Button variant="destructive" size="sm" onClick={onDiscard}>
                <Trash2 className="size-3.5" aria-hidden />
                Да, сбросить
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>
                Отмена
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
