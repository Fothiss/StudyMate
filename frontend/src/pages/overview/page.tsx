import { FileText, Wand2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";

import { useProfile } from "@/app/shell/profile-context";
import { MaterialsBlock } from "@/components/materials-block";
import { ResumeCard } from "@/components/practice/resume-card";
import { ReviewDue } from "@/components/review/review-due";
import { RecentAttempts } from "@/components/results/recent-attempts";
import {
  createReviewSession,
  describeError,
  fetchAttempts,
  fetchDueReviews,
  fetchMaterials,
  type Attempt,
  type DueReviewGroup,
  type Material,
} from "@/lib/api";
import type { LoadState } from "@/lib/load-state";
import {
  clearPractice,
  createDraft,
  loadPractice,
  savePractice,
  summarizePractice,
  type PracticeSummary,
} from "@/lib/practice-storage";

export default function OverviewPage() {
  const profile = useProfile();
  const navigate = useNavigate();

  // Черновик — свойство вкладки, поэтому читается синхронно при монтировании:
  // дашборд не показывает загрузку и не спрашивает сервер о незавершённом тесте.
  const [practice, setPractice] = useState<PracticeSummary | null>(() =>
    summarizePractice(loadPractice()),
  );

  const [materials, setMaterials] = useState<Material[]>([]);
  const [materialsError, setMaterialsError] = useState<string | null>(null);
  const [materialsState, setMaterialsState] = useState<LoadState>("loading");
  const [attempt, setAttempt] = useState(0);

  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [attemptsError, setAttemptsError] = useState<string | null>(null);
  const [attemptsState, setAttemptsState] = useState<LoadState>("loading");
  const [attemptsReload, setAttemptsReload] = useState(0);

  const [dueState, setDueState] = useState<LoadState>("loading");
  const [dueGroups, setDueGroups] = useState<DueReviewGroup[]>([]);
  const [dueError, setDueError] = useState<string | null>(null);
  const [dueReload, setDueReload] = useState(0);
  const [startingId, setStartingId] = useState<string | null>(null);
  const [startError, setStartError] = useState<string | null>(null);

  const retry = useCallback(() => {
    setMaterialsState("loading");
    setMaterialsError(null);
    setAttempt((value) => value + 1);
  }, []);

  const retryAttempts = useCallback(() => {
    setAttemptsState("loading");
    setAttemptsError(null);
    setAttemptsReload((value) => value + 1);
  }, []);

  const retryDue = useCallback(() => {
    setDueState("loading");
    setDueError(null);
    setDueReload((value) => value + 1);
  }, []);

  // Сессия повторения — тот же черновик практики, что и у генерации: тест
  // приходит с сервера, поэтому генерация не запрашивается.
  const startReview = useCallback(
    async (group: DueReviewGroup) => {
      if (startingId !== null) {
        return;
      }

      setStartingId(group.material_id);
      setStartError(null);

      try {
        const test = await createReviewSession(group.material_id);
        savePractice(
          createDraft(
            test,
            { id: group.material_id, title: group.material_title },
            test.questions.length,
          ),
        );
        navigate("/quiz");
      } catch (error) {
        setStartError(describeError(error));
      } finally {
        setStartingId(null);
      }
    },
    [navigate, startingId],
  );

  const discardPractice = useCallback(() => {
    clearPractice();
    setPractice(null);
  }, []);

  const addMaterial = useCallback((material: Material) => {
    setMaterials((current) => [material, ...current]);
  }, []);

  // Вместе с материалом каскадом удаляются его попытки, поэтому историю
  // перечитываем: иначе в ней останутся ссылки на несуществующее.
  const removeMaterial = useCallback(
    (materialId: string) => {
      setMaterials((current) => current.filter((material) => material.id !== materialId));
      retryAttempts();
      retryDue();
    },
    [retryAttempts, retryDue],
  );

  useEffect(() => {
    let cancelled = false;

    fetchMaterials()
      .then((list) => {
        if (cancelled) return;
        setMaterials(list);
        setMaterialsState("ready");
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setMaterialsError(describeError(error));
        setMaterialsState("error");
      });

    return () => {
      cancelled = true;
    };
  }, [attempt]);

  useEffect(() => {
    let cancelled = false;

    fetchAttempts()
      .then((list) => {
        if (cancelled) return;
        setAttempts(list);
        setAttemptsState("ready");
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setAttemptsError(describeError(error));
        setAttemptsState("error");
      });

    return () => {
      cancelled = true;
    };
  }, [attemptsReload]);

  useEffect(() => {
    let cancelled = false;

    fetchDueReviews()
      .then((list) => {
        if (cancelled) return;
        setDueGroups(list);
        setDueState("ready");
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setDueError(describeError(error));
        setDueState("error");
      });

    return () => {
      cancelled = true;
    };
  }, [dueReload]);

  return (
    <div className="space-y-5">
      <section className="rise glass relative overflow-hidden rounded-3xl p-6 sm:p-8">
        <div
          className="pointer-events-none absolute -top-20 -right-16 size-64 rounded-full bg-[var(--aurora-2)] opacity-25 blur-3xl"
          aria-hidden
        />
        <p className="text-[0.7rem] font-semibold tracking-[0.18em] text-muted-foreground uppercase">
          Личный кабинет
        </p>
        <h1 className="mt-2 font-heading text-3xl font-extrabold tracking-tight sm:text-4xl">
          Привет{profile ? `, ${profile.username}` : ""}
        </h1>
        <p className="mt-2 max-w-xl text-sm text-muted-foreground">
          Загрузите лекцию — и превратите её в тест. Вопросы строятся только по вашему
          материалу, ничего не придумывается.
        </p>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <Link
            to="/quiz"
            className="sheen inline-flex h-11 items-center gap-2 rounded-xl bg-gradient-to-r from-[var(--aurora-1)] via-[var(--aurora-2)] to-[var(--aurora-3)] px-5 text-sm font-semibold text-white shadow-lg shadow-[var(--aurora-1)]/30 transition-transform hover:-translate-y-0.5"
          >
            <Wand2 className="size-4" aria-hidden />
            Сгенерировать тест
          </Link>

          <span className="inline-flex items-center gap-2 rounded-xl bg-secondary/70 px-3 py-2 text-xs font-medium text-muted-foreground">
            <FileText className="size-4" aria-hidden />
            {materialsState === "ready" ? `${materials.length} материалов` : "загрузка…"}
          </span>
        </div>
      </section>

      {practice !== null && (
        <div className="rise" style={{ animationDelay: "30ms" }}>
          <ResumeCard summary={practice} onDiscard={discardPractice} />
        </div>
      )}

      <div className="rise" style={{ animationDelay: "60ms" }}>
        <MaterialsBlock
          state={materialsState}
          materials={materials}
          errorMessage={materialsError ?? undefined}
          onRetry={retry}
          onUploaded={addMaterial}
          onDeleted={removeMaterial}
        />
      </div>

      <div className="rise" style={{ animationDelay: "90ms" }}>
        <ReviewDue
          state={dueState}
          groups={dueGroups}
          errorMessage={dueError ?? undefined}
          onRetry={retryDue}
          draftBlocked={practice !== null}
          startingId={startingId}
          startError={startError}
          onStart={(group) => void startReview(group)}
        />
      </div>

      <div className="rise" style={{ animationDelay: "120ms" }}>
        <RecentAttempts
          state={attemptsState}
          attempts={attempts}
          errorMessage={attemptsError ?? undefined}
          onRetry={retryAttempts}
        />
      </div>
    </div>
  );
}
