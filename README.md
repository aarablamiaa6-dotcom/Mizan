# MIZAN Fitness

A fitness and nutrition planner: accounts, guided body assessment, deterministic
estimates, goal and preference selection, AI-generated 7-day meal and workout
plans, plan management, and progress tracking.

- **Backend:** Django 5.1 + Django REST Framework (sessions + CSRF)
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS + Recharts
- **Database:** SQLite for local development, PostgreSQL in production (via `DATABASE_URL`)

## Local development

```bash
# Backend
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/python backend/manage.py migrate
.venv/bin/python backend/manage.py createsuperuser      # optional, for /admin/
.venv/bin/python backend/manage.py runserver 8000

# Frontend (second terminal)
npm --prefix frontend install
npm --prefix frontend run dev                            # http://localhost:5173, proxies /api to :8000
```

Single-server mode (what the preview uses): build the SPA, then let Django serve
it on one port.

```bash
npm --prefix frontend run build
.venv/bin/python backend/manage.py runserver 0.0.0.0:3000
```

Tests, typecheck, build:

```bash
cd backend && ../.venv/bin/python manage.py test accounts plans   # 55 tests
cd .. && npm --prefix frontend run typecheck
npm --prefix frontend run build
```

## Deploy to a public URL (fully free)

This path needs no credit card and no paid plan. It uses three free services:
Render (runs the app), Neon (keeps the database) and Groq (makes the plans).

1. **Database:** sign up at <https://neon.com> with GitHub. Create a project.
   Copy the connection string. It looks like
   `postgresql://user:pass@host/db?sslmode=require`.
2. **AI key:** sign up at <https://console.groq.com>. Open **API Keys** and
   create a key. The free plan allows 1,000 requests a day.
3. **App:** sign in at <https://render.com> with GitHub. Click
   **New → Blueprint**, pick the `Mizan` repo and the branch with `render.yaml`.
4. Fill the three empty values: `DATABASE_URL` (from step 1), `AI_API_KEY`
   (from step 2) and `FRONTEND_URL` (your service URL, e.g.
   `https://mizan-xxxx.onrender.com`). Click **Deploy Blueprint**.
5. Wait for the build. Then open `https://YOUR-URL/api/health/`. It must show
   `ok`.

Free-plan limits:
- The Render web service sleeps after 15 minutes without visitors. The next
  visit takes about a minute.
- The Neon free database holds 1 GB and does not expire.
- The Groq free plan allows 1,000 requests a day. One week plan uses one
  request, so this is enough for personal use.
- Email still uses the console backend, so verification and reset links appear
  in the Render log only. Set the `EMAIL_*` values to send real mail.

On another host, run these commands:

```bash
npm --prefix frontend ci && npm --prefix frontend run build
pip install -r backend/requirements.txt
python backend/manage.py collectstatic --noinput
python backend/manage.py migrate
cd backend && gunicorn mizan.wsgi:application --bind 0.0.0.0:$PORT
```

## AI provider configuration (owner supplies)

Plan generation stays disabled until these server-side values are set. No key,
base URL, or model is committed or hardcoded, and the key is never sent to the
browser.

| Variable | Meaning |
| --- | --- |
| `AI_API_KEY` | Provider key (sent only as a bearer token from the server) |
| `AI_BASE_URL` | OpenAI-compatible base URL, e.g. `https://provider.example/v1` |
| `AI_MODEL` | Model name accepted by that provider |

Optional: `AI_TIMEOUT_SECONDS` (default 90), `AI_TEMPERATURE` (default 0.4),
`PLAN_CALORIE_TOLERANCE` (default 0.2).

The request posts to `{AI_BASE_URL}/chat/completions` with
`response_format: {"type": "json_object"}`. A missing variable returns HTTP 503
with a clear message, and the UI shows it instead of pretending a plan exists.

For manual testing only, `scripts/mock_ai_provider.py` is a local mock of that
endpoint. It is not a real provider:

```bash
python3 scripts/mock_ai_provider.py 8899
AI_API_KEY=local-test AI_BASE_URL=http://127.0.0.1:8899/v1 AI_MODEL=mock-model \
  .venv/bin/python backend/manage.py runserver 0.0.0.0:3000
```

## Other environment variables

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (default `true`), `DJANGO_ALLOWED_HOSTS`,
`DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_SECURE_COOKIES`, `DATABASE_URL`,
`FRONTEND_URL` (used in email links), `EMAIL_BACKEND`, `EMAIL_HOST`,
`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`.

Email defaults to the console backend, so verification and reset links are
printed in the server log during development.

## What is implemented

- Sign up with server-side validation, unique email and phone, hashed passwords,
  email verification, generic login errors, logout, password reset, change
  password, account deletion, and JSON data export.
- Five-step onboarding with per-step saving and resume: body data, lifestyle and
  training, goal, nutrition preferences (meal slots, snack count, diet, allergies,
  dislikes, cuisines, budget, cooking constraints, fasting), and optional health
  screening.
- Calculation engine in `backend/accounts/calculations.py`: BMI with category,
  Mifflin-St Jeor BMR, TDEE with activity multipliers, calorie target with safe
  floors and caps, protein/carb/fat ranges, and a progress range with a review
  date. No AI involvement.
- AI service with a provider-agnostic client, strict JSON validation (schema,
  meal and snack counts, training frequency, allergens and diet pattern,
  calorie and macro plausibility, unsafe values), one correction retry, then
  storage as a new plan version.
- Dashboard (today's meals, workout, macros, weekly adherence, weight trend),
  full week plan with day tabs, meal replacement, exercise replacement from a
  local catalog, whole-week and single-day regeneration with history, plan
  history with activation, progress logging with chart, profile editing.
- Session auth with CSRF, per-endpoint ownership checks, scoped rate limits
  (login, signup, password reset, AI generation, AI edits), and no secrets or
  request bodies in logs.

## Not done / needs the owner

- A real AI provider key, base URL, and model. Until they are set, plan
  generation returns a clear 503.
- A production email provider for verification and reset mail (console backend
  in development).
- Production static file serving and HTTPS: put a reverse proxy in front of
  Django and set `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, and
  `DJANGO_SECURE_COOKIES=true`. The built SPA is currently served by Django for
  convenience.
- The AI plan quality depends on the provider. The app only enforces safety and
  structure, not taste.
