import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ApiError, api } from "../lib/api";
import { Alert, Button, Field, ProgressBar, Skeleton, TextInput } from "../components/ui";
import { kg, num, shortDate, todayIso } from "../lib/format";
import type { DashboardData, ProgressData } from "../lib/types";

export default function ProgressPage() {
  const [data, setData] = useState<ProgressData | null>(null);
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({ measured_on: todayIso(), weight_kg: "", waist_cm: "", note: "" });

  async function load() {
    try {
      const [progress, board] = await Promise.all([
        api.get<ProgressData>("/api/progress/"),
        api.get<DashboardData>("/api/dashboard/"),
      ]);
      setData(progress);
      setDashboard(board);
      setForm((current) => ({
        ...current,
        weight_kg: current.weight_kg || (progress.summary.latest ? String(progress.summary.latest) : ""),
      }));
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your progress.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setNote("");
    setError("");
    if (!form.weight_kg) {
      setError("Enter your weight in kg.");
      return;
    }
    setSaving(true);
    try {
      await api.post("/api/progress/", {
        measured_on: form.measured_on,
        weight_kg: Number(form.weight_kg),
        waist_cm: form.waist_cm ? Number(form.waist_cm) : null,
        note: form.note,
      });
      setNote("Entry saved. Your dashboard now uses the newest weight.");
      setForm({ ...form, note: "", waist_cm: "" });
      await load();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.fields.weight_kg || err.fields.measured_on || err.fields.waist_cm || err.message);
      } else {
        setError("Could not save this entry.");
      }
    } finally {
      setSaving(false);
    }
  }

  async function remove(id: number) {
    try {
      await api.delete(`/api/progress/${id}/`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete this entry.");
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-56" />
        <Skeleton className="h-64 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }
  if (!data) return <Alert tone="error">{error || "Could not load your progress."}</Alert>;

  const chart = data.results
    .slice()
    .reverse()
    .map((entry) => ({ date: shortDate(entry.measured_on), weight: entry.weight_kg, waist: entry.waist_cm }));

  return (
    <div className="space-y-5">
      <div>
        <p className="section-title">Progress</p>
        <h1 className="mt-1 font-display text-2xl tracking-tight sm:text-3xl">Trends, not daily noise</h1>
        <p className="mt-1 text-sm text-muted">
          Log your weight at the same time of day. Read the line, not one point.
        </p>
      </div>

      {error && <Alert tone="error">{error}</Alert>}
      {note && <Alert tone="success">{note}</Alert>}

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card p-4">
          <p className="section-title">Latest weight</p>
          <p className="mt-1 font-display text-2xl font-semibold">{kg(data.summary.latest)}</p>
          <p className="text-xs text-muted">
            {data.summary.count} {data.summary.count === 1 ? "entry" : "entries"}
          </p>
        </div>
        <div className="card p-4">
          <p className="section-title">Change in log</p>
          <p className="mt-1 font-display text-2xl font-semibold">
            {data.summary.change_kg === null ? "—" : `${data.summary.change_kg > 0 ? "+" : ""}${data.summary.change_kg} kg`}
          </p>
          <p className="text-xs text-muted">First to latest entry</p>
        </div>
        <div className="card p-4">
          <p className="section-title">Goal progress</p>
          <p className="mt-1 font-display text-2xl font-semibold">
            {data.summary.progress_percent !== undefined ? `${data.summary.progress_percent}%` : "—"}
          </p>
          {data.summary.target_weight_kg && (
            <>
              <div className="mt-2">
                <ProgressBar value={data.summary.progress_percent || 0} max={100} />
              </div>
              <p className="mt-1 text-xs text-muted">Target {kg(data.summary.target_weight_kg)}</p>
            </>
          )}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.5fr_1fr]">
        <section className="card p-5">
          <h2 className="text-base font-semibold">Weight over time</h2>
          {chart.length < 2 ? (
            <p className="mt-3 text-sm text-muted">
              Add at least two entries to see a trend. One measurement is only a snapshot.
            </p>
          ) : (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chart}>
                  <CartesianGrid stroke="#E3E1D8" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#67766F" }} tickLine={false} axisLine={false} />
                  <YAxis
                    domain={["dataMin - 1", "dataMax + 1"]}
                    tick={{ fontSize: 11, fill: "#67766F" }}
                    tickLine={false}
                    axisLine={false}
                    width={38}
                  />
                  <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid #E3E1D8", fontSize: 12 }} />
                  <Line type="monotone" dataKey="weight" name="Weight (kg)" stroke="#1F6B53" strokeWidth={2.5} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
          <p className="mt-2 text-[11px] leading-relaxed text-muted">
            Daily weight changes come from water, salt, and food mass. A trend over 2–4 weeks is the useful
            signal. If the plan does not fit your trend, review it instead of cutting calories hard.
          </p>
        </section>

        <section className="card p-5">
          <h2 className="text-base font-semibold">Log a measurement</h2>
          <form className="mt-3 space-y-3" onSubmit={submit} noValidate>
            <Field label="Date" htmlFor="measured_on">
              <TextInput
                id="measured_on"
                type="date"
                max={todayIso()}
                value={form.measured_on}
                onChange={(event) => setForm({ ...form, measured_on: event.target.value })}
              />
            </Field>
            <Field label="Weight (kg)" htmlFor="progress-weight">
              <TextInput
                id="progress-weight"
                type="number"
                step="0.1"
                min={30}
                max={300}
                value={form.weight_kg}
                onChange={(event) => setForm({ ...form, weight_kg: event.target.value })}
              />
            </Field>
            <Field label="Waist (cm)" htmlFor="progress-waist" optional>
              <TextInput
                id="progress-waist"
                type="number"
                step="0.1"
                min={40}
                max={200}
                value={form.waist_cm}
                onChange={(event) => setForm({ ...form, waist_cm: event.target.value })}
              />
            </Field>
            <Field label="Note" htmlFor="progress-note" optional>
              <TextInput
                id="progress-note"
                value={form.note}
                placeholder="Slept well, trained twice"
                onChange={(event) => setForm({ ...form, note: event.target.value })}
              />
            </Field>
            <Button type="submit" loading={saving} className="w-full">
              Save entry
            </Button>
          </form>
        </section>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="card p-5">
          <h2 className="text-base font-semibold">Weekly review</h2>
          {dashboard ? (
            <div className="mt-3 space-y-4 text-sm">
              <div>
                <div className="flex justify-between text-xs text-muted">
                  <span>Meals this week</span>
                  <span className="font-medium text-ink">
                    {dashboard.adherence.meals_completed} / {dashboard.adherence.meals_planned}
                  </span>
                </div>
                <div className="mt-1.5">
                  <ProgressBar value={dashboard.adherence.meals_completed} max={dashboard.adherence.meals_planned || 1} />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs text-muted">
                  <span>Workouts this week</span>
                  <span className="font-medium text-ink">
                    {dashboard.adherence.workouts_completed} / {dashboard.adherence.workouts_planned}
                  </span>
                </div>
                <div className="mt-1.5">
                  <ProgressBar value={dashboard.adherence.workouts_completed} max={dashboard.adherence.workouts_planned || 1} tone="accent" />
                </div>
              </div>
              <p className="text-xs leading-relaxed text-muted">
                {dashboard.adherence.meals_planned === 0
                  ? "No plan is active this week. Generate one to track adherence."
                  : dashboard.weight.trend_kg !== null && dashboard.weight.trend_kg < -0.2
                    ? "Your weight trend is going down. Keep the same plan and review again next week."
                    : "If the week felt too hard, reduce a small part of the plan — not the whole routine. Consistency first."}
              </p>
            </div>
          ) : (
            <p className="mt-3 text-sm text-muted">Load a plan to see adherence.</p>
          )}
        </section>

        <section className="card p-5">
          <h2 className="text-base font-semibold">History</h2>
          {data.results.length === 0 ? (
            <p className="mt-3 text-sm text-muted">No entries yet. Your first entry becomes your starting point.</p>
          ) : (
            <ul className="mt-3 max-h-72 divide-y divide-line overflow-y-auto pr-1 text-sm">
              {data.results.map((entry) => (
                <li key={entry.id} className="flex items-center justify-between gap-3 py-2">
                  <div className="min-w-0">
                    <p className="font-medium">{kg(entry.weight_kg)}</p>
                    <p className="text-xs text-muted">
                      {shortDate(entry.measured_on)}
                      {entry.waist_cm ? ` · waist ${num(entry.waist_cm)} cm` : ""}
                      {entry.note ? ` · ${entry.note}` : ""}
                    </p>
                  </div>
                  <button
                    onClick={() => remove(entry.id)}
                    className="shrink-0 text-xs font-semibold text-red-600 hover:underline"
                  >
                    Delete
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
