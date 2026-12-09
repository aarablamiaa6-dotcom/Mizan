import { useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError, api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Alert, Button, Field, TextInput } from "../components/ui";
import type { NextStep } from "../lib/types";

const COUNTRY_CODES = [
  { code: "+212", label: "Morocco +212" },
  { code: "+33", label: "France +33" },
  { code: "+34", label: "Spain +34" },
  { code: "+32", label: "Belgium +32" },
  { code: "+31", label: "Netherlands +31" },
  { code: "+39", label: "Italy +39" },
  { code: "+44", label: "United Kingdom +44" },
  { code: "+1", label: "United States +1" },
  { code: "+90", label: "Türkiye +90" },
  { code: "+971", label: "UAE +971" },
];

function AuthShell({ title, subtitle, children, footer }: { title: string; subtitle: string; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="min-h-screen bg-sand">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink font-display font-bold text-accent-300">
            M
          </span>
          <span className="font-display font-semibold">MIZAN</span>
        </Link>
        <Link to="/" className="text-sm text-muted hover:text-ink">
          Back to home
        </Link>
      </header>
      <main className="mx-auto flex max-w-md flex-col px-5 pb-16 pt-4">
        <h1 className="font-display text-2xl tracking-tight">{title}</h1>
        <p className="mt-1.5 text-sm leading-relaxed text-muted">{subtitle}</p>
        <div className="mt-6 rounded-2xl border border-line bg-white p-5 shadow-card sm:p-6">{children}</div>
        {footer && <div className="mt-5 text-center text-sm text-muted">{footer}</div>}
      </main>
    </div>
  );
}

function useServerErrors() {
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  function handle(error: unknown) {
    if (error instanceof ApiError) {
      setMessage(error.message);
      setFields(error.fields);
    } else {
      setMessage("Something went wrong. Please try again.");
      setFields({});
    }
  }
  function clear() {
    setMessage("");
    setFields({});
  }
  return { message, fields, handle, clear, setMessage };
}

function routeFor(step: NextStep): string {
  if (step === "onboarding") return "/onboarding";
  if (step === "generate_plan") return "/app/plan";
  return "/app/dashboard";
}

export function Login() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation() as { state?: { from?: string } };
  const { message, handle, clear, setMessage } = useServerErrors();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    clear();
    setSubmitting(true);
    try {
      const data = await signIn(email.trim(), password);
      const target = location.state?.from && location.state.from.startsWith("/app")
        ? location.state.from
        : routeFor(data.next_step);
      navigate(target, { replace: true });
    } catch (error) {
      if (error instanceof ApiError && error.status === 429) {
        setMessage("Too many attempts. Wait a minute, then try again.");
      } else {
        handle(error);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Sign in to see today's meals and training."
      footer={
        <>
          New to MIZAN?{" "}
          <Link to="/signup" className="btn-link">
            Create an account
          </Link>
        </>
      }
    >
      <form className="space-y-4" onSubmit={submit} noValidate>
        {message && <Alert tone="error">{message}</Alert>}
        <Field label="Email address" htmlFor="email">
          <TextInput
            id="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </Field>
        <Field label="Password" htmlFor="password">
          <TextInput
            id="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </Field>
        <div className="flex justify-end">
          <Link to="/forgot-password" className="text-xs font-semibold text-brand-700 hover:underline">
            Forgot your password?
          </Link>
        </div>
        <Button type="submit" loading={submitting} className="w-full">
          Sign in
        </Button>
      </form>
    </AuthShell>
  );
}

export function Signup() {
  const { signUp } = useAuth();
  const navigate = useNavigate();
  const { message, fields, handle, clear } = useServerErrors();
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    password_confirmation: "",
    accepted_terms: false,
  });
  const [countryCode, setCountryCode] = useState("+212");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  function update(key: string, value: string | boolean) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function validate() {
    const errors: Record<string, string> = {};
    const digits = phoneNumber.replace(/\D/g, "");
    if (!form.first_name.trim()) errors.first_name = "Enter your first name.";
    if (!form.last_name.trim()) errors.last_name = "Enter your last name.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) errors.email = "Enter a valid email address.";
    if (digits.length < 6 || digits.length > 12) errors.phone = "Enter your phone number without spaces.";
    if (form.password.length < 8) errors.password = "Use at least 8 characters.";
    if (form.password !== form.password_confirmation) errors.password_confirmation = "The passwords do not match.";
    if (!form.accepted_terms) errors.accepted_terms = "Accept the terms, privacy policy, and health disclaimer.";
    setLocalErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    clear();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const data = await signUp({
        ...form,
        email: form.email.trim(),
        phone: `${countryCode}${phoneNumber.replace(/\D/g, "")}`,
      });
      navigate(routeFor(data.next_step), { replace: true });
    } catch (error) {
      handle(error);
    } finally {
      setSubmitting(false);
    }
  }

  const errorFor = (key: string) => localErrors[key] || fields[key];

  return (
    <AuthShell
      title="Create your account"
      subtitle="Your data stays private and you can export or delete it at any time."
      footer={
        <>
          Already have an account?{" "}
          <Link to="/login" className="btn-link">
            Sign in
          </Link>
        </>
      }
    >
      <form className="space-y-4" onSubmit={submit} noValidate>
        {message && <Alert tone="error">{message}</Alert>}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="First name" htmlFor="first_name" error={errorFor("first_name")}>
            <TextInput
              id="first_name"
              autoComplete="given-name"
              value={form.first_name}
              onChange={(event) => update("first_name", event.target.value)}
            />
          </Field>
          <Field label="Last name" htmlFor="last_name" error={errorFor("last_name")}>
            <TextInput
              id="last_name"
              autoComplete="family-name"
              value={form.last_name}
              onChange={(event) => update("last_name", event.target.value)}
            />
          </Field>
        </div>
        <Field label="Email address" htmlFor="signup-email" error={errorFor("email")}>
          <TextInput
            id="signup-email"
            type="email"
            autoComplete="email"
            value={form.email}
            onChange={(event) => update("email", event.target.value)}
          />
        </Field>
        <Field
          label="Phone number"
          htmlFor="phone"
          hint="Pick your country code, then enter the number without spaces."
          error={errorFor("phone")}
        >
          <div className="flex gap-2">
            <select
              aria-label="Country code"
              className="input w-[9.5rem] shrink-0 appearance-none pr-2"
              value={countryCode}
              onChange={(event) => setCountryCode(event.target.value)}
            >
              {COUNTRY_CODES.map((country) => (
                <option key={country.code} value={country.code}>
                  {country.label}
                </option>
              ))}
            </select>
            <input
              id="phone"
              className="input"
              inputMode="tel"
              autoComplete="tel-national"
              placeholder="6 12 34 56 78"
              value={phoneNumber}
              onChange={(event) => setPhoneNumber(event.target.value)}
            />
          </div>
        </Field>
        <Field
          label="Password"
          htmlFor="signup-password"
          hint="At least 8 characters. Avoid common passwords."
          error={errorFor("password")}
        >
          <TextInput
            id="signup-password"
            type="password"
            autoComplete="new-password"
            value={form.password}
            onChange={(event) => update("password", event.target.value)}
          />
        </Field>
        <Field label="Confirm password" htmlFor="signup-password-2" error={errorFor("password_confirmation")}>
          <TextInput
            id="signup-password-2"
            type="password"
            autoComplete="new-password"
            value={form.password_confirmation}
            onChange={(event) => update("password_confirmation", event.target.value)}
          />
        </Field>
        <div>
          <label className="flex items-start gap-2.5 text-xs leading-relaxed text-muted">
            <input
              type="checkbox"
              className="mt-0.5 h-4 w-4 rounded border-line text-brand-600"
              checked={form.accepted_terms}
              onChange={(event) => update("accepted_terms", event.target.checked)}
            />
            <span>
              I accept the{" "}
              <Link to="/privacy" className="font-semibold text-brand-700 hover:underline">
                privacy policy
              </Link>{" "}
              and I read the{" "}
              <Link to="/disclaimer" className="font-semibold text-brand-700 hover:underline">
                health disclaimer
              </Link>
              . MIZAN is not a medical service.
            </span>
          </label>
          {errorFor("accepted_terms") && <p className="error-text">{errorFor("accepted_terms")}</p>}
        </div>
        <Button type="submit" loading={submitting} className="w-full">
          Create account
        </Button>
      </form>
    </AuthShell>
  );
}

export function ForgotPassword() {
  const { message, handle, clear } = useServerErrors();
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    clear();
    setSubmitting(true);
    try {
      const data = await api.post<{ detail: string }>("/api/auth/password/forgot/", { email: email.trim() });
      setSent(data.detail);
    } catch (error) {
      handle(error);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Enter your email address and we will send a reset link if an account exists."
      footer={
        <Link to="/login" className="btn-link">
          Back to sign in
        </Link>
      }
    >
      {sent ? (
        <div className="space-y-3">
          <Alert tone="success">{sent}</Alert>
          <p className="text-xs leading-relaxed text-muted">
            The link expires in 2 hours. Check your spam folder if you do not see the message.
          </p>
        </div>
      ) : (
        <form className="space-y-4" onSubmit={submit} noValidate>
          {message && <Alert tone="error">{message}</Alert>}
          <Field label="Email address" htmlFor="forgot-email">
            <TextInput
              id="forgot-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </Field>
          <Button type="submit" loading={submitting} className="w-full">
            Send reset link
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { message, fields, handle, clear } = useServerErrors();
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [done, setDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const token = params.get("token") || "";

  async function submit(event: FormEvent) {
    event.preventDefault();
    clear();
    if (password !== confirmation) {
      handle(new ApiError(400, "The passwords do not match.", { password_confirmation: "The passwords do not match." }));
      return;
    }
    setSubmitting(true);
    try {
      await api.post("/api/auth/password/reset/", {
        token,
        password,
        password_confirmation: confirmation,
      });
      setDone(true);
    } catch (error) {
      handle(error);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell title="Choose a new password" subtitle="Your reset link is valid for 2 hours.">
      {!token ? (
        <Alert tone="error">This page needs a reset link. Request a new one from the sign-in page.</Alert>
      ) : done ? (
        <div className="space-y-3">
          <Alert tone="success">Your password has been updated.</Alert>
          <Button className="w-full" onClick={() => navigate("/login")}>
            Go to sign in
          </Button>
        </div>
      ) : (
        <form className="space-y-4" onSubmit={submit} noValidate>
          {message && <Alert tone="error">{message}</Alert>}
          <Field label="New password" htmlFor="new-password" error={fields.password} hint="At least 8 characters.">
            <TextInput
              id="new-password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </Field>
          <Field label="Confirm new password" htmlFor="new-password-2" error={fields.password_confirmation}>
            <TextInput
              id="new-password-2"
              type="password"
              autoComplete="new-password"
              value={confirmation}
              onChange={(event) => setConfirmation(event.target.value)}
            />
          </Field>
          <Button type="submit" loading={submitting} className="w-full">
            Update password
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export function VerifyEmail() {
  const [params] = useSearchParams();
  const { user, refresh } = useAuth();
  const [state, setState] = useState<"idle" | "working" | "done" | "error">("idle");
  const [message, setMessage] = useState("");
  const token = params.get("token") || "";

  async function confirm() {
    setState("working");
    try {
      await api.post("/api/auth/verify-email/", { token });
      await refresh();
      setState("done");
    } catch (error) {
      setState("error");
      setMessage(error instanceof ApiError ? error.message : "Could not verify this link.");
    }
  }

  return (
    <AuthShell title="Verify your email" subtitle="Confirming your address protects your account.">
      {!token ? (
        <Alert tone="error">This page needs a verification link from your email.</Alert>
      ) : state === "done" ? (
        <div className="space-y-3">
          <Alert tone="success">Your email is verified. Thank you.</Alert>
          <Link to={user ? "/app/dashboard" : "/login"} className="btn-primary w-full">
            {user ? "Open dashboard" : "Sign in"}
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {state === "error" && <Alert tone="error">{message}</Alert>}
          <p className="text-sm text-muted">
            {user ? "Press the button to confirm this address." : "Sign in first, then open this link again."}
          </p>
          <Button className="w-full" loading={state === "working"} onClick={confirm} disabled={!user}>
            Confirm my email
          </Button>
        </div>
      )}
    </AuthShell>
  );
}
