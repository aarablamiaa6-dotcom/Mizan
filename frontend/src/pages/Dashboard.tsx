import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ApiError, api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Alert, Badge, EmptyState, ProgressBar, Skeleton, Spinner } from "../components/ui";
import { className, greeting, kg, num, shortDate, todayIso } from "../lib/format";
import type { DashboardData } from "../lib/types";

const SLOT_ORDER = { breakfast: 0, snack: 1, lunch: 2, dinner: 3 } as const;

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);

  async function load() {
    try {
      const response = await api.get<DashboardData>(`/api/dashboard/?date=${todayIso()}`);
      setData(response);
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your dashboard.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function toggleMeal(mealId: number, completed: boolean) {
    if (!data) return;
    setBusyId(mealId);
    setData({
      ...data,
      today: {
        ...data.today,
        meals: data.today.meals.map((meal) => (meal.id === mealId ? { ...meal, completed } : meal)),
      },
    });
    try {
      await api.post("/api/completions/meal/", { meal_id: mealId, date: data.today.date, completed });
      void load();
    } catch {
      setError("Could not save that mark. Reload the page.");
    } finally {
      setBusyId(null);
    }
  }

  async function toggleWorkout(workoutId: number, completed: boolean) {
    if (!data) return;
    setBusyId(workoutId);
    try {
      await api.post("/api/completions/workout/", {
        workout_day_id: workoutId,
        date: data.today.date,
        completed,
      });
      void load();
    } catch {
      setError("Could not save that mark. Reload the page.");
    } finally {
      setBusyId(null);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-64" />
        <div className="grid gap-4 sm:grid-cols-3">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-72 w-full" />
      </div>
    );
  }

  if (error && !data) {
    return <Alert tone="error">{error}</Alert>;
  }
  if (!data) return null;

  const { today, plan, goal, weight, adherence, week, ai, profile } = data;
  const target = plan?.calorie_target ?? null;
  const macrosTarget = plan?.targets?.macros || {};
  const mealsDone = today.meals.filter((meal) => meal.completed).length;
  const sortedMeals = [...today.meals].sort(
    (a, b) => (SLOT_ORDER[a.slot] ?? 4) - (SLOT_ORDER[b.slot] ?? 4),
  );
  const chartData = weight.history.map((point) => ({
    date: shortDate(point.date).replace(" 2026", ""),
    weight: point.weight_kg,
  }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm text-muted">{today.weekday}, {shortDate(today.date)}</p>
          <h1 className="mt-0.5 font-display text-2xl tracking-tight sm:text-3xl">
            {greeting()}, {user?.first_name}.
          </h1>
          <p className="mt-1 text-sm text-muted">
            {plan
              ? `Active goal: ${goal?.label ?? plan.goal_label}. Plan version ${plan.version}.`
              : "One step left: build your first weekly plan."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/app/progress" className="btn-ghost py-2">
            Log weight
          </Link>
          <Link to="/app/profile" className="btn-ghost py-2">
            Edit profile
          </Link>
          <Link to="/app/plan" className="btn-primary py-2">
            {plan ? "Open meal plan" : "Generate plan"}
          </Link>
        </div>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {!ai.configured && (
        <Alert tone="warning" title="AI plan generation is not configured">
          {ai.message} Until then, your calculations, profile, and progress tracking still work.
        </Alert>
      )}

      {!plan ? (
        <EmptyState
          icon="✦"
          title="No active plan yet"
          body="Your estimates are ready. Generate a seven-day meal and workout plan that matches your meal slots, equipment, and schedule."
          action={
            <Link to="/app/plan" className="btn-primary mt-1">
              Generate my first plan
            </Link>
          }
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="card p-4">
              <p className="section-title">Today's energy</p>
              <p className="mt-1 font-display text-2xl font-semibold">
                {num(today.totals.calories)}
                <span className="text-sm font-normal text-muted"> / {num(target)} kcal</span>
              </p>
              <div className="mt-3">
                <ProgressBar value={today.totals.calories} max={target || 1} />
              </div>
              <p className="mt-2 text-xs text-muted">
                Target from your calculation. It is an estimate.
              </p>
            </div>
            <div className="card p-4">
              <p className="section-title">Today's macros</p>
              <div className="mt-2 space-y-2 text-xs">
                {[
                  ["Protein", today.totals.protein_g, macrosTarget.protein_g?.target],
                  ["Carbs", today.totals.carbs_g, macrosTarget.carbs_g?.target],
                  ["Fat", today.totals.fat_g, macrosTarget.fat_g?.target],
                ].map(([label, value, macroTarget]) => (
                  <div key={String(label)}>
                    <div className="flex justify-between text-muted">
                      <span>{label}</span>
                      <span className="font-medium text-ink">
                        {num(Number(value))} g / {num(macroTarget ? Number(macroTarget) : null)} g
                      </span>
                    </div>
                    <div className="mt-1">
                      <ProgressBar value={Number(value)} max={Number(macroTarget) || 1} tone="accent" />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="card p-4">
              <p className="section-title">This week</p>
              <p className="mt-1 font-display text-2xl font-semibold">
                {adherence.meals_completed}
                <span className="text-sm font-normal text-muted"> / {adherence.meals_planned} meals</span>
              </p>
              <div className="mt-3">
                <ProgressBar value={adherence.meals_completed} max={adherence.meals_planned || 1} />
              </div>
              <p className="mt-2 text-xs text-muted">
                Workouts: {adherence.workouts_completed} of {adherence.workouts_planned} done
              </p>
            </div>
          </div>

          <div className="grid min-w-0 gap-4 lg:grid-cols-[1.35fr_1fr]">
            <section className="card min-w-0 p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold">Today's meals</h2>
                <Badge tone="brand">{mealsDone}/{today.meals.length} done</Badge>
              </div>
              {sortedMeals.length === 0 ? (
                <p className="mt-4 text-sm text-muted">No meals planned for today. Check your meal slots in your profile.</p>
              ) : (
                <ul className="mt-4 space-y-2.5">
                  {sortedMeals.map((meal) => (
                    <li
                      key={meal.id}
                      className={className(
                        "flex items-start gap-3 rounded-xl border px-3.5 py-3 transition",
                        meal.completed ? "border-brand-200 bg-brand-50/60" : "border-line",
                      )}
                    >
                      <button
                        type="button"
                        onClick={() => toggleMeal(meal.id, !meal.completed)}
                        disabled={busyId === meal.id}
                        aria-pressed={meal.completed}
                        aria-label={`Mark ${meal.label || meal.slot} ${meal.completed ? "not complete" : "complete"}`}
                        className={className(
                          "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs transition",
                          meal.completed
                            ? "border-brand-600 bg-brand-600 text-white"
                            : "border-line bg-white text-transparent hover:border-brand-400",
                        )}
                      >
                        {busyId === meal.id ? <Spinner className="h-3 w-3" /> : "✓"}
                      </button>
                      <div className="min-w-0 flex-1">
                        <p className={className("text-sm font-medium", meal.completed && "line-through decoration-brand-400/60")}>
                          {meal.name}
                        </p>
                        <p className="text-xs text-muted">
                          {meal.label || meal.slot} · {num(meal.calories)} kcal · P{meal.protein_g} C{meal.carbs_g} F{meal.fat_g}
                        </p>
                        {meal.items.length > 0 && (
                          <p className="mt-1 truncate text-[11px] text-muted">
                            {meal.items
                              .map((item) => `${item.name}${item.quantity ? ` ${item.quantity}${item.unit}` : ""}`)
                              .join(" · ")}
                          </p>
                        )}
                      </div>
                      <Link
                        to={`/app/plan?day=${today.weekday ? week.find((day) => day.is_today)?.day_index ?? 1 : 1}`}
                        className="shrink-0 text-xs font-semibold text-brand-700 hover:underline"
                      >
                        View
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <div className="space-y-4">
              <section className="rounded-2xl bg-ink p-5 text-white">
                <p className="text-[11px] uppercase tracking-wider text-white/50">Today's training</p>
                {today.workout ? (
                  <>
                    <h2 className="mt-1 font-display text-lg font-semibold">
                      {today.workout.is_rest ? "Rest and recover" : today.workout.title}
                    </h2>
                    <p className="mt-1 text-xs text-white/60">
                      {today.workout.is_rest
                        ? "No training today. A short walk and good sleep help."
                        : `${today.workout.exercises.length} exercises · ${today.workout.duration_minutes ?? "—"} min`}
                    </p>
                    {!today.workout.is_rest && (
                      <button
                        onClick={() => toggleWorkout(today.workout!.id, !today.workout!.completed)}
                        disabled={busyId === today.workout.id}
                        className={className(
                          "mt-4 w-full rounded-xl px-4 py-2 text-sm font-semibold transition",
                          today.workout.completed
                            ? "bg-white/10 text-white hover:bg-white/15"
                            : "bg-accent-400 text-ink hover:bg-accent-300",
                        )}
                      >
                        {today.workout.completed ? "Mark as not done" : "Mark workout complete"}
                      </button>
                    )}
                    <Link to="/app/workouts" className="mt-3 block text-xs font-semibold text-accent-300 hover:underline">
                      See the full session
                    </Link>
                  </>
                ) : (
                  <p className="mt-2 text-sm text-white/70">No workout entry for today.</p>
                )}
              </section>

              <section className="card p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold">Weight trend</h2>
                  <Link to="/app/progress" className="text-xs font-semibold text-brand-700 hover:underline">
                    Details
                  </Link>
                </div>
                {weight.latest === null ? (
                  <p className="mt-3 text-sm text-muted">No weight logged yet. Add your first entry in Progress.</p>
                ) : (
                  <>
                    <div className="mt-1 flex items-baseline gap-2">
                      <span className="font-display text-2xl font-semibold">{kg(weight.latest)}</span>
                      {weight.trend_kg !== null && (
                        <span className={className("text-xs font-medium", weight.trend_kg <= 0 ? "text-brand-700" : "text-amber-700")}>
                          {weight.trend_kg > 0 ? "+" : ""}
                          {weight.trend_kg} kg in the log
                        </span>
                      )}
                    </div>
                    {goal?.target_weight_kg && (
                      <p className="text-xs text-muted">Target {kg(goal.target_weight_kg)}</p>
                    )}
                    {chartData.length > 1 && (
                      <div className="mt-3 h-28">
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={chartData}>
                            <CartesianGrid stroke="#E3E1D8" strokeDasharray="3 3" vertical={false} />
                            <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#67766F" }} tickLine={false} axisLine={false} />
                            <YAxis hide domain={["dataMin - 1", "dataMax + 1"]} />
                            <Tooltip
                              contentStyle={{ borderRadius: 12, border: "1px solid #E3E1D8", fontSize: 12 }}
                              formatter={(value: number) => [`${value} kg`, "Weight"]}
                            />
                            <Line type="monotone" dataKey="weight" stroke="#1F6B53" strokeWidth={2.5} dot={{ r: 2.5 }} />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    )}
                    <p className="mt-2 text-[11px] leading-relaxed text-muted">
                      Read the trend over weeks. Daily changes are normal and are not failure.
                    </p>
                  </>
                )}
              </section>
            </div>
          </div>

          <section className="card p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Week overview</h2>
              <Link to="/app/plan" className="text-xs font-semibold text-brand-700 hover:underline">
                Full plan
              </Link>
            </div>
            <div className="mt-4 grid grid-cols-7 gap-2">
              {week.map((day) => (
                <div
                  key={day.day_index}
                  className={className(
                    "rounded-xl border p-2 text-center",
                    day.is_today ? "border-brand-400 bg-brand-50" : "border-line",
                  )}
                >
                  <p className="text-[10px] uppercase tracking-wide text-muted">
                    {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][day.day_index - 1]}
                  </p>
                  <p className="mt-1 text-sm font-semibold">
                    {day.completed_meals}/{day.planned_meals}
                  </p>
                  <div className="mx-auto mt-1 h-1.5 w-full overflow-hidden rounded-full bg-line">
                    <div
                      className="h-full bg-brand-600"
                      style={{ width: `${day.planned_meals ? (day.completed_meals / day.planned_meals) * 100 : 0}%` }}
                    />
                  </div>
                  <p className={className("mt-1 text-[10px]", day.is_rest ? "text-muted" : "text-brand-700")}>
                    {day.is_rest ? "Rest" : day.workout_complete ? "Done" : "Train"}
                  </p>
                </div>
              ))}
            </div>
            <p className="mt-3 text-xs text-muted">
              {profile.weight_kg ? `Current weight ${kg(profile.weight_kg)}. ` : ""}
              {goal?.progress_percent !== null && goal?.progress_percent !== undefined
                ? `Goal progress ${goal.progress_percent}% of the way to ${kg(goal.target_weight_kg)}.`
                : "Set a target weight in your profile to see goal progress."}
            </p>
          </section>
        </>
      )}
    </div>
  );
}
