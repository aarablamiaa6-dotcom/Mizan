export type NextStep = "onboarding" | "generate_plan" | "dashboard";

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  email_verified: boolean;
  full_name: string;
}

export interface AccountPayload {
  user: User;
  onboarding: { completed: boolean; step: number };
  next_step: NextStep;
}

export interface Profile {
  date_of_birth: string | null;
  height_cm: string | null;
  weight_kg: string | null;
  target_weight_kg: string | null;
  waist_cm: string | null;
  sex: "male" | "female" | "unspecified";
  activity_level: string;
  training_experience: string;
  training_frequency: number | null;
  sleep_hours: string | null;
  training_location: string;
  equipment: string[];
  session_minutes: number | null;
  training_types: string[];
  screening_answered: boolean;
  has_medical_condition: boolean;
  is_pregnant: boolean;
  has_eating_disorder_history: boolean;
  needs_professional_guidance: boolean;
  screening_note: string;
  onboarding_step: number;
  onboarding_completed: boolean;
  age: number | null;
  high_risk: boolean;
}

export interface MacroRange {
  min: number;
  max: number;
  target: number;
}

export interface Estimates {
  available: boolean;
  version: string;
  bmi: number | null;
  bmi_category: string | null;
  bmi_note: string;
  bmr: number | null;
  tdee: number | null;
  activity_level: string | null;
  calories: number | null;
  calorie_note: string;
  macros: {
    protein_g?: MacroRange;
    carbs_g?: MacroRange;
    fat_g?: MacroRange;
  };
  goal_type: string | null;
  goal_label: string | null;
  progress: {
    weekly_rate_kg?: { min: number; max: number };
    review_date?: string;
    weeks_to_target?: { min: number; max: number | null } | null;
    note?: string;
  };
  warnings: string[];
  missing: string[];
  high_risk: boolean;
}

export interface Goal {
  id: number;
  goal_type: string;
  target_weight_kg: string | null;
  focus_note: string;
  is_active: boolean;
  created_at: string;
}

export interface NutritionPreferences {
  meal_slots: string[];
  snacks_per_day: number;
  dietary_pattern: string;
  other_pattern: string;
  allergies: string;
  dislikes: string;
  favorite_foods: string;
  cuisines: string[];
  budget_amount: string | null;
  budget_period: string;
  cooking_minutes: number | null;
  cooking_skill: string;
  meal_prep: string;
  fasting_schedule: string;
}

export interface TrainingPreferences {
  days_per_week: number;
  preferred_days: number[];
  location: string;
  equipment: string[];
  experience: string;
  duration_minutes: number;
  training_types: string[];
}

export interface MealItem {
  id: number;
  name: string;
  quantity: number | null;
  unit: string;
  note: string;
}

export interface Meal {
  id: number;
  day_index: number;
  slot: "breakfast" | "lunch" | "dinner" | "snack";
  label: string;
  name: string;
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  prep_minutes: number | null;
  notes: string;
  substitutions: string[];
  items: MealItem[];
  completed?: boolean;
}

export interface Exercise {
  id: number;
  name: string;
  sets: number | null;
  reps: string;
  duration_seconds: number | null;
  rest_seconds: number | null;
  instructions: string;
}

export interface WorkoutDay {
  id: number;
  day_index: number;
  is_rest: boolean;
  title: string;
  focus: string;
  duration_minutes: number | null;
  notes: string;
  exercises: Exercise[];
  completed?: boolean;
}

export interface PlanDay {
  day_index: number;
  weekday: string;
  meals: Meal[];
  totals: { calories: number; protein_g: number; carbs_g: number; fat_g: number };
  workout: WorkoutDay | null;
}

export interface PlanSummary {
  id: number;
  version: number;
  status: "active" | "archived" | "failed";
  goal_type: string;
  goal_label: string;
  calorie_target: number | null;
  week_start: string | null;
  summary: string;
  targets?: Estimates;
  provider_model: string;
  created_at: string;
}

export interface Plan extends PlanSummary {
  targets: Estimates;
  notes: string[];
  shopping_list: { item: string; quantity: string }[];
  substitutions: string[];
  day_history: { type: string; day: number; at: string }[];
  updated_at: string;
  days: PlanDay[];
}

export interface AiStatus {
  configured: boolean;
  model: string | null;
  host: string | null;
  message: string | null;
}

export interface WeightPoint {
  date: string;
  weight_kg: number;
  waist_cm: number | null;
}

export interface DashboardData {
  today: {
    date: string;
    weekday: string;
    meals: (Meal & { completed: boolean })[];
    totals: { calories: number; protein_g: number; carbs_g: number; fat_g: number };
    workout: (WorkoutDay & { completed: boolean }) | null;
  };
  plan: PlanSummary | null;
  goal: {
    goal_type: string;
    label: string;
    target_weight_kg: number | null;
    start_weight_kg: number | null;
    progress_percent: number | null;
  } | null;
  profile: {
    weight_kg: number | null;
    target_weight_kg: number | null;
    height_cm: number | null;
  };
  weight: {
    latest: number | null;
    latest_date: string | null;
    trend_kg: number | null;
    history: WeightPoint[];
  };
  adherence: {
    meals_planned: number;
    meals_completed: number;
    workouts_planned: number;
    workouts_completed: number;
  };
  week: {
    day_index: number;
    date: string;
    planned_meals: number;
    completed_meals: number;
    is_today: boolean;
    workout: string | null;
    is_rest: boolean;
    workout_complete: boolean;
  }[];
  ai: AiStatus;
}

export interface ProgressEntry {
  id: number;
  measured_on: string;
  weight_kg: number;
  waist_cm: number | null;
  note: string;
  created_at: string;
}

export interface ProgressData {
  results: ProgressEntry[];
  summary: {
    count: number;
    latest: number | null;
    earliest: number | null;
    change_kg: number | null;
    weekly_average_recent?: number;
    target_weight_kg?: number | null;
    progress_percent?: number;
  };
}

export interface ApiErrorShape {
  error: {
    status: number;
    message: string;
    fields?: Record<string, string>;
    details?: string[];
  };
}
