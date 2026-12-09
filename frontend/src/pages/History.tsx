import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, api } from "../lib/api";
import { Alert, Badge, Button, EmptyState, Modal, Skeleton } from "../components/ui";
import { num, shortDate } from "../lib/format";
import type { PlanSummary } from "../lib/types";

export default function History() {
  const [plans, setPlans] = useState<PlanSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [working, setWorking] = useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<PlanSummary | null>(null);

  async function load() {
    try {
      const data = await api.get<{ results: PlanSummary[] }>("/api/plans/");
      setPlans(data.results);
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load plan history.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function activate(id: number) {
    setWorking(id);
    try {
      await api.post(`/api/plans/${id}/activate/`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not activate that plan.");
    } finally {
      setWorking(null);
    }
  }

  async function remove() {
    if (!deleteTarget) return;
    const target = deleteTarget;
    setDeleteTarget(null);
    setWorking(target.id);
    try {
      await api.delete(`/api/plans/${target.id}/delete/`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete that plan.");
    } finally {
      setWorking(null);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-56" />
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-24 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="section-title">Plan history</p>
          <h1 className="mt-1 font-display text-2xl tracking-tight sm:text-3xl">Every version, kept</h1>
          <p className="mt-1 text-sm text-muted">
            Regenerating a plan creates a new version. Older versions stay here.
          </p>
        </div>
        <Link to="/app/plan" className="btn-ghost">
          Back to plan
        </Link>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {plans.length === 0 ? (
        <EmptyState
          icon="◇"
          title="No plans yet"
          body="Generate your first weekly plan. Each new version will appear here."
          action={
            <Link to="/app/plan" className="btn-primary">
              Go to plan
            </Link>
          }
        />
      ) : (
        <ul className="space-y-3">
          {plans.map((plan) => (
            <li key={plan.id} className="card p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-semibold">Version {plan.version}</h2>
                    <Badge tone={plan.status === "active" ? "accent" : "neutral"}>
                      {plan.status === "active" ? "Active" : "Archived"}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted">
                    {plan.goal_label} · {num(plan.calorie_target)} kcal target ·{" "}
                    {plan.week_start ? `week of ${shortDate(plan.week_start)}` : shortDate(plan.created_at.slice(0, 10))} ·{" "}
                    {plan.provider_model || "unknown model"}
                  </p>
                  {plan.summary && <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">{plan.summary}</p>}
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to={`/app/plan?plan=${plan.id}`} className="btn-ghost py-1.5 text-xs">
                    View
                  </Link>
                  {plan.status !== "active" && (
                    <>
                      <Button className="py-1.5 text-xs" onClick={() => activate(plan.id)} loading={working === plan.id}>
                        Set active
                      </Button>
                      <Button variant="ghost" className="py-1.5 text-xs" onClick={() => setDeleteTarget(plan)}>
                        Delete
                      </Button>
                    </>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      <Modal
        open={deleteTarget !== null}
        title="Delete this plan version?"
        onClose={() => setDeleteTarget(null)}
        footer={
          <>
            <Button variant="ghost" onClick={() => setDeleteTarget(null)}>
              Keep it
            </Button>
            <Button variant="danger" onClick={remove}>
              Delete version
            </Button>
          </>
        }
      >
        Version {deleteTarget?.version} and its meals, workouts, and completion marks will be removed. This
        cannot be undone.
      </Modal>
    </div>
  );
}
