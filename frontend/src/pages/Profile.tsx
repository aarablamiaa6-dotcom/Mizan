import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApiError, api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Alert, Badge, Button, Field, Modal, Select, Skeleton, TextInput } from "../components/ui";
import { className, num, shortDate } from "../lib/format";
import type { AiStatus, Estimates, Goal, NutritionPreferences, Profile, TrainingPreferences } from "../lib/types";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const EQUIPMENT = [
  ["none", "No equipment"],
  ["bodyweight", "Bodyweight"],
  ["dumbbells", "Dumbbells"],
  ["bands", "Bands"],
  ["machines", "Machines"],
  ["full_gym", "Full gym"],
];
const CUISINES = ["Moroccan", "Mediterranean", "Middle Eastern", "European", "Asian", "North American", "Latin American", "African"];

function toggle(list: string[], value: string) {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

export default function ProfilePage() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const [saving, setSaving] = useState("");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [goal, setGoal] = useState<Goal | null>(null);
  const [nutrition, setNutrition] = useState<NutritionPreferences | null>(null);
  const [training, setTraining] = useState<TrainingPreferences | null>(null);
  const [estimates, setEstimates] = useState<Estimates | null>(null);
  const [ai, setAi] = useState<AiStatus | null>(null);
  const [passwords, setPasswords] = useState({ current: "", next: "", confirm: "" });
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");

  async function load() {
    try {
      const [profileData, goalData, nutritionData, trainingData, estimateData, aiStatus] = await Promise.all([
        api.get<Profile>("/api/me/profile/"),
        api.get<Goal | null>("/api/me/goal/"),
        api.get<NutritionPreferences>("/api/me/nutrition-preferences/"),
        api.get<TrainingPreferences>("/api/me/training-preferences/"),
        api.get<Estimates>("/api/me/estimates/"),
        api.get<AiStatus>("/api/me/ai-status/"),
      ]);
      setProfile(profileData);
      setGoal(goalData);
      setNutrition(nutritionData);
      setTraining(trainingData);
      setEstimates(estimateData);
      setAi(aiStatus);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your profile.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  function feedback(message: string) {
    setSaved(message);
    window.setTimeout(() => setSaved(""), 4000);
  }

  function handleError(err: unknown) {
    if (err instanceof ApiError) {
      const fields = Object.entries(err.fields || {}).map(([key, value]) => `${key.replace(/_/g, " ")}: ${value}`);
      setError([err.message, ...fields].join(" "));
    } else {
      setError("Could not save.");
    }
  }

  async function saveProfile() {
    if (!profile) return;
    setSaving("profile");
    setError("");
    try {
      const data = await api.patch<{ profile: Profile; estimates: Estimates }>("/api/me/profile/", {
        date_of_birth: profile.date_of_birth || null,
        height_cm: profile.height_cm || null,
        weight_kg: profile.weight_kg || null,
        waist_cm: profile.waist_cm || null,
        sex: profile.sex,
        activity_level: profile.activity_level,
        sleep_hours: profile.sleep_hours || null,
      });
      setProfile(data.profile);
      setEstimates(data.estimates);
      feedback("Body and lifestyle answers saved. Estimates recalculated.");
    } catch (err) {
      handleError(err);
    } finally {
      setSaving("");
    }
  }

  async function saveGoal() {
    if (!goal) return;
    setSaving("goal");
    setError("");
    try {
      const data = await api.put<{ goal: Goal; estimates: Estimates }>("/api/me/goal/", {
        goal_type: goal.goal_type,
        target_weight_kg: goal.target_weight_kg || null,
        focus_note: goal.focus_note,
      });
      setGoal(data.goal);
      setEstimates(data.estimates);
      feedback("Goal updated. Estimates recalculated.");
    } catch (err) {
      handleError(err);
    } finally {
      setSaving("");
    }
  }

  async function saveNutrition() {
    if (!nutrition) return;
    setSaving("nutrition");
    setError("");
    try {
      const data = await api.put<NutritionPreferences>("/api/me/nutrition-preferences/", nutrition);
      setNutrition(data);
      feedback("Meal preferences saved. Regenerate a plan to apply them.");
    } catch (err) {
      handleError(err);
    } finally {
      setSaving("");
    }
  }

  async function saveTraining() {
    if (!training) return;
    setSaving("training");
    setError("");
    try {
      const data = await api.put<TrainingPreferences>("/api/me/training-preferences/", training);
      setTraining(data);
      feedback("Training preferences saved. Regenerate a plan to apply them.");
    } catch (err) {
      handleError(err);
    } finally {
      setSaving("");
    }
  }

  async function changePassword() {
    setSaving("password");
    setError("");
    try {
      await api.post("/api/auth/password/change/", {
        current_password: passwords.current,
        password: passwords.next,
        password_confirmation: passwords.confirm,
      });
      setPasswords({ current: "", next: "", confirm: "" });
      feedback("Password updated.");
    } catch (err) {
      handleError(err);
    } finally {
      setSaving("");
    }
  }

  async function exportData() {
    try {
      const response = await fetch("/api/me/export/", { credentials: "same-origin" });
      if (!response.ok) throw new Error("export failed");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "mizan-data-export.json";
      link.click();
      URL.revokeObjectURL(url);
      feedback("Your data export was downloaded.");
    } catch {
      setError("Could not export your data. Try again.");
    }
  }

  async function deleteAccount() {
    setSaving("delete");
    setError("");
    try {
      await api.post("/api/me/delete/", { password: deletePassword });
      await signOut().catch(() => undefined);
      navigate("/", { replace: true });
    } catch (err) {
      handleError(err);
      setSaving("");
    }
  }

  if (loading || !profile || !nutrition || !training) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-56" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div>
        <p className="section-title">Profile</p>
        <h1 className="mt-1 font-display text-2xl tracking-tight sm:text-3xl">
          {user?.first_name} {user?.last_name}
        </h1>
        <p className="mt-1 text-sm text-muted">
          {user?.email} · {user?.phone} {user?.email_verified ? "· email verified" : "· email not verified"}
        </p>
      </div>

      {error && <Alert tone="error">{error}</Alert>}
      {saved && <Alert tone="success">{saved}</Alert>}

      <section className="card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold">Your estimates</h2>
          <Badge tone="brand">Approximate · formula v{estimates?.version}</Badge>
        </div>
        {!estimates?.available ? (
          <p className="mt-3 text-sm text-muted">
            Some data is missing: {estimates?.missing.join(", ").replace(/_/g, " ") || "add your body data and goal"}.
          </p>
        ) : (
          <>
            <div className="mt-3 grid gap-3 sm:grid-cols-4">
              {[
                ["BMI", String(estimates.bmi), estimates.bmi_category || "", "Screening only"],
                ["Resting energy", `${num(estimates.bmr)}`, "kcal/day", "Mifflin-St Jeor"],
                ["Daily needs", `${num(estimates.tdee)}`, "kcal/day", "With activity"],
                ["Target", `${num(estimates.calories)}`, "kcal/day", "With safe limits"],
              ].map(([label, value, unit, note]) => (
                <div key={label} className="rounded-xl bg-sand p-3">
                  <p className="text-[10px] uppercase tracking-wide text-muted">{label}</p>
                  <p className="font-display text-xl font-semibold">{value}</p>
                  <p className="text-[11px] text-muted">
                    {unit} · {note}
                  </p>
                </div>
              ))}
            </div>
            <div className="mt-3 grid gap-2 text-xs sm:grid-cols-3">
              {(["protein_g", "carbs_g", "fat_g"] as const).map((key) => {
                const macro = estimates.macros[key];
                return (
                  <div key={key} className="rounded-lg border border-line px-3 py-2">
                    <span className="capitalize text-muted">{key.replace("_g", "")}</span>{" "}
                    <span className="font-medium">
                      {macro ? `${macro.min}–${macro.max} g` : "—"}
                    </span>
                    {macro && <span className="text-muted"> · aim {macro.target} g</span>}
                  </div>
                );
              })}
            </div>
            {estimates.progress.weekly_rate_kg && (
              <p className="mt-3 text-xs leading-relaxed text-muted">
                Expected change: {estimates.progress.weekly_rate_kg.min} to {estimates.progress.weekly_rate_kg.max} kg
                per week (a range, not a promise). Next review:{" "}
                {shortDate(estimates.progress.review_date)}.
              </p>
            )}
            {estimates.calorie_note && <p className="mt-1 text-xs text-muted">{estimates.calorie_note}</p>}
            {estimates.warnings.map((warning, index) => (
              <p key={index} className="mt-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-900">
                {warning}
              </p>
            ))}
          </>
        )}
        <p className="mt-3 text-[11px] leading-relaxed text-muted">
          Formulas use height, weight, age, sex constant, and activity level. They cannot measure body fat
          or metabolism. See the{" "}
          <Link to="/disclaimer" className="font-semibold text-brand-700 hover:underline">
            health disclaimer
          </Link>
          .
        </p>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Body and lifestyle</h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <Field label="Date of birth" htmlFor="p-dob">
            <TextInput
              id="p-dob"
              type="date"
              value={profile.date_of_birth || ""}
              onChange={(event) => setProfile({ ...profile, date_of_birth: event.target.value })}
            />
          </Field>
          <Field label="Height (cm)" htmlFor="p-height">
            <TextInput
              id="p-height"
              type="number"
              step="0.1"
              value={profile.height_cm || ""}
              onChange={(event) => setProfile({ ...profile, height_cm: event.target.value })}
            />
          </Field>
          <Field label="Weight (kg)" htmlFor="p-weight">
            <TextInput
              id="p-weight"
              type="number"
              step="0.1"
              value={profile.weight_kg || ""}
              onChange={(event) => setProfile({ ...profile, weight_kg: event.target.value })}
            />
          </Field>
          <Field label="Waist (cm)" htmlFor="p-waist" optional>
            <TextInput
              id="p-waist"
              type="number"
              step="0.1"
              value={profile.waist_cm || ""}
              onChange={(event) => setProfile({ ...profile, waist_cm: event.target.value })}
            />
          </Field>
          <Field label="Sex used by the formula" htmlFor="p-sex" hint="Optional. ‘Prefer not to say’ uses the average constant.">
            <Select
              id="p-sex"
              value={profile.sex}
              onChange={(event) => setProfile({ ...profile, sex: event.target.value as Profile["sex"] })}
            >
              <option value="unspecified">Prefer not to say</option>
              <option value="female">Female</option>
              <option value="male">Male</option>
            </Select>
          </Field>
          <Field label="Activity level" htmlFor="p-activity">
            <Select
              id="p-activity"
              value={profile.activity_level}
              onChange={(event) => setProfile({ ...profile, activity_level: event.target.value })}
            >
              <option value="">Choose one</option>
              <option value="sedentary">Sedentary</option>
              <option value="light">Lightly active</option>
              <option value="moderate">Moderately active</option>
              <option value="very_active">Very active</option>
            </Select>
          </Field>
          <Field label="Sleep (hours)" htmlFor="p-sleep" optional>
            <TextInput
              id="p-sleep"
              type="number"
              step="0.5"
              value={profile.sleep_hours || ""}
              onChange={(event) => setProfile({ ...profile, sleep_hours: event.target.value })}
            />
          </Field>
        </div>
        <div className="mt-4 flex justify-end">
          <Button onClick={saveProfile} loading={saving === "profile"}>
            Save body data
          </Button>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Goal</h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-3">
          <Field label="Goal" htmlFor="p-goal">
            <Select
              id="p-goal"
              value={goal?.goal_type || ""}
              onChange={(event) =>
                setGoal(
                  goal
                    ? { ...goal, goal_type: event.target.value }
                    : {
                        id: 0,
                        goal_type: event.target.value,
                        target_weight_kg: null,
                        focus_note: "",
                        is_active: true,
                        created_at: "",
                      },
                )
              }
            >
              <option value="" disabled>
                Choose a goal
              </option>
              <option value="weight_loss">Weight loss</option>
              <option value="weight_gain">Weight gain</option>
              <option value="muscle_gain">Muscle gain</option>
              <option value="recomposition">Body recomposition</option>
              <option value="maintenance">Weight maintenance</option>
              <option value="general_fitness">General fitness</option>
            </Select>
          </Field>
          <Field label="Target weight (kg)" htmlFor="p-target" optional>
            <TextInput
              id="p-target"
              type="number"
              step="0.1"
              value={goal?.target_weight_kg || ""}
              onChange={(event) =>
                setGoal((current) =>
                  current ? { ...current, target_weight_kg: event.target.value } : current,
                )
              }
            />
          </Field>
          <Field label="Focus note" htmlFor="p-focus" optional>
            <TextInput
              id="p-focus"
              value={goal?.focus_note || ""}
              onChange={(event) =>
                setGoal((current) => (current ? { ...current, focus_note: event.target.value } : current))
              }
            />
          </Field>
        </div>
        <div className="mt-4 flex justify-end">
          <Button onClick={saveGoal} loading={saving === "goal"} disabled={!goal?.goal_type}>
            Save goal
          </Button>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Meals and food</h2>
        <div className="mt-3 space-y-4">
          <div>
            <p className="label">Main meals</p>
            <div className="flex flex-wrap gap-2">
              {["breakfast", "lunch", "dinner"].map((slot) => (
                <button
                  key={slot}
                  type="button"
                  aria-pressed={nutrition.meal_slots.includes(slot)}
                  onClick={() => setNutrition({ ...nutrition, meal_slots: toggle(nutrition.meal_slots, slot) })}
                  className={className(
                    "chip border capitalize",
                    nutrition.meal_slots.includes(slot)
                      ? "border-brand-600 bg-brand-50 text-brand-800"
                      : "border-line text-muted",
                  )}
                >
                  {slot}
                </button>
              ))}
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Field label="Snacks per day" htmlFor="p-snacks">
              <Select
                id="p-snacks"
                value={nutrition.snacks_per_day}
                onChange={(event) => setNutrition({ ...nutrition, snacks_per_day: Number(event.target.value) })}
              >
                {[0, 1, 2, 3].map((count) => (
                  <option key={count} value={count}>
                    {count}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Dietary pattern" htmlFor="p-diet">
              <Select
                id="p-diet"
                value={nutrition.dietary_pattern}
                onChange={(event) => setNutrition({ ...nutrition, dietary_pattern: event.target.value })}
              >
                <option value="none">No restriction</option>
                <option value="vegetarian">Vegetarian</option>
                <option value="vegan">Vegan</option>
                <option value="pescatarian">Pescatarian</option>
                <option value="halal">Halal</option>
                <option value="gluten_free">Gluten free</option>
                <option value="lactose_free">Lactose free</option>
                <option value="other">Other</option>
              </Select>
            </Field>
            <Field label="Allergies" htmlFor="p-allergies" hint="Comma separated.">
              <TextInput
                id="p-allergies"
                value={nutrition.allergies}
                onChange={(event) => setNutrition({ ...nutrition, allergies: event.target.value })}
              />
            </Field>
            <Field label="Foods you avoid" htmlFor="p-dislikes" hint="Comma separated.">
              <TextInput
                id="p-dislikes"
                value={nutrition.dislikes}
                onChange={(event) => setNutrition({ ...nutrition, dislikes: event.target.value })}
              />
            </Field>
            <Field label="Favourite foods" htmlFor="p-favorites" optional>
              <TextInput
                id="p-favorites"
                value={nutrition.favorite_foods}
                onChange={(event) => setNutrition({ ...nutrition, favorite_foods: event.target.value })}
              />
            </Field>
            <Field label="Cooking time limit (min)" htmlFor="p-cooking" optional>
              <TextInput
                id="p-cooking"
                type="number"
                value={nutrition.cooking_minutes ?? ""}
                onChange={(event) =>
                  setNutrition({ ...nutrition, cooking_minutes: event.target.value ? Number(event.target.value) : null })
                }
              />
            </Field>
            <Field label="Cooking skill" htmlFor="p-skill">
              <Select
                id="p-skill"
                value={nutrition.cooking_skill || "beginner"}
                onChange={(event) => setNutrition({ ...nutrition, cooking_skill: event.target.value })}
              >
                <option value="beginner">Beginner</option>
                <option value="confident">Confident</option>
                <option value="advanced">Advanced</option>
              </Select>
            </Field>
            <Field label="Meal preparation" htmlFor="p-prep">
              <Select
                id="p-prep"
                value={nutrition.meal_prep || "quick"}
                onChange={(event) => setNutrition({ ...nutrition, meal_prep: event.target.value })}
              >
                <option value="quick">Quick meals</option>
                <option value="batch">Batch cooking</option>
                <option value="flexible">Flexible</option>
              </Select>
            </Field>
            <Field label="Fasting schedule" htmlFor="p-fasting" optional>
              <Select
                id="p-fasting"
                value={nutrition.fasting_schedule}
                onChange={(event) => setNutrition({ ...nutrition, fasting_schedule: event.target.value })}
              >
                <option value="none">None</option>
                <option value="12_12">12:12</option>
                <option value="16_8">16:8</option>
                <option value="ramadan">Ramadan-style</option>
              </Select>
            </Field>
            <Field label="Budget" htmlFor="p-budget" optional>
              <TextInput
                id="p-budget"
                type="number"
                step="0.01"
                value={nutrition.budget_amount || ""}
                onChange={(event) => setNutrition({ ...nutrition, budget_amount: event.target.value || null })}
              />
            </Field>
            <Field label="Budget period" htmlFor="p-budget-period">
              <Select
                id="p-budget-period"
                value={nutrition.budget_period || "day"}
                onChange={(event) => setNutrition({ ...nutrition, budget_period: event.target.value })}
              >
                <option value="day">Per day</option>
                <option value="week">Per week</option>
              </Select>
            </Field>
          </div>
          <div>
            <p className="label">Cuisines</p>
            <div className="flex flex-wrap gap-2">
              {CUISINES.map((cuisine) => (
                <button
                  key={cuisine}
                  type="button"
                  aria-pressed={nutrition.cuisines.includes(cuisine)}
                  onClick={() => setNutrition({ ...nutrition, cuisines: toggle(nutrition.cuisines, cuisine) })}
                  className={className(
                    "chip border",
                    nutrition.cuisines.includes(cuisine)
                      ? "border-brand-600 bg-brand-50 text-brand-800"
                      : "border-line text-muted",
                  )}
                >
                  {cuisine}
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <Button onClick={saveNutrition} loading={saving === "nutrition"}>
            Save food preferences
          </Button>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Training</h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Field label="Days per week" htmlFor="p-days">
            <Select
              id="p-days"
              value={training.days_per_week}
              onChange={(event) => setTraining({ ...training, days_per_week: Number(event.target.value) })}
            >
              {[1, 2, 3, 4, 5, 6, 7].map((count) => (
                <option key={count} value={count}>
                  {count}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Session length" htmlFor="p-duration">
            <Select
              id="p-duration"
              value={training.duration_minutes}
              onChange={(event) => setTraining({ ...training, duration_minutes: Number(event.target.value) })}
            >
              {[15, 30, 45, 60].map((minutes) => (
                <option key={minutes} value={minutes}>
                  {minutes} minutes
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Location" htmlFor="p-location">
            <Select
              id="p-location"
              value={training.location || "home"}
              onChange={(event) => setTraining({ ...training, location: event.target.value })}
            >
              <option value="home">Home</option>
              <option value="gym">Gym</option>
              <option value="outdoors">Outdoors</option>
            </Select>
          </Field>
          <Field label="Experience" htmlFor="p-experience">
            <Select
              id="p-experience"
              value={training.experience || "beginner"}
              onChange={(event) => setTraining({ ...training, experience: event.target.value })}
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </Select>
          </Field>
        </div>
        <div className="mt-4">
          <p className="label">Training days</p>
          <div className="flex flex-wrap gap-2">
            {WEEKDAYS.map((label, index) => {
              const day = index + 1;
              const active = training.preferred_days.includes(day);
              return (
                <button
                  key={label}
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    const next = toggle(training.preferred_days.map(String), String(day)).map(Number);
                    setTraining({ ...training, preferred_days: next, days_per_week: Math.max(1, next.length) });
                  }}
                  className={className(
                    "h-9 w-12 rounded-lg border text-xs font-semibold uppercase",
                    active ? "border-brand-600 bg-brand-600 text-white" : "border-line text-muted",
                  )}
                >
                  {label}
                </button>
              );
            })}
          </div>
        </div>
        <div className="mt-4">
          <p className="label">Equipment</p>
          <div className="flex flex-wrap gap-2">
            {EQUIPMENT.map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={training.equipment.includes(value)}
                onClick={() => setTraining({ ...training, equipment: toggle(training.equipment, value) })}
                className={className(
                  "chip border",
                  training.equipment.includes(value)
                    ? "border-brand-600 bg-brand-50 text-brand-800"
                    : "border-line text-muted",
                )}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <Button onClick={saveTraining} loading={saving === "training"}>
            Save training
          </Button>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Plan generation</h2>
        <p className="mt-2 text-sm text-muted">
          {ai?.configured
            ? `Connected to ${ai.host} with model ${ai.model}. The API key stays on the server.`
            : ai?.message || "The AI provider is not configured."}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Link to="/app/plan" className="btn-primary">
            Open plan and regenerate
          </Link>
          <Link to="/app/history" className="btn-ghost">
            Plan history
          </Link>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Password</h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-3">
          <Field label="Current password" htmlFor="pw-current">
            <TextInput
              id="pw-current"
              type="password"
              autoComplete="current-password"
              value={passwords.current}
              onChange={(event) => setPasswords({ ...passwords, current: event.target.value })}
            />
          </Field>
          <Field label="New password" htmlFor="pw-next">
            <TextInput
              id="pw-next"
              type="password"
              autoComplete="new-password"
              value={passwords.next}
              onChange={(event) => setPasswords({ ...passwords, next: event.target.value })}
            />
          </Field>
          <Field label="Confirm new password" htmlFor="pw-confirm">
            <TextInput
              id="pw-confirm"
              type="password"
              autoComplete="new-password"
              value={passwords.confirm}
              onChange={(event) => setPasswords({ ...passwords, confirm: event.target.value })}
            />
          </Field>
        </div>
        <div className="mt-4 flex justify-end">
          <Button
            onClick={changePassword}
            loading={saving === "password"}
            disabled={!passwords.current || !passwords.next}
          >
            Change password
          </Button>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="text-base font-semibold">Your data</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button variant="ghost" onClick={exportData}>
            Export my data
          </Button>
          <Button variant="ghost" onClick={() => setDeleteOpen(true)}>
            Delete account
          </Button>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-muted">
          The export includes your profile, plans, progress entries, and completion marks. Deleting the
          account removes all of this data and cannot be undone.
        </p>
      </section>

      <Modal
        open={deleteOpen}
        title="Delete your account?"
        onClose={() => setDeleteOpen(false)}
        footer={
          <>
            <Button variant="ghost" onClick={() => setDeleteOpen(false)}>
              Keep my account
            </Button>
            <Button variant="danger" onClick={deleteAccount} loading={saving === "delete"} disabled={!deletePassword}>
              Delete permanently
            </Button>
          </>
        }
      >
        <p>
          This deletes your account, profile, plans, progress, and completion records. It cannot be undone.
          Enter your password to confirm.
        </p>
        <div className="mt-3">
          <Field label="Password" htmlFor="delete-password">
            <TextInput
              id="delete-password"
              type="password"
              autoComplete="current-password"
              value={deletePassword}
              onChange={(event) => setDeletePassword(event.target.value)}
            />
          </Field>
        </div>
      </Modal>
    </div>
  );
}
