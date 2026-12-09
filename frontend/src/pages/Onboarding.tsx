import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError, api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Alert, Badge, Button, Field, Select, Skeleton, TextArea, TextInput } from "../components/ui";
import { className, kg, num } from "../lib/format";
import type { Estimates, Goal, NutritionPreferences, Profile, TrainingPreferences } from "../lib/types";

const STEP_TITLES = ["Your body", "Lifestyle and training", "Your goal", "Food and meals", "Safety and review"];

const ACTIVITY = [
  { value: "sedentary", label: "Sedentary", note: "Desk work, little movement" },
  { value: "light", label: "Lightly active", note: "Light walking, 1–2 sessions a week" },
  { value: "moderate", label: "Moderately active", note: "Training 3–4 times a week" },
  { value: "very_active", label: "Very active", note: "Hard training or a physical job" },
];

const GOALS = [
  { value: "weight_loss", label: "Lose weight", note: "A moderate calorie deficit with enough protein." },
  { value: "weight_gain", label: "Gain weight", note: "A small surplus, built from whole foods." },
  { value: "muscle_gain", label: "Build muscle", note: "Slight surplus with strength training focus." },
  { value: "recomposition", label: "Recomposition", note: "Small deficit and high protein while training." },
  { value: "maintenance", label: "Maintain weight", note: "Hold your current weight and improve habits." },
  { value: "general_fitness", label: "General fitness", note: "No weight target, focus on consistency." },
];

const EQUIPMENT = [
  ["none", "No equipment"],
  ["bodyweight", "Bodyweight only"],
  ["dumbbells", "Dumbbells"],
  ["bands", "Resistance bands"],
  ["machines", "Machines"],
  ["full_gym", "Full gym"],
];

const TRAINING_TYPES = [
  ["strength", "Strength"],
  ["cardio", "Cardio"],
  ["mobility", "Mobility"],
  ["mixed", "Mixed"],
];

const CUISINES = ["Moroccan", "Mediterranean", "Middle Eastern", "European", "Asian", "North American", "Latin American", "African"];

const DIET_PATTERNS = [
  ["none", "No restriction"],
  ["vegetarian", "Vegetarian"],
  ["vegan", "Vegan"],
  ["pescatarian", "Pescatarian"],
  ["halal", "Halal"],
  ["gluten_free", "Gluten free"],
  ["lactose_free", "Lactose free"],
  ["other", "Other"],
];

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function toggle(list: string[], value: string): string[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

function defaultDays(count: number): number[] {
  const order = [1, 3, 5, 2, 4, 6, 7];
  return order.slice(0, Math.max(1, Math.min(7, count))).sort((a, b) => a - b);
}

export default function Onboarding() {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const [loading, setLoading] = useState(true);
  const [step, setStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [profile, setProfile] = useState<Profile | null>(null);
  const [nutrition, setNutrition] = useState<NutritionPreferences | null>(null);
  const [training, setTraining] = useState<TrainingPreferences | null>(null);
  const [goal, setGoal] = useState<Goal | null>(null);
  const [estimates, setEstimates] = useState<Estimates | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [profileData, nutritionData, trainingData, goalData] = await Promise.all([
          api.get<Profile>("/api/me/profile/"),
          api.get<NutritionPreferences>("/api/me/nutrition-preferences/"),
          api.get<TrainingPreferences>("/api/me/training-preferences/"),
          api.get<Goal | null>("/api/me/goal/"),
        ]);
        if (!active) return;
        setProfile(profileData);
        setNutrition(nutritionData);
        setTraining(trainingData);
        setGoal(goalData);
        setStep(Math.min(5, Math.max(1, profileData.onboarding_step || 1)));
        if (!trainingData.preferred_days?.length) {
          setTraining({ ...trainingData, preferred_days: defaultDays(trainingData.days_per_week) });
        }
      } catch (error) {
        setMessage(error instanceof ApiError ? error.message : "Could not load your saved answers.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  function patchProfile(update: Partial<Profile>) {
    setProfile((current) => (current ? { ...current, ...update } : current));
  }

  function errorFor(key: string) {
    return fieldErrors[key];
  }

  function handleError(error: unknown) {
    if (error instanceof ApiError) {
      setMessage(error.message);
      setFieldErrors(error.fields || {});
    } else {
      setMessage("Could not save. Please try again.");
    }
  }

  async function saveProfile(payload: Record<string, unknown>) {
    const data = await api.patch<{ profile: Profile; estimates: Estimates }>("/api/me/profile/", payload);
    setProfile(data.profile);
    setEstimates(data.estimates);
    return data;
  }

  async function goNext() {
    if (!profile) return;
    setMessage("");
    setFieldErrors({});
    setSaving(true);
    try {
      if (step === 1) {
        const errors: Record<string, string> = {};
        if (!profile.date_of_birth) errors.date_of_birth = "Enter your date of birth.";
        if (!profile.height_cm) errors.height_cm = "Enter your height in cm.";
        if (!profile.weight_kg) errors.weight_kg = "Enter your weight in kg.";
        setFieldErrors(errors);
        if (Object.keys(errors).length) return;
        await saveProfile({
          date_of_birth: profile.date_of_birth,
          height_cm: profile.height_cm,
          weight_kg: profile.weight_kg,
          target_weight_kg: profile.target_weight_kg || null,
          waist_cm: profile.waist_cm || null,
          sex: profile.sex,
          onboarding_step: 2,
        });
      }
      if (step === 2) {
        const errors: Record<string, string> = {};
        if (!profile.activity_level) errors.activity_level = "Choose your activity level.";
        setFieldErrors(errors);
        if (Object.keys(errors).length) return;
        await saveProfile({
          activity_level: profile.activity_level,
          training_experience: profile.training_experience || "beginner",
          training_frequency: training?.days_per_week ?? 3,
          sleep_hours: profile.sleep_hours || null,
          training_location: training?.location || profile.training_location || "home",
          equipment: training?.equipment || ["bodyweight"],
          session_minutes: training?.duration_minutes || 30,
          training_types: training?.training_types?.length ? training.training_types : ["mixed"],
          onboarding_step: 3,
        });
        if (training) {
          await api.put("/api/me/training-preferences/", {
            days_per_week: training.days_per_week,
            preferred_days: training.preferred_days,
            location: training.location || "home",
            equipment: training.equipment.length ? training.equipment : ["bodyweight"],
            experience: training.experience || "beginner",
            duration_minutes: training.duration_minutes,
            training_types: training.training_types.length ? training.training_types : ["mixed"],
          });
        }
      }
      if (step === 3) {
        if (!goal) {
          setMessage("Choose one goal to continue.");
          return;
        }
        const data = await api.put<{ goal: Goal; estimates: Estimates }>("/api/me/goal/", {
          goal_type: goal.goal_type,
          target_weight_kg: goal.target_weight_kg || null,
          focus_note: goal.focus_note || "",
        });
        setGoal(data.goal);
        setEstimates(data.estimates);
        await saveProfile({ target_weight_kg: goal.target_weight_kg || null, onboarding_step: 4 });
      }
      if (step === 4 && nutrition) {
        if (!nutrition.meal_slots.length) {
          setMessage("Select at least one main meal.");
          return;
        }
        const saved = await api.put<NutritionPreferences>("/api/me/nutrition-preferences/", nutrition);
        setNutrition(saved);
        await saveProfile({ onboarding_step: 5 });
      }
      if (step === 5) {
        await saveProfile({
          screening_answered: true,
          has_medical_condition: profile.has_medical_condition,
          is_pregnant: profile.is_pregnant,
          has_eating_disorder_history: profile.has_eating_disorder_history,
          needs_professional_guidance: profile.needs_professional_guidance,
          screening_note: profile.screening_note,
          onboarding_step: 5,
          onboarding_completed: true,
        });
        await refresh();
        navigate("/app/plan", { replace: true });
        return;
      }
      setStep((current) => Math.min(5, current + 1));
    } catch (error) {
      handleError(error);
    } finally {
      setSaving(false);
    }
  }

  const progress = useMemo(() => (step / 5) * 100, [step]);

  if (loading || !profile || !nutrition || !training) {
    return (
      <div className="mx-auto max-w-2xl px-5 py-10">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="mt-3 h-4 w-72" />
        <Skeleton className="mt-8 h-64 w-full" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-sand pb-20">
      <header className="border-b border-line bg-white/70">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-5 py-4">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-ink font-display text-sm font-bold text-accent-300">
              M
            </span>
            <span className="font-display font-semibold">MIZAN</span>
          </div>
          <span className="text-xs text-muted">Step {step} of 5</span>
        </div>
        <div className="h-1 w-full bg-line">
          <div className="h-full bg-brand-600 transition-all duration-300" style={{ width: `${progress}%` }} />
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-5 py-7">
        <p className="section-title">{STEP_TITLES[step - 1]}</p>
        <h1 className="mt-1 font-display text-2xl tracking-tight sm:text-3xl">
          {step === 1 && "Start with the basics."}
          {step === 2 && "How do you move and train?"}
          {step === 3 && "What are you working toward?"}
          {step === 4 && "What do you actually like to eat?"}
          {step === 5 && "A few safety questions, then the plan."}
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          {step === 1 && "These numbers feed the formulas. Nothing here is a diagnosis."}
          {step === 2 && "Your answers decide the workout days, length, and equipment in the plan."}
          {step === 3 && "Choose one goal. You can change it later in your profile."}
          {step === 4 && "Meals and snacks are generated only for what you select here."}
          {step === 5 && "All screening questions are optional. Your answers are used only for safety."}
        </p>

        {message && (
          <div className="mt-5">
            <Alert tone="error">{message}</Alert>
          </div>
        )}

        <div className="mt-5 space-y-5">
          {step === 1 && (
            <section className="card space-y-5 p-5">
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Date of birth" htmlFor="dob" error={errorFor("date_of_birth")}>
                  <TextInput
                    id="dob"
                    type="date"
                    value={profile.date_of_birth || ""}
                    max={new Date().toISOString().slice(0, 10)}
                    onChange={(event) => patchProfile({ date_of_birth: event.target.value })}
                  />
                </Field>
                <Field
                  label="Sex used by the formula"
                  htmlFor="sex"
                  optional
                  hint="The energy formula uses a small male/female constant. Choose ‘prefer not to say’ and we use the average."
                >
                  <Select
                    id="sex"
                    value={profile.sex}
                    onChange={(event) => patchProfile({ sex: event.target.value as Profile["sex"] })}
                  >
                    <option value="unspecified">Prefer not to say</option>
                    <option value="female">Female</option>
                    <option value="male">Male</option>
                  </Select>
                </Field>
                <Field label="Height (cm)" htmlFor="height" error={errorFor("height_cm")}>
                  <TextInput
                    id="height"
                    type="number"
                    inputMode="decimal"
                    min={100}
                    max={250}
                    step="0.1"
                    value={profile.height_cm || ""}
                    onChange={(event) => patchProfile({ height_cm: event.target.value })}
                  />
                </Field>
                <Field label="Current weight (kg)" htmlFor="weight" error={errorFor("weight_kg")}>
                  <TextInput
                    id="weight"
                    type="number"
                    inputMode="decimal"
                    min={30}
                    max={300}
                    step="0.1"
                    value={profile.weight_kg || ""}
                    onChange={(event) => patchProfile({ weight_kg: event.target.value })}
                  />
                </Field>
                <Field label="Target weight (kg)" htmlFor="target" optional>
                  <TextInput
                    id="target"
                    type="number"
                    inputMode="decimal"
                    min={30}
                    max={300}
                    step="0.1"
                    value={profile.target_weight_kg || ""}
                    onChange={(event) => patchProfile({ target_weight_kg: event.target.value })}
                  />
                </Field>
                <Field label="Waist (cm)" htmlFor="waist" optional hint="Measure at the narrowest point, relaxed.">
                  <TextInput
                    id="waist"
                    type="number"
                    inputMode="decimal"
                    min={40}
                    max={200}
                    step="0.1"
                    value={profile.waist_cm || ""}
                    onChange={(event) => patchProfile({ waist_cm: event.target.value })}
                  />
                </Field>
              </div>
              <p className="rounded-xl bg-sand p-3 text-xs leading-relaxed text-muted">
                BMI is a screening measure, not a diagnosis. Body fat and metabolism cannot be measured
                from height and weight alone.
              </p>
            </section>
          )}

          {step === 2 && (
            <>
              <section className="card space-y-4 p-5">
                <h2 className="text-base font-semibold">Daily activity</h2>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {ACTIVITY.map((option) => (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => patchProfile({ activity_level: option.value })}
                      className={className(
                        "rounded-xl border p-3 text-left transition",
                        profile.activity_level === option.value
                          ? "border-brand-500 bg-brand-50 ring-1 ring-brand-400"
                          : "border-line hover:border-brand-300",
                      )}
                      aria-pressed={profile.activity_level === option.value}
                    >
                      <span className="block text-sm font-semibold">{option.label}</span>
                      <span className="block text-xs text-muted">{option.note}</span>
                    </button>
                  ))}
                </div>
                {errorFor("activity_level") && <p className="error-text">{errorFor("activity_level")}</p>}
                <Field label="Typical sleep per night (hours)" htmlFor="sleep" optional>
                  <TextInput
                    id="sleep"
                    type="number"
                    min={0}
                    max={16}
                    step="0.5"
                    value={profile.sleep_hours || ""}
                    onChange={(event) => patchProfile({ sleep_hours: event.target.value })}
                  />
                </Field>
              </section>

              <section className="card space-y-4 p-5">
                <h2 className="text-base font-semibold">Training setup</h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Experience" htmlFor="experience">
                    <Select
                      id="experience"
                      value={training.experience || "beginner"}
                      onChange={(event) => setTraining({ ...training, experience: event.target.value })}
                    >
                      <option value="beginner">Beginner</option>
                      <option value="intermediate">Intermediate</option>
                      <option value="advanced">Advanced</option>
                    </Select>
                  </Field>
                  <Field label="Training days per week" htmlFor="days">
                    <Select
                      id="days"
                      value={training.days_per_week}
                      onChange={(event) => {
                        const count = Number(event.target.value);
                        setTraining({ ...training, days_per_week: count, preferred_days: defaultDays(count) });
                        patchProfile({ training_frequency: count });
                      }}
                    >
                      {[1, 2, 3, 4, 5, 6, 7].map((count) => (
                        <option key={count} value={count}>
                          {count} {count === 1 ? "day" : "days"}
                        </option>
                      ))}
                    </Select>
                  </Field>
                  <Field label="Workout length" htmlFor="duration">
                    <Select
                      id="duration"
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
                  <Field label="Where do you train?" htmlFor="location">
                    <Select
                      id="location"
                      value={training.location || "home"}
                      onChange={(event) => setTraining({ ...training, location: event.target.value })}
                    >
                      <option value="home">Home</option>
                      <option value="gym">Gym</option>
                      <option value="outdoors">Outdoors</option>
                    </Select>
                  </Field>
                </div>

                <div>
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
                            const next = toggle(
                              training.preferred_days.map(String),
                              String(day),
                            ).map(Number);
                            setTraining({ ...training, preferred_days: next, days_per_week: Math.max(1, next.length) });
                            patchProfile({ training_frequency: Math.max(1, next.length) });
                          }}
                          className={className(
                            "h-10 w-12 rounded-xl border text-xs font-semibold uppercase transition",
                            active ? "border-brand-600 bg-brand-600 text-white" : "border-line bg-white text-muted hover:border-brand-300",
                          )}
                        >
                          {label}
                        </button>
                      );
                    })}
                  </div>
                  <p className="hint">Keep this number equal to your training days per week.</p>
                </div>

                <div>
                  <p className="label">Equipment you can use</p>
                  <div className="flex flex-wrap gap-2">
                    {EQUIPMENT.map(([value, label]) => (
                      <button
                        key={value}
                        type="button"
                        aria-pressed={training.equipment.includes(value)}
                        onClick={() => setTraining({ ...training, equipment: toggle(training.equipment, value) })}
                        className={className(
                          "chip border transition",
                          training.equipment.includes(value)
                            ? "border-brand-600 bg-brand-50 text-brand-800"
                            : "border-line bg-white text-muted hover:border-brand-300",
                        )}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <p className="label">Preferred training types</p>
                  <div className="flex flex-wrap gap-2">
                    {TRAINING_TYPES.map(([value, label]) => (
                      <button
                        key={value}
                        type="button"
                        aria-pressed={training.training_types.includes(value)}
                        onClick={() => setTraining({ ...training, training_types: toggle(training.training_types, value) })}
                        className={className(
                          "chip border transition",
                          training.training_types.includes(value)
                            ? "border-brand-600 bg-brand-50 text-brand-800"
                            : "border-line bg-white text-muted hover:border-brand-300",
                        )}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              </section>
            </>
          )}

          {step === 3 && (
            <section className="card space-y-4 p-5">
              <div className="grid gap-2.5 sm:grid-cols-2">
                {GOALS.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    aria-pressed={goal?.goal_type === option.value}
                    onClick={() =>
                      setGoal({
                        id: goal?.id || 0,
                        goal_type: option.value,
                        target_weight_kg: goal?.target_weight_kg ?? profile.target_weight_kg ?? null,
                        focus_note: goal?.focus_note || "",
                        is_active: true,
                        created_at: goal?.created_at || "",
                      })
                    }
                    className={className(
                      "rounded-xl border p-3.5 text-left transition",
                      goal?.goal_type === option.value
                        ? "border-brand-500 bg-brand-50 ring-1 ring-brand-400"
                        : "border-line hover:border-brand-300",
                    )}
                  >
                    <span className="block text-sm font-semibold">{option.label}</span>
                    <span className="mt-0.5 block text-xs leading-relaxed text-muted">{option.note}</span>
                  </button>
                ))}
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <Field
                  label="Target weight (kg)"
                  htmlFor="goal-target"
                  optional
                  error={errorFor("target_weight_kg")}
                  hint={profile.weight_kg ? `Current weight: ${kg(profile.weight_kg)}` : undefined}
                >
                  <TextInput
                    id="goal-target"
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
                <Field label="Anything to focus on?" htmlFor="focus" optional hint="For example: knees, shoulders, energy in the morning.">
                  <TextInput
                    id="focus"
                    value={goal?.focus_note || ""}
                    onChange={(event) =>
                      setGoal((current) => (current ? { ...current, focus_note: event.target.value } : current))
                    }
                  />
                </Field>
              </div>

              <Alert tone="info">
                MIZAN applies safe limits: at most a 20% deficit or a 15% surplus, with a calorie floor.
                Results are estimates, not promises, and there is no guaranteed deadline.
              </Alert>
            </section>
          )}

          {step === 4 && (
            <>
              <section className="card space-y-4 p-5">
                <h2 className="text-base font-semibold">Meals in your day</h2>
                <div>
                  <p className="label">Main meals</p>
                  <div className="flex flex-wrap gap-2">
                    {[
                      ["breakfast", "Breakfast"],
                      ["lunch", "Lunch"],
                      ["dinner", "Dinner"],
                    ].map(([value, label]) => (
                      <button
                        key={value}
                        type="button"
                        aria-pressed={nutrition.meal_slots.includes(value)}
                        onClick={() => setNutrition({ ...nutrition, meal_slots: toggle(nutrition.meal_slots, value) })}
                        className={className(
                          "rounded-xl border px-4 py-2 text-sm font-medium transition",
                          nutrition.meal_slots.includes(value)
                            ? "border-brand-600 bg-brand-50 text-brand-800"
                            : "border-line bg-white text-muted hover:border-brand-300",
                        )}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
                <Field label="Snacks per day" htmlFor="snacks">
                  <Select
                    id="snacks"
                    value={nutrition.snacks_per_day}
                    onChange={(event) => setNutrition({ ...nutrition, snacks_per_day: Number(event.target.value) })}
                  >
                    {[0, 1, 2, 3].map((count) => (
                      <option key={count} value={count}>
                        {count} {count === 1 ? "snack" : "snacks"}
                      </option>
                    ))}
                  </Select>
                </Field>
                <p className="hint">The plan will contain only these slots. No extra meals appear.</p>
              </section>

              <section className="card space-y-4 p-5">
                <h2 className="text-base font-semibold">Food preferences</h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Dietary pattern" htmlFor="diet">
                    <Select
                      id="diet"
                      value={nutrition.dietary_pattern}
                      onChange={(event) => setNutrition({ ...nutrition, dietary_pattern: event.target.value })}
                    >
                      {DIET_PATTERNS.map(([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ))}
                    </Select>
                  </Field>
                  <Field label="Cooking skill" htmlFor="skill">
                    <Select
                      id="skill"
                      value={nutrition.cooking_skill || "beginner"}
                      onChange={(event) => setNutrition({ ...nutrition, cooking_skill: event.target.value })}
                    >
                      <option value="beginner">Beginner</option>
                      <option value="confident">Confident</option>
                      <option value="advanced">Advanced</option>
                    </Select>
                  </Field>
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Allergies and intolerances" htmlFor="allergies" optional hint="Separate with commas. For example: peanuts, shellfish.">
                    <TextInput
                      id="allergies"
                      value={nutrition.allergies}
                      onChange={(event) => setNutrition({ ...nutrition, allergies: event.target.value })}
                    />
                  </Field>
                  <Field label="Foods you avoid" htmlFor="dislikes" optional hint="Dislikes and excluded foods, separated by commas.">
                    <TextInput
                      id="dislikes"
                      value={nutrition.dislikes}
                      onChange={(event) => setNutrition({ ...nutrition, dislikes: event.target.value })}
                    />
                  </Field>
                </div>
                <Field label="Favourite foods" htmlFor="favorites" optional>
                  <TextInput
                    id="favorites"
                    value={nutrition.favorite_foods}
                    onChange={(event) => setNutrition({ ...nutrition, favorite_foods: event.target.value })}
                  />
                </Field>

                <div>
                  <p className="label">Cuisines you enjoy</p>
                  <div className="flex flex-wrap gap-2">
                    {CUISINES.map((cuisine) => (
                      <button
                        key={cuisine}
                        type="button"
                        aria-pressed={nutrition.cuisines.includes(cuisine)}
                        onClick={() => setNutrition({ ...nutrition, cuisines: toggle(nutrition.cuisines, cuisine) })}
                        className={className(
                          "chip border transition",
                          nutrition.cuisines.includes(cuisine)
                            ? "border-brand-600 bg-brand-50 text-brand-800"
                            : "border-line bg-white text-muted hover:border-brand-300",
                        )}
                      >
                        {cuisine}
                      </button>
                    ))}
                  </div>
                </div>
              </section>

              <section className="card space-y-4 p-5">
                <h2 className="text-base font-semibold">Time, budget, and routine</h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Maximum cooking time (minutes)" htmlFor="cooking" optional>
                    <TextInput
                      id="cooking"
                      type="number"
                      min={5}
                      max={180}
                      value={nutrition.cooking_minutes ?? ""}
                      onChange={(event) =>
                        setNutrition({
                          ...nutrition,
                          cooking_minutes: event.target.value ? Number(event.target.value) : null,
                        })
                      }
                    />
                  </Field>
                  <Field label="Meal preparation style" htmlFor="prep">
                    <Select
                      id="prep"
                      value={nutrition.meal_prep || "quick"}
                      onChange={(event) => setNutrition({ ...nutrition, meal_prep: event.target.value })}
                    >
                      <option value="quick">Quick meals</option>
                      <option value="batch">Batch cooking</option>
                      <option value="flexible">Flexible</option>
                    </Select>
                  </Field>
                  <Field label="Food budget" htmlFor="budget" optional hint="Amount in your local currency.">
                    <TextInput
                      id="budget"
                      type="number"
                      min={1}
                      step="0.01"
                      value={nutrition.budget_amount || ""}
                      onChange={(event) => setNutrition({ ...nutrition, budget_amount: event.target.value || null })}
                    />
                  </Field>
                  <Field label="Budget period" htmlFor="budget-period">
                    <Select
                      id="budget-period"
                      value={nutrition.budget_period || "day"}
                      onChange={(event) => setNutrition({ ...nutrition, budget_period: event.target.value })}
                    >
                      <option value="day">Per day</option>
                      <option value="week">Per week</option>
                    </Select>
                  </Field>
                </div>
                <Field label="Fasting schedule" htmlFor="fasting" optional hint="Only choose this if you already follow it.">
                  <Select
                    id="fasting"
                    value={nutrition.fasting_schedule}
                    onChange={(event) => setNutrition({ ...nutrition, fasting_schedule: event.target.value })}
                  >
                    <option value="none">No fasting schedule</option>
                    <option value="12_12">12:12 time-restricted eating</option>
                    <option value="16_8">16:8 time-restricted eating</option>
                    <option value="ramadan">Ramadan-style eating</option>
                  </Select>
                </Field>
              </section>
            </>
          )}

          {step === 5 && (
            <>
              <section className="card space-y-4 p-5">
                <h2 className="text-base font-semibold">Health screening</h2>
                <p className="text-xs leading-relaxed text-muted">
                  You can skip every question. If you answer yes to any, MIZAN will not create a
                  restrictive calorie target and will recommend professional guidance.
                </p>
                {[
                  ["is_pregnant", "Are you pregnant or breastfeeding?"],
                  ["has_medical_condition", "Do you have a medical condition that affects your diet or training?"],
                  ["has_eating_disorder_history", "Have you had an eating disorder or a difficult relationship with food?"],
                  ["needs_professional_guidance", "Has a doctor advised you to follow a special diet?"],
                ].map(([key, question]) => (
                  <div key={key} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line px-3.5 py-3">
                    <span className="max-w-md text-sm">{question}</span>
                    <div className="flex gap-2">
                      {[false, true].map((value) => (
                        <button
                          key={String(value)}
                          type="button"
                          aria-pressed={Boolean(profile[key as keyof Profile]) === value}
                          onClick={() => patchProfile({ [key]: value } as Partial<Profile>)}
                          className={className(
                            "rounded-lg border px-3 py-1.5 text-xs font-semibold transition",
                            Boolean(profile[key as keyof Profile]) === value
                              ? "border-brand-600 bg-brand-600 text-white"
                              : "border-line bg-white text-muted hover:border-brand-300",
                          )}
                        >
                          {value ? "Yes" : "No"}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
                <Field label="Anything we should know?" htmlFor="note" optional>
                  <TextArea
                    id="note"
                    value={profile.screening_note}
                    onChange={(event) => patchProfile({ screening_note: event.target.value })}
                    maxLength={300}
                  />
                </Field>
              </section>

              <section className="card space-y-4 p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold">Your estimate</h2>
                  <Badge tone="brand">Approximate</Badge>
                </div>
                {estimates?.available ? (
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div className="rounded-xl bg-sand p-3">
                      <p className="text-xs text-muted">BMI</p>
                      <p className="font-display text-xl font-semibold">{estimates.bmi}</p>
                      <p className="text-[11px] capitalize text-muted">{estimates.bmi_category}</p>
                    </div>
                    <div className="rounded-xl bg-sand p-3">
                      <p className="text-xs text-muted">Daily energy</p>
                      <p className="font-display text-xl font-semibold">{num(estimates.calories)}</p>
                      <p className="text-[11px] text-muted">kcal target</p>
                    </div>
                    <div className="rounded-xl bg-sand p-3">
                      <p className="text-xs text-muted">Protein</p>
                      <p className="font-display text-xl font-semibold">
                        {estimates.macros.protein_g ? `${estimates.macros.protein_g.min}–${estimates.macros.protein_g.max}` : "—"}
                      </p>
                      <p className="text-[11px] text-muted">g per day</p>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-muted">
                    Complete the body, activity, and goal steps to see your estimates.
                  </p>
                )}
                {profile.high_risk && (
                  <Alert tone="warning" title="Professional guidance recommended">
                    You reported a health situation. MIZAN will not create a restrictive target. Please
                    speak to a qualified healthcare professional before you change your diet or training.
                  </Alert>
                )}
                <p className="text-xs leading-relaxed text-muted">
                  Estimates use the Mifflin-St Jeor formula and standard activity multipliers. They are
                  not measurements. This app is not a medical service.
                </p>
              </section>
            </>
          )}
        </div>

        <div className="mt-6 flex items-center justify-between gap-3">
          <Button
            variant="ghost"
            onClick={() => setStep((current) => Math.max(1, current - 1))}
            disabled={step === 1 || saving}
          >
            Back
          </Button>
          <Button onClick={goNext} loading={saving}>
            {step === 5 ? "Finish and build my plan" : "Save and continue"}
          </Button>
        </div>
      </main>
    </div>
  );
}
