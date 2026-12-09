export function kg(value: number | string | null | undefined, digits = 1): string {
  if (value === null || value === undefined || value === "") return "—";
  const number = Number(value);
  if (Number.isNaN(number)) return "—";
  return `${number.toFixed(digits).replace(/\.0$/, "")} kg`;
}

export function num(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat("en-GB").format(Math.round(value));
}

export function kcal(value: number | null | undefined): string {
  return value === null || value === undefined ? "—" : `${num(value)} kcal`;
}

export function shortDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(`${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export function todayIso(): string {
  const now = new Date();
  const offset = now.getTimezoneOffset();
  return new Date(now.getTime() - offset * 60_000).toISOString().slice(0, 10);
}

export function weekdayFor(dateIso: string): number {
  const date = new Date(`${dateIso}T00:00:00`);
  const day = date.getDay();
  return day === 0 ? 7 : day;
}

export function greeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

export function className(...values: (string | false | null | undefined)[]): string {
  return values.filter(Boolean).join(" ");
}

export function secondsLabel(seconds: number | null): string {
  if (!seconds) return "—";
  if (seconds < 60) return `${seconds}s`;
  return `${Math.round(seconds / 60)} min`;
}
