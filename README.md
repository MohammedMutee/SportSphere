# SportSphere — AI-powered Community Sports Platform

Find, join and organise local sports sessions. Three-tier architecture:

```
React + Vite + Tailwind (Vercel)  ⇄  Flask REST API + JWT (Render)  ⇄  Supabase PostgreSQL
        Tier 1: client                     Tier 2: server                    Tier 3: database
```

The browser never talks to the database. Only Flask holds DB credentials.

## AI features (each has a rule-based fallback, so the app works without an API key)
1. **For You** recommendations (score: sport, skill, distance, time, spots) + AI "why" sentence
2. **Buddy Finder** — player matchmaking + AI ice-breaker
3. **Natural-language search** — "football tomorrow evening in Hyderabad" → filters
4. **AI Session Writer** — title + description
5. **AI Bio Writer**
6. **SportBot** assistant (knows your profile + live sessions)
7. **Chat moderation** (word list + LLM)
8. **Chat "Catch me up"** summary
9. **Pre-game tips** per session

Providers are a chain set by `AI_PROVIDER`, e.g. `gemini,nvidia`: Gemini 2.5 Flash first (free tier), NVIDIA NIM as backup, then rules.
Also supported: `anthropic` (Claude, official SDK). `none` = rules only.

## Run locally
```bash
# backend (terminal 1)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # optional: add an AI key
.venv/bin/python seed.py --demo # sports + demo users (password: demo123)
.venv/bin/python wsgi.py        # http://localhost:5000

# frontend (terminal 2)
cd frontend
npm install
npm run dev                     # http://localhost:5173  (proxies /api to Flask)
```
Demo login: `arjun@demo.com` / `demo123`

Tests: `cd backend && .venv/bin/pytest -q`

## Deploy
1. **Supabase** → SQL Editor → run `backend/schema.sql`. Copy the **Session pooler** connection string.
2. **Render** → New Web Service (or Blueprint with `render.yaml`), root `backend`, start `gunicorn wsgi:app`.
   Env: `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS=https://<your-app>.vercel.app`, `AI_PROVIDER=gemini,nvidia`, `GEMINI_API_KEY`, `NVIDIA_API_KEY`.
   Region: Singapore (closest to the Supabase DB).
   Then in Render Shell: `python seed.py` (add `--demo` for demo data).
3. **Vercel** → import repo, root `frontend`, env `VITE_API_URL=https://<render-app>.onrender.com/api`.

## Structure
```
backend/app/
  routes/     HTTP layer (controllers)        -> only parse request + return JSON
  services/   business rules + AI features    -> core.py, ai_features.py, ai_client.py
  dao/        data access (all DB queries)
  models/     SQLAlchemy tables
  utils/      JWT auth, errors, geo distance
frontend/src/
  api/client.js   one place for all API calls
  context/        auth state
  components/     Navbar, SessionCard, SportBot, ui
  pages/          Landing, Auth, Dashboard, Discover, SessionForm, SessionDetail, Profile, Buddies, PlayerProfile
```
