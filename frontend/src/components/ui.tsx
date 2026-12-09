import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { className } from "../lib/format";

export function Button({
  variant = "primary",
  loading = false,
  children,
  className: extra,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "accent" | "ghost" | "danger"; loading?: boolean }) {
  return (
    <button className={className(`btn-${variant}`, extra)} disabled={rest.disabled || loading} {...rest}>
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
}

export function Spinner({ className: extra }: { className?: string }) {
  return (
    <svg className={className("animate-spin h-5 w-5", extra)} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-90" fill="currentColor" d="M4 12a8 8 0 018-8v3a5 5 0 00-5 5H4z" />
    </svg>
  );
}

export function Field({
  label,
  htmlFor,
  hint,
  error,
  optional,
  children,
}: {
  label: string;
  htmlFor: string;
  hint?: string;
  error?: string;
  optional?: boolean;
  children: ReactNode;
}) {
  return (
    <div>
      <label className="label" htmlFor={htmlFor}>
        {label}
        {optional && <span className="ml-1 font-normal text-muted">(optional)</span>}
      </label>
      {children}
      {hint && !error && <p className="hint">{hint}</p>}
      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

export function TextInput({ className: extra, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={className("input", extra)} {...rest} />;
}

export function Select({ className: extra, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={className("input appearance-none pr-8", extra)} {...rest}>
      {children}
    </select>
  );
}

export function TextArea({ className: extra, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={className("input min-h-[80px]", extra)} {...rest} />;
}

export function Alert({
  tone = "info",
  title,
  children,
}: {
  tone?: "info" | "error" | "success" | "warning";
  title?: string;
  children: ReactNode;
}) {
  const tones = {
    info: "border-brand-200 bg-brand-50 text-brand-900",
    error: "border-red-200 bg-red-50 text-red-900",
    success: "border-emerald-200 bg-emerald-50 text-emerald-900",
    warning: "border-amber-200 bg-amber-50 text-amber-900",
  } as const;
  return (
    <div className={className("rounded-xl border px-4 py-3 text-sm leading-relaxed", tones[tone])} role={tone === "error" ? "alert" : undefined}>
      {title && <p className="mb-1 font-semibold">{title}</p>}
      {children}
    </div>
  );
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "brand" | "accent" | "warning" }) {
  const tones = {
    neutral: "bg-sand text-muted",
    brand: "bg-brand-50 text-brand-800",
    accent: "bg-accent-100 text-brand-900",
    warning: "bg-amber-100 text-amber-900",
  } as const;
  return <span className={className("chip", tones[tone])}>{children}</span>;
}

export function Skeleton({ className: extra }: { className?: string }) {
  return <div className={className("animate-pulse rounded-lg bg-line/70", extra)} aria-hidden="true" />;
}

export function EmptyState({
  title,
  body,
  action,
  icon = "◎",
}: {
  title: string;
  body: string;
  action?: ReactNode;
  icon?: string;
}) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-12 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-xl text-brand-700" aria-hidden="true">
        {icon}
      </span>
      <h3 className="text-lg font-semibold">{title}</h3>
      <p className="max-w-md text-sm leading-relaxed text-muted">{body}</p>
      {action}
    </div>
  );
}

export function Modal({
  open,
  title,
  children,
  onClose,
  footer,
}: {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
  footer?: ReactNode;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink/40 p-4 sm:items-center" role="dialog" aria-modal="true" aria-label={title}>
      <div className="w-full max-w-md animate-fade-up rounded-2xl bg-white p-5 shadow-xl">
        <div className="mb-3 flex items-start justify-between gap-4">
          <h2 className="text-lg font-semibold">{title}</h2>
          <button onClick={onClose} className="rounded-lg p-1 text-muted hover:bg-sand" aria-label="Close dialog">
            ✕
          </button>
        </div>
        <div className="text-sm leading-relaxed text-muted">{children}</div>
        {footer && <div className="mt-5 flex flex-wrap justify-end gap-2">{footer}</div>}
      </div>
    </div>
  );
}

export function ProgressBar({ value, max, tone = "brand" }: { value: number; max: number; tone?: "brand" | "accent" }) {
  const percent = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-line" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
      <div
        className={className("h-full rounded-full transition-all", tone === "brand" ? "bg-brand-600" : "bg-accent-400")}
        style={{ width: `${percent}%` }}
      />
    </div>
  );
}

export function Stat({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-4">
      <p className="text-xs font-medium uppercase tracking-wider text-muted">{label}</p>
      <p className="mt-1 font-display text-xl font-semibold text-ink">{value}</p>
      {note && <p className="mt-0.5 text-xs text-muted">{note}</p>}
    </div>
  );
}
