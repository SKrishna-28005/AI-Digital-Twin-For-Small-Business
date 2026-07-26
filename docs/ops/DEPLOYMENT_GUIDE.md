# Deployment & Operations Guide

## 1. Overview

The system is deployed on **free‑tier** services only:

| Component | Service | Free Tier Limits |
|-----------|---------|-----------------|
| Frontend | **Vercel** | 100 GB bandwidth/month, serverless functions |
| Backend | **Render** | 750 hours/month, auto‑sleep after 15 min inactivity |
| Database | **Supabase** (Postgres) | 500 MB storage, 2 GB transfer/month |
| LLM API | **Gemini 1.5 Flash** | 15 RPM, 1M tokens/day |

> **Note**: Render free tier instances spin down after inactivity. First request after sleep takes ~30 seconds (cold start). This is acceptable for a demo.

## 2. Prerequisites

### 2.1 Accounts (all free)
- [Vercel](https://vercel.com/) — GitHub‑connected
- [Render](https://render.com/) — GitHub‑connected
- [Supabase](https://supabase.com/) — project created
- [Google AI Studio](https://aistudio.google.com/) — Gemini API key

### 2.2 Local Tools
- Node.js ≥ 18
- Python ≥ 3.10
- Git
- npm or pnpm

## 3. Environment Variables

### 3.1 Backend (`.env`)

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname
# Or for local dev:
# DATABASE_URL=sqlite:///./dev.db

# LLM
GEMINI_API_KEY=your_gemini_api_key_here

# CORS
FRONTEND_URL=https://your-app.vercel.app
# For local dev:
# FRONTEND_URL=http://localhost:3000

# App
ENV=production  # or "development"
PORT=8000
LOG_LEVEL=info
```

### 3.2 Frontend (`.env.local`)

```bash
NEXT_PUBLIC_API_URL=https://your-backend.onrender.com
# For local dev:
# NEXT_PUBLIC_API_URL=http://localhost:8000
```

> **Security**: Never commit `.env` files. Use `.env.example` templates tracked in Git.

## 4. Local Development Setup

### 4.1 Backend

```bash
# Clone repo
git clone https://github.com/your-org/AI-Digital-Twin-For-Small-Business.git
cd AI-Digital-Twin-For-Small-Business

# Create virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your keys

# Run data pipeline
python data_pipeline.py

# Start server
uvicorn app.main:app --reload --port 8000
```

### 4.2 Frontend

```bash
cd frontend/

# Install dependencies
npm install

# Copy environment template
cp .env.example .env.local
# Edit .env.local

# Start dev server
npm run dev
# → http://localhost:3000
```

### 4.3 Database (Local)

**Option A — SQLite (simplest):**
```bash
# Set in .env:
DATABASE_URL=sqlite:///./dev.db
# Tables created automatically on first run
```

**Option B — Supabase (production‑like):**
```bash
# Set in .env:
DATABASE_URL=postgresql://postgres:your-password@db.your-project.supabase.co:5432/postgres
# Run migrations:
python -m alembic upgrade head
```

## 5. Deployment — Backend (Render)

### 5.1 Create Service

1. Go to [Render Dashboard](https://dashboard.render.com/).
2. Click **New → Web Service**.
3. Connect your GitHub repo.
4. Configure:
   - **Name**: `ai-digital-twin-api`
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Plan**: Free

### 5.2 Environment Variables

Add in Render dashboard → Environment:
- `DATABASE_URL` (Supabase connection string)
- `GEMINI_API_KEY`
- `FRONTEND_URL` (your Vercel URL)
- `ENV=production`

### 5.3 Health Check

- **Path**: `/api/health`
- Render will ping this to verify the service is running.

## 6. Deployment — Frontend (Vercel)

### 6.1 Deploy

1. Go to [Vercel Dashboard](https://vercel.com/dashboard).
2. Click **Import Project** → select your GitHub repo.
3. Set **Root Directory**: `frontend/` (if monorepo).
4. **Framework Preset**: Next.js (auto‑detected).
5. Add environment variable:
   - `NEXT_PUBLIC_API_URL` = your Render backend URL.
6. Click **Deploy**.

### 6.2 Custom Domain (Optional)

- Vercel provides a free `*.vercel.app` subdomain.
- Custom domain can be added for free (bring your own DNS).

## 7. Deployment — Database (Supabase)

### 7.1 Create Project

1. Go to [Supabase Dashboard](https://supabase.com/dashboard).
2. **New Project** → choose region closest to Render's region.
3. Note the connection string from **Settings → Database**.

### 7.2 Initialize Schema

Run the SQL from `DATA_STRATEGY.md` § Database Schema:

```sql
CREATE TABLE businesses (...);
CREATE TABLE historical_data (...);
CREATE TABLE forecast_cache (...);
```

Or use Alembic migrations:
```bash
python -m alembic upgrade head
```

### 7.3 Seed Demo Data

```bash
python scripts/seed_demo_businesses.py
```

## 8. CI/CD Pipeline

### 8.1 Vercel (Frontend)
- **Automatic**: Every push to `main` triggers a build and deploy.
- **Preview**: Every PR gets a preview URL.

### 8.2 Render (Backend)
- **Automatic**: Every push to `main` triggers a build and deploy.
- **Manual deploy**: Available via Render dashboard.

### 8.3 GitHub Actions (Optional — Testing)

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - run: pytest tests/ -v

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 18
      - run: cd frontend && npm ci && npm test
```

## 9. Monitoring & Logging

| Tool | Purpose | Cost |
|------|---------|------|
| Render logs | Backend stdout/stderr | Free |
| Vercel logs | Frontend build + function logs | Free |
| Supabase logs | Database queries | Free |
| Custom `/api/health` | Uptime monitoring | Free |

### Application Logging

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ai_twin")
```

## 10. Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| Backend 30s cold start | Render free tier sleeps after 15 min | Expected behavior; add a loading state in frontend |
| CORS errors | `FRONTEND_URL` mismatch | Verify exact URL in backend `.env` (no trailing slash) |
| Gemini API 429 | Rate limit exceeded | Implement exponential backoff; check token usage |
| Supabase connection timeout | Wrong region or connection string | Verify connection string in Render env vars |
| Frontend build fails | Missing `NEXT_PUBLIC_API_URL` | Add env var in Vercel dashboard |
| Database migrations fail | Schema mismatch | Run `alembic downgrade -1` then `upgrade head` |
