import { Link } from "react-router-dom";
import { useAuth } from "../lib/auth";

const STEPS = [
  {
    title: "Tell us about you",
    body: "A guided assessment collects your body data, activity level, training setup, and food preferences. It takes about four minutes and saves as you go.",
  },
  {
    title: "Get real estimates",
    body: "Our backend uses documented formulas for BMI, resting energy, daily energy needs, and macro ranges. Every number is explained and shown as an estimate.",
  },
  {
    title: "Follow your week",
    body: "A seven-day meal and training plan that matches your meal slots, snacks, equipment, and schedule. Adjust one meal, one exercise, or the whole week.",
  },
];

const FEATURES = [
  {
    title: "Plans built around your kitchen",
    body: "Moroccan and other cuisines, budget notes, cooking time, and foods you avoid. Snacks stay at the count you choose.",
  },
  {
    title: "Training that fits your gear",
    body: "Home, gym, or outdoors. Bodyweight, bands, dumbbells, machines, or a full gym. Sessions from 15 to 60 minutes.",
  },
  {
    title: "Progress without panic",
    body: "Log weight and waist measurements, then read the trend. Daily changes are noise, not failure.",
  },
  {
    title: "Safe by default",
    body: "No crash diets. Calorie targets have floors and caps, and every generated plan is checked before it is saved.",
  },
];

export default function Landing() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-sand">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink font-display text-lg font-bold text-accent-300">
            M
          </span>
          <span className="font-display text-lg font-semibold tracking-tight">
            MIZAN<span className="text-brand-500">.</span>
          </span>
        </Link>
        <nav className="flex items-center gap-2 sm:gap-4" aria-label="Account navigation">
          {user ? (
            <Link to="/app/dashboard" className="btn-primary">
              Open dashboard
            </Link>
          ) : (
            <>
              <Link to="/login" className="px-2 py-2 text-sm font-semibold text-ink hover:text-brand-700">
                Sign in
              </Link>
              <Link to="/signup" className="btn-primary">
                Create account
              </Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-5 pb-16 pt-8 lg:grid-cols-[1.05fr_0.95fr] lg:pt-16">
          <div className="animate-fade-up">
            <span className="chip bg-brand-100 text-brand-800">Weekly planning, done properly</span>
            <h1 className="mt-5 font-display text-4xl leading-[1.08] tracking-tight sm:text-5xl lg:text-6xl">
              Balance,
              <br />
              planned.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-muted">
              MIZAN turns your body data, goal, and everyday constraints into one clear week of meals and
              training. Real estimates. Real food. A plan you can actually keep.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link to={user ? "/app/dashboard" : "/signup"} className="btn-primary px-5 py-3">
                {user ? "Go to my dashboard" : "Start your assessment"}
              </Link>
              <a href="#how" className="btn-ghost px-5 py-3">
                How it works
              </a>
            </div>
            <p className="mt-4 max-w-md text-xs leading-relaxed text-muted">
              Free to create an account. You will need your height, weight, and date of birth. No card
              details, no medical advice.
            </p>
          </div>

          <div className="relative animate-fade-up">
            <div className="absolute -left-4 -top-4 hidden h-24 w-24 rounded-3xl bg-accent-200 sm:block" aria-hidden="true" />
            <div className="relative rounded-3xl border border-line bg-white p-5 shadow-card">
              <div className="flex items-center justify-between">
                <p className="section-title">Today</p>
                <span className="chip bg-brand-50 text-brand-800">On plan</span>
              </div>
              <div className="mt-4 flex items-end justify-between">
                <div>
                  <p className="text-3xl font-semibold tracking-tight">1,860</p>
                  <p className="text-xs text-muted">kcal target · estimate</p>
                </div>
                <div className="text-right text-xs text-muted">
                  <p>Protein 120 g</p>
                  <p>Carbs 190 g</p>
                  <p>Fat 58 g</p>
                </div>
              </div>
              <div className="mt-5 space-y-2.5">
                {[
                  ["Breakfast", "Oats, yoghurt, dates", "420 kcal"],
                  ["Lunch", "Chicken and barley bowl", "560 kcal"],
                  ["Snack", "Orange and almonds", "210 kcal"],
                  ["Dinner", "Lentil and vegetable tagine", "670 kcal"],
                ].map(([slot, name, calories]) => (
                  <div key={slot} className="flex items-center gap-3 rounded-xl border border-line px-3 py-2.5">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-brand-300 text-[10px] text-brand-600">
                      ✓
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium">{name}</p>
                      <p className="text-[11px] text-muted">{slot}</p>
                    </div>
                    <span className="text-xs text-muted">{calories}</span>
                  </div>
                ))}
              </div>
              <div className="mt-4 rounded-xl bg-ink px-4 py-3 text-white">
                <p className="text-[11px] uppercase tracking-wider text-white/50">Today's workout</p>
                <p className="mt-0.5 text-sm font-medium">Full body strength · 30 min</p>
                <p className="text-[11px] text-white/60">Rest day tomorrow</p>
              </div>
            </div>
          </div>
        </section>

        <section id="how" className="border-y border-line bg-white/60">
          <div className="mx-auto max-w-6xl px-5 py-16">
            <p className="section-title">How it works</p>
            <h2 className="mt-2 max-w-2xl font-display text-3xl tracking-tight">
              Three steps, then a week you can follow.
            </h2>
            <div className="mt-8 grid gap-5 md:grid-cols-3">
              {STEPS.map((step, index) => (
                <div key={step.title} className="card p-5">
                  <span className="font-display text-sm font-semibold text-brand-500">0{index + 1}</span>
                  <h3 className="mt-2 text-lg font-semibold">{step.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{step.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-16">
          <div className="grid gap-10 lg:grid-cols-[0.9fr_1.1fr]">
            <div>
              <p className="section-title">What you get</p>
              <h2 className="mt-2 font-display text-3xl tracking-tight">
                A planner, not a poster of promises.
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-muted">
                MIZAN calculates your targets on our server with published formulas, then asks a
                configurable AI provider for a structured plan. Every plan is checked for allergens,
                meal counts, training days, and unsafe values before you see it.
              </p>
              <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs leading-relaxed text-amber-900">
                <strong className="block text-sm">Health first.</strong>
                MIZAN is not a medical service. It does not diagnose, treat, or replace a doctor or
                dietitian. If you are pregnant, have a medical condition, or have a history of an eating
                disorder, speak to a qualified healthcare professional before changing your diet or
                training.
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {FEATURES.map((feature) => (
                <div key={feature.title} className="card p-5">
                  <h3 className="text-base font-semibold">{feature.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted">{feature.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 pb-16">
          <div className="rounded-3xl bg-ink px-6 py-10 text-white sm:px-10">
            <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
              <div>
                <h2 className="font-display text-2xl tracking-tight sm:text-3xl">
                  Start with your own numbers.
                </h2>
                <p className="mt-2 max-w-lg text-sm leading-relaxed text-white/70">
                  Your goals, meals, and equipment are saved to your account. Change them any time and
                  the estimates update.
                </p>
              </div>
              <Link to={user ? "/app/dashboard" : "/signup"} className="btn-accent px-6 py-3">
                {user ? "Open dashboard" : "Create your account"}
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-5 py-6 text-xs text-muted sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} MIZAN Fitness. Estimates are approximate.</p>
          <div className="flex gap-4">
            <Link to="/privacy" className="hover:text-ink">
              Privacy policy
            </Link>
            <Link to="/disclaimer" className="hover:text-ink">
              Health disclaimer
            </Link>
            <Link to="/login" className="hover:text-ink">
              Sign in
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
