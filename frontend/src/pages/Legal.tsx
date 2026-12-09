import { Link } from "react-router-dom";
import type { ReactNode } from "react";

function LegalShell({ title, updated, children }: { title: string; updated: string; children: ReactNode }) {
  return (
    <div className="min-h-screen bg-sand">
      <header className="mx-auto flex max-w-3xl items-center justify-between px-5 py-5">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink font-display font-bold text-accent-300">
            M
          </span>
          <span className="font-display font-semibold">MIZAN</span>
        </Link>
        <Link to="/signup" className="btn-ghost py-2">
          Back to sign up
        </Link>
      </header>
      <article className="mx-auto max-w-3xl px-5 pb-16">
        <h1 className="font-display text-3xl tracking-tight">{title}</h1>
        <p className="mt-1 text-xs text-muted">Last updated: {updated}</p>
        <div className="mt-6 space-y-5 text-sm leading-relaxed text-ink/90 [&_h2]:mt-8 [&_h2]:text-base [&_h2]:font-semibold [&_li]:ml-5 [&_li]:list-disc [&_ul]:space-y-1">
          {children}
        </div>
      </article>
    </div>
  );
}

export function Privacy() {
  return (
    <LegalShell title="Privacy policy" updated="9 December 2026">
      <p>
        This policy explains what MIZAN Fitness stores, why it stores it, and what you can do about it.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li>Account details: first name, last name, email address, and phone number.</li>
        <li>
          Body and lifestyle answers: date of birth, height, weight, optional target weight, optional
          waist measurement, optional sex answer used only by the energy formula, activity level, sleep,
          training setup, and equipment.
        </li>
        <li>Food preferences, allergies, excluded foods, cuisines, budget, and cooking constraints.</li>
        <li>Optional health screening answers that you choose to give.</li>
        <li>Plan history, meal and workout completion marks, and weight or waist entries you log.</li>
      </ul>

      <h2>How we use it</h2>
      <p>
        Your data is used to calculate estimates, to generate plans through the configured AI provider,
        and to show your own history. We do not sell personal data and we do not use it for advertising.
      </p>

      <h2>AI provider</h2>
      <p>
        When a plan is generated, a limited set of inputs (targets, goal, body and activity profile, meal
        slots, food restrictions, and training setup) is sent to the AI provider configured by the
        service owner. Your email address, phone number, name, and password are not sent.
      </p>

      <h2>Storage and security</h2>
      <ul>
        <li>Passwords are stored as one-way hashes. We never store or display a plaintext password.</li>
        <li>Sessions use an http-only cookie and require a CSRF token for state changes.</li>
        <li>Each private record belongs to your account and is checked on every request.</li>
        <li>API keys stay on the server. They are never sent to your browser.</li>
      </ul>

      <h2>Your control</h2>
      <ul>
        <li>Download everything we store about you from Profile → Export my data.</li>
        <li>Delete your account and all owned records from Profile → Delete account.</li>
        <li>Email verification and password reset links expire automatically.</li>
      </ul>

      <h2>Retention</h2>
      <p>
        Data stays in your account until you delete it. Deleting your account removes your profile,
        plans, progress entries, and completion records.
      </p>

      <h2>Children</h2>
      <p>
        MIZAN is for adults. You must be at least 13 years old to create an account, and 18 or older to
        follow a calorie target.
      </p>

      <h2>Contact</h2>
      <p>Data requests can be sent to the operator of this MIZAN instance.</p>
    </LegalShell>
  );
}

export function Disclaimer() {
  return (
    <LegalShell title="Health disclaimer" updated="9 December 2026">
      <p>
        MIZAN Fitness is a planning tool. It is not a medical service, it does not give medical advice,
        and it does not diagnose or treat any condition.
      </p>

      <h2>Estimates, not measurements</h2>
      <p>
        BMI, resting energy, daily energy needs, calorie targets, and macronutrient ranges come from
        published formulas. They are estimates based on the information you enter. They are not lab
        measurements and cannot measure body fat or metabolism from height and weight alone.
      </p>

      <h2>No guaranteed results</h2>
      <p>
        Weight and body composition change from many factors. MIZAN shows a range, not a promise, and it
        does not give a guaranteed deadline. Read trends over weeks, not day to day.
      </p>

      <h2>When to talk to a professional</h2>
      <ul>
        <li>You are pregnant or breastfeeding.</li>
        <li>You have a medical condition, take medicine, or were told to follow a special diet.</li>
        <li>You have a history of an eating disorder or a difficult relationship with food.</li>
        <li>You feel dizzy, weak, or unwell during training, or you have pain in a joint.</li>
        <li>You are under 18.</li>
      </ul>
      <p>
        In these cases speak to a qualified healthcare professional before you change your diet or
        training. The app will not create restrictive calorie targets when you flag a high-risk
        situation, and will suggest professional guidance instead.
      </p>

      <h2>Training safety</h2>
      <p>
        Exercise carries a risk of injury. Warm up, use a load you can control, keep good form, and stop if
        something hurts. Instructions in a generated plan are general suggestions, not personal coaching.
      </p>

      <h2>Emergency</h2>
      <p>
        This app is not for emergencies. If you have a medical emergency, contact your local emergency
        service immediately.
      </p>
    </LegalShell>
  );
}
