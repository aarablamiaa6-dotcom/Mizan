import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, api } from "../lib/api";
import { Alert, Badge, EmptyState, Skeleton } from "../components/ui";
import { className, secondsLabel, shortDate, todayIso, weekdayFor } from "../lib/format";
import type { Plan } from "../lib/types";

interface Completions {
  meals: { meal_id: number; date: string }[];
  workouts: { workout_day_id: number; date: string }[];
}

function mondayOf(dateIso: string): string {
  const date = new Date(`${dateIso}T00:00:00`);
  date.setDate(date.getDate() - (weekdayFor(dateIso) - 1));
  return date.toISOString().slice(0, 10);
}

function dateForDay(monday: string, index: number): string {
  const date = new Date(`${monday}T00:00:00`);
  date.setDate(date.getDate() + index - 1);
  return date.toISOString().slice(0, 10);
}

export default function Workouts() {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [completed, setCompleted] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const monday = mondayOf(todayIso());
  const today = todayIso();

  async function load() {
    try {
      const active = await api.get<{ plan: Plan | null }>("/api/plans/active/");
      setPlan(active.plan);
      const marks = await api.get<Completions>(`/api/completions/?start=${dateForDay(monday, 1)}&end=${dateForDay(monday, 7)}`);
      setCompleted(new Set(marks.workouts.map((row) => row.workout_day_id)));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your workouts.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function toggle(workoutId: number, dayIndex: number, next: boolean) {
    try {
      await api.post("/api/completions/workout/", {
        workout_day_id: workoutId,
        date: dateForDay(monday, dayIndex),
        completed: next,
      });
      setCompleted((current) => {
        const copy = new Set(current);
        if (next) copy.add(workoutId);
        else copy.delete(workoutId);
        return copy;
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save that mark.");
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-56" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-32 w-full" />
      </div>
    );
  }

  const trainingDays = plan?.days.filter((day) => day.workout && !day.workout.is_rest) ?? [];

  return (
    <div className="space-y-5">
      <div>
        <p className="section-title">Training</p>
        <h1 className="mt-1 font-display text-2xl tracking-tight sm:text-3xl">Your week of training</h1>
        <p className="mt-1 text-sm text-muted">
          {plan
            ? `${trainingDays.length} training days · ${plan.days.length - trainingDays.length} rest days · version ${plan.version}`
            : "No active plan yet."}
        </p>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {!plan ? (
        <EmptyState
          icon="◭"
          title="No workouts yet"
          body="Generate a weekly plan to get training days that match your equipment, experience, and session length."
          action={
            <Link to="/app/plan" className="btn-primary">
              Go to plan
            </Link>
          }
        />
      ) : trainingDays.length === 0 ? (
        <EmptyState icon="◭" title="This plan has no training days" body="Update your training days in your profile, then regenerate the plan." />
      ) : (
        <div className="space-y-4">
          {plan.days.map((day) => {
            const workout = day.workout;
            if (!workout) return null;
            const date = dateForDay(monday, day.day_index);
            const isToday = date === today;
            const isFuture = date > today;
            const done = completed.has(workout.id);
            return (
              <section
                key={day.day_index}
                className={className(
                  "card p-4",
                  isToday && "border-brand-300 ring-1 ring-brand-200",
                  done && "bg-brand-50/40",
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={isToday ? "accent" : "neutral"}>
                        {day.weekday} · {shortDate(date)}
                      </Badge>
                      {isToday && <Badge tone="brand">Today</Badge>}
                      {workout.is_rest && <Badge tone="neutral">Rest day</Badge>}
                    </div>
                    <h2 className="mt-1.5 text-base font-semibold">
                      {workout.is_rest ? "Rest and recover" : workout.title}
                    </h2>
                    {!workout.is_rest && (
                      <p className="text-xs text-muted">
                        {workout.focus || "General"} · {workout.duration_minutes ?? "—"} min ·{" "}
                        {workout.exercises.length} exercises
                      </p>
                    )}
                  </div>
                  {!workout.is_rest && (
                    <label className="flex items-center gap-2 text-xs text-muted">
                      <input
                        type="checkbox"
                        className="h-4 w-4 rounded border-line text-brand-600"
                        checked={done}
                        disabled={isFuture}
                        onChange={(event) => toggle(workout.id, day.day_index, event.target.checked)}
                      />
                      {isFuture ? "Not yet" : "Complete"}
                    </label>
                  )}
                </div>

                {!workout.is_rest && (
                  <div className="mt-3 grid gap-2 md:grid-cols-2">
                    {workout.exercises.map((exercise) => (
                      <div key={exercise.id} className="rounded-xl border border-line px-3 py-2.5">
                        <p className="text-sm font-medium">{exercise.name}</p>
                        <p className="text-[11px] text-muted">
                          {exercise.sets ? `${exercise.sets} sets` : ""}
                          {exercise.reps ? ` × ${exercise.reps}` : ""}
                          {exercise.duration_seconds ? ` · ${secondsLabel(exercise.duration_seconds)}` : ""}
                          {exercise.rest_seconds ? ` · rest ${secondsLabel(exercise.rest_seconds)}` : ""}
                        </p>
                        {exercise.instructions && (
                          <p className="mt-1 text-[11px] leading-relaxed text-muted">{exercise.instructions}</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
                {workout.is_rest && (
                  <p className="mt-2 text-xs leading-relaxed text-muted">
                    Rest is part of the plan. A short walk, water, and sleep help recovery.
                  </p>
                )}
              </section>
            );
          })}
          <p className="px-1 text-[11px] leading-relaxed text-muted">
            Swap any exercise from the meal plan page. Stop if you feel pain or dizziness, and ask a
            professional if you are unsure.
          </p>
        </div>
      )}
    </div>
  );
}
