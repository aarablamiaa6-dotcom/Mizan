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

## Deploy to PythonAnywhere (free, no card)

The built screens (`frontend/dist`) are committed, so the server needs no
Node.js. Groq's API address is on PythonAnywhere's allowlist, so AI plans work
there.

1. Make a free **Beginner** account at <https://www.pythonanywhere.com>. No card.
2. Open **Consoles → Bash** and run:

   ```bash
   git clone https://github.com/aarablamiaa6-dotcom/Mizan.git
   cd Mizan
   mkvirtualenv --python=/usr/bin/python3.12 mizan
   pip install -r backend/requirements.txt
   python backend/manage.py migrate --noinput
   python backend/manage.py collectstatic --noinput
   ```

   If `3.12` is not found, run `ls /usr/bin/python3.*` and use the highest one.
3. Open **Web → Add a new web app → Manual configuration → Python 3.x**.
4. In the same **Web** tab:
   - **Source code**: `/home/USERNAME/Mizan`
   - **Virtualenv**: `/home/USERNAME/.virtualenvs/mizan`
   - **WSGI configuration file**: open it, delete everything, paste all of
     `deploy/pythonanywhere_wsgi.py`, save.
5. Click **Reload**. Open `https://USERNAME.pythonanywhere.com/api/health/`. It
   must show `ok`.

To turn on plan generation, get a free key at <https://console.groq.com>, then
in the Bash console run `nano ~/.mizan_ai_key`, paste the key, save, and click
**Reload**. The key stays on the server and is never committed.

Free-plan limits:
- Click **Run until 3 months from today** in the Web tab when the app stops.
- 512 MiB of disk and 100 CPU-seconds a day. Enough for this app, not for heavy
  traffic.
- The database is the SQLite file `backend/db.sqlite3`. Back it up by
  downloading it from the **Files** tab.
- Email still uses the console backend, so verification links appear only in
  the error log (`/var/log/USERNAME.pythonanywhere.com.error.log`).

## Or deploy to Render (free, no card)

1. Sign in at <https://render.com> with GitHub. Allow access to the `Mizan`
   repo.
2. Click **New → Blueprint**, pick the repo `Mizan` and the branch with
   `render.yaml`.
3. Click **Deploy Blueprint**, then **Apply**. Nothing must be filled in.
4. Wait for the build. Open `https://YOUR-URL/api/health/`. It must show `ok`.

To turn on plan generation, add a free Groq key: sign up at
<https://console.groq.com>, create a key, then open the Render service →
**Environment** → add `AI_API_KEY` → **Save**. `AI_BASE_URL` and `AI_MODEL` are
already set to Groq values. Never commit the key.

Free-plan limits:
- The web service sleeps after 15 minutes without visitors. The next visit takes
  about a minute.
- The free Render database expires 30 days after creation. Then make a free
  Neon database (<https://neon.com>) and set `DATABASE_URL` to its connection
  string, which fixes the limit for good.
- The Groq free plan allows 1,000 requests a day. One week plan uses one
  request.
- Email still uses the console backend, so verification and reset links appear
  in the Render log only. Set the `EMAIL_*` values to send real mail.

On another host, run these commands (add `npm --prefix frontend run build` if the
host has Node.js):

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
