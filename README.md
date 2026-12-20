# RepoMind AI — Intelligent GitHub Repository Analyst

Full-stack AI application that analyzes public GitHub repositories using the **GitHub REST API**, **Python static analysis (Pylint & Bandit)**, and a **three-agent Gemini AI pipeline** coordinated by a Python orchestrator.

## Key Features
- **GitHub Repository URL Input** — Validates `https://github.com/owner/repo` or `owner/repo` and tracks real-time pipeline steps.
- **Metadata & Language Statistics** — Stars, forks, open issues, license, topics, default branch, and stacked language breakdown.
- **Interactive File Explorer** — Collapsible repository tree with search, AI-sampled badges, and on-demand source code preview.
- **Three Specialized Logical AI Agents** (coordinated by `backend/app/agents/orchestrator.py`):
  1. **Repository Explorer Agent** — Architecture style, tech stack, entry points, module responsibilities, data flow, and Mermaid diagram.
  2. **Code Review Agent** — Synthesizes Pylint & Bandit findings with LLM code quality and security review across all languages.
  3. **Documentation Agent** — Audits existing README gaps and generates an improved, copyable/downloadable `README.md`.
- **Consolidated Analysis Report** — Weighted overall health score (0–100 + Grade), category breakdown, top risks, strengths, and prioritized action plan.
- **Persisted Analysis History** — Searchable history backed by SQLAlchemy (SQLite locally, Supabase PostgreSQL in production).
- **JSON & PDF Export** — One-click `.json` and ReportLab-generated `.pdf` downloads.

## Tech Stack
- **Frontend:** React 19 + Vite + TypeScript + Tailwind CSS (Vercel)
- **Backend:** Python + FastAPI + SQLAlchemy 2.0 + ReportLab (Render)
- **AI:** Google Gemini API (`google-genai`, default `gemini-3.5-flash-lite`)
- **Static Analysis:** Pylint & Bandit
- **Database:** SQLite (local) / Supabase PostgreSQL (production)

## Local Development Setup

### 1. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
```
Edit `backend/.env` and set your `GEMINI_API_KEY` (and optionally a `GITHUB_TOKEN` to increase GitHub's rate limit from 60/hr to 5,000/hr):
```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GITHUB_TOKEN=
DATABASE_URL=sqlite:///./repomind.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Start the API server:
```bash
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. Vite proxies `/api/*` to `http://127.0.0.1:8000` automatically during local development.

## Production Deployment

### 1. Database (Supabase PostgreSQL)
1. Create a Supabase project and copy the **Transaction / Session Pooler** PostgreSQL connection string (`postgresql://postgres.<ref>:<password>@...pooler.supabase.com:6543/postgres`).
2. SQLAlchemy automatically normalizes `postgresql://` to `postgresql+psycopg://` and creates the `analyses` table on startup.

### 2. Backend (Render)
1. Connect this repository to Render using `render.yaml` (or create a Web Service with Root Directory `backend`).
2. Set environment variables in Render:
   - `GEMINI_API_KEY`
   - `GEMINI_MODEL=gemini-3.5-flash-lite`
   - `GITHUB_TOKEN` (recommended)
   - `DATABASE_URL` (your Supabase PostgreSQL connection string)
   - `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`

### 3. Frontend (Vercel)
1. Import the repository into Vercel and set **Root Directory** to `frontend`.
2. Add environment variable:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
3. Deploy — `frontend/vercel.json` handles SPA routing automatically.
