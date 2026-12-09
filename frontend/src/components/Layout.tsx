import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { className, greeting } from "../lib/format";

const NAV = [
  { to: "/app/dashboard", label: "Dashboard", icon: "◫" },
  { to: "/app/plan", label: "Meal plan", icon: "◍" },
  { to: "/app/workouts", label: "Workouts", icon: "◭" },
  { to: "/app/progress", label: "Progress", icon: "◇" },
  { to: "/app/profile", label: "Profile", icon: "◔" },
];

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-400 font-display text-lg font-bold text-brand-900">
        M
      </span>
      <span className="font-display text-lg font-semibold tracking-tight text-white">
        MIZAN<span className="text-accent-300">.</span>
      </span>
    </div>
  );
}

export default function AppLayout() {
  const { user, signOut, emailVerified } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [resendNote, setResendNote] = useState("");

  async function handleSignOut() {
    await signOut();
    navigate("/login");
  }

  async function resend() {
    try {
      await api.post("/api/auth/resend-verification/");
      setResendNote("Verification email sent. Check your inbox.");
    } catch {
      setResendNote("Could not send the email. Wait a minute, then try again.");
    }
  }

  return (
    <div className="min-h-screen lg:flex">
      <aside className="hidden w-64 shrink-0 flex-col bg-ink px-4 py-6 lg:flex">
        <Logo />
        <nav className="mt-9 flex flex-col gap-1" aria-label="Main navigation">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                className(
                  "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition",
                  isActive ? "bg-white/10 text-white" : "text-white/65 hover:bg-white/5 hover:text-white",
                )
              }
            >
              <span aria-hidden="true" className="text-base opacity-80">
                {item.icon}
              </span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto rounded-xl bg-white/5 p-3 text-xs leading-relaxed text-white/60">
          MIZAN is a planning tool, not a medical service. Estimates are approximate.
          <NavLink to="/disclaimer" className="mt-2 block font-semibold text-accent-300 hover:underline">
            Health disclaimer
          </NavLink>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-line bg-sand/90 backdrop-blur">
          <div className="flex items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex items-center gap-3 lg:hidden">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-ink font-display text-sm font-bold text-accent-300">
                M
              </span>
            </div>
            <div className="hidden min-w-0 sm:block">
              <p className="truncate text-sm text-muted">
                {greeting()}, <span className="font-medium text-ink">{user?.first_name}</span>
              </p>
            </div>
            <div className="relative">
              <button
                onClick={() => setMenuOpen((open) => !open)}
                className="flex items-center gap-2 rounded-full border border-line bg-white py-1 pl-1 pr-3 text-sm font-medium hover:bg-white/70"
                aria-expanded={menuOpen}
                aria-haspopup="true"
              >
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-800">
                  {user?.first_name?.[0]}
                  {user?.last_name?.[0]}
                </span>
                <span className="hidden max-w-[140px] truncate sm:inline">{user?.email}</span>
                <span aria-hidden="true" className="text-muted">▾</span>
              </button>
              {menuOpen && (
                <div className="absolute right-0 mt-2 w-52 overflow-hidden rounded-xl border border-line bg-white py-1 shadow-card">
                  <NavLink
                    to="/app/profile"
                    onClick={() => setMenuOpen(false)}
                    className="block px-4 py-2 text-sm hover:bg-sand"
                  >
                    Profile and settings
                  </NavLink>
                  <button
                    onClick={handleSignOut}
                    className="block w-full px-4 py-2 text-left text-sm hover:bg-sand"
                  >
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
          {!emailVerified && (
            <div className="flex flex-wrap items-center gap-2 bg-accent-100 px-4 py-2 text-xs text-brand-900 sm:px-6">
              <span>Your email is not verified yet.</span>
              <button onClick={resend} className="font-semibold underline underline-offset-2">
                Send the link again
              </button>
              {resendNote && <span className="text-brand-800/80">{resendNote}</span>}
            </div>
          )}
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-24 pt-6 sm:px-6 lg:pb-10">
          <Outlet />
        </main>

        <nav
          className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-white/95 backdrop-blur lg:hidden"
          aria-label="Main navigation"
        >
          <div className="mx-auto flex max-w-md">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  className(
                    "flex flex-1 flex-col items-center gap-0.5 py-2.5 text-[11px] font-medium",
                    isActive ? "text-brand-700" : "text-muted",
                  )
                }
              >
                <span aria-hidden="true" className="text-base">
                  {item.icon}
                </span>
                {item.label.split(" ")[0]}
              </NavLink>
            ))}
          </div>
        </nav>
      </div>
    </div>
  );
}
