import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ApiError, api } from "../lib/api";
import { Alert, Badge, Button, EmptyState, Modal, Skeleton, Spinner } from "../components/ui";
import { className, num, secondsLabel, shortDate, todayIso, weekdayFor } from "../lib/format";
import type { AiStatus, Plan } from "../lib/types";

interface Completions {
  meals: { meal_id: number; date: string }[];
  workouts: { workout_day_id: number; date: string }[];
}

function mondayOf(dateIso: string): string {
  const date = new Date(`${dateIso}T00:00:00`);
  const weekday = weekdayFor(dateIso);
  date.setDate(date.getDate() - (weekday - 1));
  return date.toISOString().slice(0, 10);
}

function dateForDay(monday: string, dayIndex: number): string {
  const date = new Date(`${monday}T00:00:00`);
  date.setDate(date.getDate() + dayIndex - 1);
  return date.toISOString().slice(0, 10);
}

export default function PlanPage() {
  const [params, setParams] = useSearchParams();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [ai, setAi] = useState<AiStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState("");
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [day, setDay] = useState(weekdayFor(todayIso()));
  const [confirmRegenerate, setConfirmRegenerate] = useState(false);
  const [confirmDay, setConfirmDay] = useState(false);
  const [mealToReplace, setMealToReplace] = useState<{ id: number; name: string } | null>(null);
  const [completions, setCompletions] = useState<Completions>({ meals: [], workouts: [] });

  const monday = useMemo(() => mondayOf(todayIso()), []);
  const requestedPlanId = params.get("plan");

  async function loadCompletions() {
    try {
      const data = await api.get<Completions>(
        `/api/completions/?start=${dateForDay(monday, 1)}&end=${dateForDay(monday, 7)}`,
      );
      setCompletions(data);
    } catch {
      setCompletions({ meals: [], workouts: [] });
    }
  }

  async function load() {
    setLoading(true);
    try {
      const status = await api.get<AiStatus>("/api/me/ai-status/");
      setAi(status);
      if (requestedPlanId) {
        const detail = await api.get<Plan>(`/api/plans/${requestedPlanId}/`);
        setPlan(detail);
      } else {
        const active = await api.get<{ plan: Plan | null }>("/api/plans/active/");
        setPlan(active.plan);
      }
      await loadCompletions();
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your plan.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setDay(Number(params.get("day")) || weekdayFor(todayIso()));
  }, [params]);

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestedPlanId]);

  const isActive = plan?.status === "active";

  function handleError(err: unknown) {
    if (err instanceof ApiError) {
      const details = err.details?.length ? ` ${err.details.slice(0, 3).join(" ")}` : "";
      setError(err.message + details);
    } else {
      setError("Something went wrong. Please try again.");
    }
  }

  async function generate() {
    setWorking("generate");
    setError("");
    setNote("Building your week. This can take up to a minute.");
    try {
      const data = await api.post<{ plan: Plan }>("/api/plans/generate/");
      setPlan(data.plan);
      setNote("Plan saved. Review the week, then mark meals as you go.");
      await loadCompletions();
    } catch (err) {
      handleError(err);
      setNote("");
    } finally {
      setWorking("");
    }
  }

  async function activate() {
    if (!plan) return;
    setWorking("activate");
    try {
      const updated = await api.post<Plan>(`/api/plans/${plan.id}/activate/`);
      setPlan(updated);
      setParams({ day: String(day) });
      setNote(`Version ${updated.version} is now your active plan.`);
    } catch (err) {
      handleError(err);
    } finally {
      setWorking("");
    }
  }

  async function regenerateDay() {
    if (!plan) return;
    setConfirmDay(false);
    setWorking("day");
    try {
      const updated = await api.post<Plan>(`/api/plans/${plan.id}/days/${day}/regenerate/`, {});
      setPlan(updated);
      setNote(`Day ${day} regenerated. The previous version is kept in plan history.`);
      await loadCompletions();
    } catch (err) {
      handleError(err);
    } finally {
      setWorking("");
    }
  }

  async function replaceMeal(mealId: number) {
    if (!plan) return;
    const meal = mealToReplace;
    setMealToReplace(null);
    setWorking(`meal-${mealId}`);
    try {
      const data = await api.post<{ plan: Plan }>(`/api/plans/${plan.id}/meals/${mealId}/replace/`, {});
      setPlan(data.plan);
      setNote("Meal replaced with a similar option that keeps your restrictions.");
    } catch (err) {
      handleError(err);
    } finally {
      setWorking("");
      void meal;
    }
  }

  async function replaceExercise(exerciseId: number) {
    if (!plan) return;
    setWorking(`exercise-${exerciseId}`);
    try {
      const data = await api.post<{ plan: Plan }>(`/api/plans/${plan.id}/exercises/${exerciseId}/replace/`, {});
      setPlan(data.plan);
      setNote("Exercise swapped for an option that fits your equipment and level.");
    } catch (err) {
      handleError(err);
    } finally {
      setWorking("");
    }
  }

  async function toggleMeal(mealId: number, completed: boolean) {
    const date = dateForDay(monday, day);
    try {
      await api.post("/api/completions/meal/", { meal_id: mealId, date, completed });
      await loadCompletions();
    } catch (err) {
      handleError(err);
    }
  }

  async function toggleWorkout(workoutId: number, completed: boolean) {
    const date = dateForDay(monday, day);
    try {
      await api.post("/api/completions/workout/", { workout_day_id: workoutId, date, completed });
      await loadCompletions();
    } catch (err) {
      handleError(err);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  const completedMealIds = new Set(completions.meals.map((row) => row.meal_id));
  const completedWorkoutIds = new Set(completions.workouts.map((row) => row.workout_day_id));
  const selected = plan?.days.find((entry) => entry.day_index === day);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="section-title">Meal plan</p>
          <h1 className="mt-1 font-display text-2xl tracking-tight sm:text-3xl">
            {plan ? `Week of ${shortDate(dateForDay(monday, 1))}` : "Your weekly plan"}
          </h1>
          <p className="mt-1 text-sm text-muted">
            {plan
              ? `${plan.goal_label} · ${num(plan.calorie_target)} kcal target per day · version ${plan.version}`
              : "A plan needs your onboarding answers and an AI provider configured on the server."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {!isActive && plan && (
            <Button onClick={activate} loading={working === "activate"}>
              Set as active plan
            </Button>
          )}
          {plan && isActive && (
            <Button variant="ghost" onClick={() => setConfirmRegenerate(true)} loading={working === "generate"}>
              Regenerate the week
            </Button>
          )}
          <Link to="/app/history" className="btn-ghost">
            Plan history
          </Link>
        </div>
      </div>

      {error && <Alert tone="error">{error}</Alert>}
      {note && <Alert tone="info">{note}</Alert>}

      {!plan ? (
        <EmptyState
          icon="✦"
          title={ai?.configured ? "Build your first week" : "The AI provider is not configured"}
          body={
            ai?.configured
              ? "MIZAN will use your targets, meal slots, allergies, equipment, and training days. The result is checked before it is saved."
              : ai?.message || "Ask the owner of this instance to set the AI provider values on the server."
          }
          action={
            <Button onClick={generate} loading={working === "generate"} disabled={!ai?.configured}>
              {working === "generate" ? "Building your plan…" : "Generate my plan"}
            </Button>
          }
        />
      ) : (
        <>
          {working === "generate" && (
            <div className="card flex items-center gap-3 p-4 text-sm text-muted">
              <Spinner className="h-5 w-5 text-brand-600" />
              Building a new week. Keep this page open.
            </div>
          )}

          <div className="card overflow-hidden p-2">
            <div className="flex gap-1 overflow-x-auto" role="tablist" aria-label="Days of the week">
              {plan.days.map((entry) => {
                const date = dateForDay(monday, entry.day_index);
                const today = date === todayIso();
                return (
                  <button
                    key={entry.day_index}
                    role="tab"
                    aria-selected={day === entry.day_index}
                    onClick={() => {
                      setDay(entry.day_index);
                      setParams({ day: String(entry.day_index), ...(plan.status !== "active" ? { plan: String(plan.id) } : {}) });
                    }}
                    className={className(
                      "flex-1 rounded-xl px-3 py-2.5 text-center transition",
                      day === entry.day_index ? "bg-ink text-white" : "hover:bg-sand",
                    )}
                  >
                    <span className="block text-[10px] uppercase tracking-wider opacity-70">
                      {entry.weekday.slice(0, 3)}
                    </span>
                    <span className="block text-sm font-semibold">{entry.day_index}</span>
                    {today && <span className="mt-0.5 block text-[9px] uppercase">Today</span>}
                  </button>
                );
              })}
            </div>
          </div>

          {selected && (
            <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
              <section className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">{selected.weekday}</h2>
                    <p className="text-xs text-muted">{shortDate(dateForDay(monday, day))}</p>
                  </div>
                  {isActive && (
                    <Button variant="ghost" className="py-2 text-xs" onClick={() => setConfirmDay(true)} loading={working === "day"}>
                      Regenerate this day
                    </Button>
                  )}
                </div>

                <div className="card p-3">
                  <div className="grid grid-cols-4 gap-2 text-center">
                    {[
                      ["Energy", `${num(selected.totals.calories)} kcal`],
                      ["Protein", `${selected.totals.protein_g} g`],
                      ["Carbs", `${selected.totals.carbs_g} g`],
                      ["Fat", `${selected.totals.fat_g} g`],
                    ].map(([label, value]) => (
                      <div key={label} className="rounded-lg bg-sand px-2 py-2">
                        <p className="text-[10px] uppercase tracking-wide text-muted">{label}</p>
                        <p className="text-sm font-semibold">{value}</p>
                      </div>
                    ))}
                  </div>
                  {plan.calorie_target && (
                    <p className="mt-2 px-1 text-[11px] text-muted">
                      Daily target {num(plan.calorie_target)} kcal. Totals are estimates from the meal values.
                    </p>
                  )}
                </div>

                {selected.meals.map((meal) => {
                  const completed = completedMealIds.has(meal.id);
                  return (
                    <article key={meal.id} className={className("card p-4", completed && "border-brand-200 bg-brand-50/40")}>
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge tone="brand">{meal.label || meal.slot}</Badge>
                            <span className="text-xs text-muted">{num(meal.calories)} kcal</span>
                            {meal.prep_minutes && <span className="text-xs text-muted">· {meal.prep_minutes} min</span>}
                          </div>
                          <h3 className="mt-1.5 text-base font-semibold">{meal.name}</h3>
                          <p className="mt-0.5 text-xs text-muted">
                            Protein {meal.protein_g} g · Carbs {meal.carbs_g} g · Fat {meal.fat_g} g
                          </p>
                        </div>
                        <label className="flex cursor-pointer items-center gap-2 text-xs text-muted">
                          <input
                            type="checkbox"
                            className="h-4 w-4 rounded border-line text-brand-600"
                            checked={completed}
                            onChange={(event) => toggleMeal(meal.id, event.target.checked)}
                          />
                          Done
                        </label>
                      </div>

                      {meal.items.length > 0 && (
                        <ul className="mt-3 grid gap-1 text-xs text-muted sm:grid-cols-2">
                          {meal.items.map((item) => (
                            <li key={item.id} className="flex justify-between gap-2 rounded-lg bg-sand px-2.5 py-1.5">
                              <span className="truncate text-ink/80">{item.name}</span>
                              <span className="shrink-0">
                                {item.quantity ?? ""} {item.unit}
                              </span>
                            </li>
                          ))}
                        </ul>
                      )}

                      {meal.notes && <p className="mt-2 text-xs leading-relaxed text-muted">{meal.notes}</p>}
                      {meal.substitutions.length > 0 && (
                        <p className="mt-1 text-[11px] leading-relaxed text-muted">
                          Swap idea: {meal.substitutions.join(" · ")}
                        </p>
                      )}

                      {isActive && (
                        <div className="mt-3 flex justify-end">
                          <Button
                            variant="ghost"
                            className="py-1.5 text-xs"
                            loading={working === `meal-${meal.id}`}
                            onClick={() => setMealToReplace({ id: meal.id, name: meal.name })}
                          >
                            Replace meal
                          </Button>
                        </div>
                      )}
                    </article>
                  );
                })}
              </section>

              <aside className="space-y-4">
                <section className="rounded-2xl bg-ink p-5 text-white">
                  <p className="text-[11px] uppercase tracking-wider text-white/50">Training</p>
                  {selected.workout ? (
                    <>
                      <h2 className="mt-1 font-display text-lg font-semibold">
                        {selected.workout.is_rest ? "Rest and recover" : selected.workout.title}
                      </h2>
                      <p className="mt-1 text-xs text-white/60">
                        {selected.workout.is_rest
                          ? "Recovery day. Light movement is enough."
                          : `${selected.workout.focus || "Training"} · ${selected.workout.duration_minutes ?? "—"} min`}
                      </p>
                      {!selected.workout.is_rest && (
                        <>
                          <ul className="mt-3 space-y-2 text-sm">
                            {selected.workout.exercises.map((exercise) => (
                              <li key={exercise.id} className="rounded-xl bg-white/5 p-3">
                                <p className="font-medium">{exercise.name}</p>
                                <p className="text-[11px] text-white/60">
                                  {exercise.sets ? `${exercise.sets} sets` : ""}
                                  {exercise.reps ? ` × ${exercise.reps}` : ""}
                                  {exercise.duration_seconds ? ` · ${secondsLabel(exercise.duration_seconds)}` : ""}
                                  {exercise.rest_seconds ? ` · rest ${secondsLabel(exercise.rest_seconds)}` : ""}
                                </p>
                                {exercise.instructions && (
                                  <p className="mt-1 text-[11px] leading-relaxed text-white/70">{exercise.instructions}</p>
                                )}
                                {isActive && (
                                  <button
                                    onClick={() => replaceExercise(exercise.id)}
                                    disabled={working === `exercise-${exercise.id}`}
                                    className="mt-2 text-[11px] font-semibold text-accent-300 hover:underline disabled:opacity-60"
                                  >
                                    {working === `exercise-${exercise.id}` ? "Swapping…" : "Replace exercise"}
                                  </button>
                                )}
                              </li>
                            ))}
                          </ul>
                          <label className="mt-3 flex items-center gap-2 text-xs text-white/70">
                            <input
                              type="checkbox"
                              className="h-4 w-4 rounded border-white/30 bg-transparent"
                              checked={completedWorkoutIds.has(selected.workout.id)}
                              onChange={(event) => toggleWorkout(selected.workout!.id, event.target.checked)}
                            />
                            Mark session complete
                          </label>
                        </>
                      )}
                    </>
                  ) : (
                    <p className="mt-2 text-sm text-white/70">No training entry for this day.</p>
                  )}
                </section>

                <section className="card p-4">
                  <h2 className="text-sm font-semibold">Shopping list</h2>
                  {plan.shopping_list.length === 0 ? (
                    <p className="mt-2 text-xs text-muted">No shopping list in this plan.</p>
                  ) : (
                    <ul className="mt-2 max-h-64 space-y-1.5 overflow-y-auto pr-1 text-xs">
                      {plan.shopping_list.map((entry, index) => (
                        <li key={`${entry.item}-${index}`} className="flex justify-between gap-2 border-b border-line/60 pb-1.5">
                          <span className="text-ink/85">{entry.item}</span>
                          <span className="shrink-0 text-muted">{entry.quantity}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>

                {(plan.notes.length > 0 || plan.substitutions.length > 0) && (
                  <section className="card p-4 text-xs leading-relaxed text-muted">
                    <h2 className="text-sm font-semibold text-ink">Notes for the week</h2>
                    <ul className="mt-2 space-y-1.5">
                      {plan.notes.map((entry, index) => (
                        <li key={index}>• {entry}</li>
                      ))}
                      {plan.substitutions.map((entry, index) => (
                        <li key={`swap-${index}`}>↔ {entry}</li>
                      ))}
                    </ul>
                  </section>
                )}

                <p className="px-1 text-[11px] leading-relaxed text-muted">
                  Plan generated by {plan.provider_model || "the configured AI provider"} on {shortDate(plan.created_at.slice(0, 10))}. Values
                  are approximate. Follow the health disclaimer.
                </p>
                {plan.targets?.bmi && (
                  <p className="px-1 text-[11px] text-muted">
                    Calculation used: BMI {plan.targets.bmi}, energy target {num(plan.calorie_target)} kcal
                    (estimate).
                  </p>
                )}
              </aside>
            </div>
          )}
        </>
      )}

      <Modal
        open={confirmRegenerate}
        title="Regenerate the whole week?"
        onClose={() => setConfirmRegenerate(false)}
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirmRegenerate(false)}>
              Keep this week
            </Button>
            <Button
              onClick={() => {
                setConfirmRegenerate(false);
                void generate();
              }}
            >
              Regenerate
            </Button>
          </>
        }
      >
        You will get a new plan version. Your current plan stays in history and is archived, so nothing
        is lost. Meal and workout marks stay with the plan they belong to.
      </Modal>

      <Modal
        open={confirmDay}
        title={`Regenerate day ${day}?`}
        onClose={() => setConfirmDay(false)}
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirmDay(false)}>
              Cancel
            </Button>
            <Button onClick={regenerateDay}>Regenerate day</Button>
          </>
        }
      >
        The meals and the workout for this day are replaced. The old version is recorded in this plan's
        history.
      </Modal>

      <Modal
        open={mealToReplace !== null}
        title="Replace this meal?"
        onClose={() => setMealToReplace(null)}
        footer={
          <>
            <Button variant="ghost" onClick={() => setMealToReplace(null)}>
              Keep it
            </Button>
            <Button onClick={() => mealToReplace && replaceMeal(mealToReplace.id)}>Replace meal</Button>
          </>
        }
      >
        {mealToReplace?.name} will be replaced with a different meal that keeps your allergies,
        exclusions, meal slot, and about the same calories.
      </Modal>
    </div>
  );
}
