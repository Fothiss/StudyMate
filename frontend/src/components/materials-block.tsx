import { CalendarDays, ChevronUp, Eye, FileText, Loader2, Trash2, Upload } from "lucide-react";
import { useRef, useState, type ChangeEvent, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  deleteMaterial,
  describeError,
  fetchMaterialText,
  uploadMaterial,
  type Material,
  type MaterialText,
} from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { LoadState } from "@/lib/load-state";
import { clearPractice, loadPractice } from "@/lib/practice-storage";

type MaterialsBlockProps = {
  state: LoadState;
  materials: Material[];
  errorMessage?: string;
  onRetry: () => void;
  onUploaded: (material: Material) => void;
  onDeleted: (materialId: string) => void;
  className?: string;
};

export function MaterialsBlock({
  state,
  materials,
  errorMessage,
  onRetry,
  onUploaded,
  onDeleted,
  className,
}: MaterialsBlockProps) {
  const formRef = useRef<HTMLFormElement>(null);
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const [confirmingId, setConfirmingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  // Текст запрашивается один раз на материал: материал неизменяем, поэтому
  // кэш в состоянии компонента не устаревает в пределах сессии.
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [texts, setTexts] = useState<Record<string, MaterialText | undefined>>({});
  const [textErrors, setTextErrors] = useState<Record<string, string | undefined>>({});
  const [loadingTextId, setLoadingTextId] = useState<string | null>(null);

  const count = materials.length;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setTitleError(null);
    setFormError(null);

    if (title.trim().length === 0) {
      setTitleError("Введите название материала");
      return;
    }
    if (file === null) {
      setFormError("Выберите файл");
      return;
    }

    setPending(true);
    try {
      const material = await uploadMaterial(title.trim(), file);
      onUploaded(material);
      setTitle("");
      setFile(null);
      formRef.current?.reset();
    } catch (error) {
      setFormError(describeError(error));
    } finally {
      setPending(false);
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setFile(event.target.files?.[0] ?? null);
  }

  // Удаление жёсткое: вместе с материалом уходят его тесты и попытки, поэтому
  // черновик практики по этому материалу больше не может быть продолжен.
  async function handleDelete(material: Material) {
    setDeletingId(material.id);
    setDeleteError(null);

    try {
      await deleteMaterial(material.id);
      const draft = loadPractice();
      if (draft !== null && draft.materialId === material.id) {
        clearPractice();
      }
      onDeleted(material.id);
      setConfirmingId(null);
    } catch (error) {
      setDeleteError(describeError(error));
    } finally {
      setDeletingId(null);
    }
  }

  async function loadText(materialId: string) {
    setLoadingTextId(materialId);
    setTextErrors((current) => {
      if (!(materialId in current)) {
        return current;
      }
      const next = { ...current };
      delete next[materialId];
      return next;
    });

    try {
      const loaded = await fetchMaterialText(materialId);
      setTexts((current) => ({ ...current, [materialId]: loaded }));
    } catch (error) {
      setTextErrors((current) => ({
        ...current,
        [materialId]: describeError(error),
      }));
    } finally {
      setLoadingTextId((current) => (current === materialId ? null : current));
    }
  }

  function handleToggleText(material: Material) {
    if (expandedId === material.id) {
      setExpandedId(null);
      return;
    }
    setExpandedId(material.id);
    // Загруженный текст и прошлая ошибка повторный запрос не вызывают:
    // после ошибки его повторяет только кнопка «Повторить».
    if (!(material.id in texts) && !(material.id in textErrors)) {
      void loadText(material.id);
    }
  }

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 font-heading text-lg">
          <FileText className="size-4 text-primary" aria-hidden />
          Мои материалы
          {state === "ready" && (
            <span className="rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold text-muted-foreground">
              {count}
            </span>
          )}
        </CardTitle>
        <CardDescription>
          {state === "ready" && count > 0
            ? "Загружены раньше — показаны первыми"
            : "PDF с текстовым слоем, до 20 МБ"}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-5">
        {state === "loading" && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin" aria-hidden />
            Загрузка материалов…
          </div>
        )}

        {state === "error" && (
          <div className="space-y-2">
            <p className="text-sm text-destructive">
              {errorMessage ?? "Не удалось загрузить материалы"}
            </p>
            <Button variant="outline" size="sm" onClick={onRetry}>
              Повторить
            </Button>
          </div>
        )}

        {deleteError && (
          <p
            role="alert"
            className="rounded-xl border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
          >
            {deleteError}
          </p>
        )}

        {state === "ready" && count === 0 && (
          <div className="rounded-xl border border-dashed px-4 py-6 text-center">
            <p className="text-sm font-medium">Материалов пока нет</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Загрузите лекцию, конспект или презентацию — по ним можно будет проходить тесты.
            </p>
          </div>
        )}

        {state === "ready" && count > 0 && (
          <ul className="space-y-1.5">
            {materials.map((material) => {
              const loadedText = texts[material.id];
              const textError = textErrors[material.id];
              const isExpanded = expandedId === material.id;

              return (
                <li
                  key={material.id}
                  className="rounded-xl bg-secondary/50 px-3 py-2.5 transition-colors hover:bg-secondary"
                >
                  {confirmingId === material.id ? (
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="min-w-0 flex-1 text-sm">
                        Удалить «{material.title}»? Вместе с материалом удалятся его тесты и
                        попытки.
                      </p>
                      <Button
                        variant="destructive"
                        size="sm"
                        onClick={() => void handleDelete(material)}
                        disabled={deletingId !== null}
                      >
                        {deletingId === material.id ? (
                          <Loader2 className="size-3.5 animate-spin" aria-hidden />
                        ) : (
                          <Trash2 className="size-3.5" aria-hidden />
                        )}
                        Удалить
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setConfirmingId(null)}
                        disabled={deletingId !== null}
                      >
                        Отмена
                      </Button>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <div className="flex items-center gap-3">
                        <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-primary/12 text-primary">
                          <FileText className="size-4" aria-hidden />
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium">{material.title}</p>
                          <p className="truncate text-xs text-muted-foreground">
                            {material.filename}
                          </p>
                        </div>
                        <span className="hidden shrink-0 items-center gap-1 text-xs text-muted-foreground sm:flex">
                          <CalendarDays className="size-3.5" aria-hidden />
                          {formatDate(material.created_at)}
                        </span>
                        <Button
                          variant="ghost"
                          size="sm"
                          aria-expanded={isExpanded}
                          aria-controls={`material-text-${material.id}`}
                          aria-label={
                            isExpanded
                              ? `Скрыть текст «${material.title}»`
                              : `Показать текст «${material.title}»`
                          }
                          onClick={() => handleToggleText(material)}
                        >
                          {isExpanded ? (
                            <ChevronUp className="size-3.5" aria-hidden />
                          ) : (
                            <Eye className="size-3.5" aria-hidden />
                          )}
                          <span className="hidden sm:inline">
                            {isExpanded ? "Скрыть" : "Показать текст"}
                          </span>
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          aria-label={`Удалить материал «${material.title}»`}
                          disabled={deletingId !== null}
                          onClick={() => {
                            setConfirmingId(material.id);
                            setDeleteError(null);
                          }}
                        >
                          <Trash2 className="size-4" aria-hidden />
                        </Button>
                      </div>

                      {isExpanded && (
                        <div
                          id={`material-text-${material.id}`}
                          className="rounded-lg border bg-background/70 px-3 py-2"
                        >
                          {loadingTextId === material.id ? (
                            <p className="flex items-center gap-2 text-xs text-muted-foreground">
                              <Loader2 className="size-3.5 animate-spin" aria-hidden />
                              Загружаем текст…
                            </p>
                          ) : textError !== undefined ? (
                            <div className="space-y-2">
                              <p role="alert" className="text-sm text-destructive">
                                {textError}
                              </p>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => void loadText(material.id)}
                              >
                                Повторить
                              </Button>
                            </div>
                          ) : loadedText !== undefined ? (
                            <>
                              <p className="mb-2 text-xs text-muted-foreground">
                                ≈ {loadedText.tokens.toLocaleString("ru-RU")} токенов
                              </p>
                              <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap break-words font-sans text-xs leading-relaxed">
                                {loadedText.text}
                              </pre>
                            </>
                          ) : null}
                        </div>
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}

        <form
          ref={formRef}
          onSubmit={handleSubmit}
          className="space-y-3 rounded-xl border border-dashed p-4"
        >
          <p className="flex items-center gap-2 text-sm font-medium">
            <Upload className="size-4 text-primary" aria-hidden />
            Добавить материал
          </p>

          <div className="space-y-1.5">
            <Label htmlFor="material-title">Название</Label>
            <Input
              id="material-title"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Например, Лекция 1"
              maxLength={255}
              disabled={pending}
            />
            {titleError && <p className="text-xs text-destructive">{titleError}</p>}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="material-file">Файл (PDF)</Label>
            <Input
              id="material-file"
              type="file"
              accept=".pdf"
              onChange={handleFileChange}
              disabled={pending}
            />
          </div>

          {formError && <p className="text-sm text-destructive">{formError}</p>}

          <Button type="submit" disabled={pending}>
            {pending ? (
              <>
                <Loader2 className="size-4 animate-spin" aria-hidden />
                Загружаем…
              </>
            ) : (
              "Загрузить материал"
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
