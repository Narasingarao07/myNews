# MyNews – A Personalized AI News Hub

MyNews is a responsive, AI-powered personalized news intelligence platform inspired by Dailyhunt's clean news-browsing experience. It collects real articles from AI, Product Management, Research, and Tech sources, filters duplicates, summarizes stories, ranks personalized relevance, detects breaking updates, and answers **"Why should I read this?"** on every article.

## Architecture

- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui-style components, Lucide Icons, React Router, TanStack Query, Axios.
- **Backend (`backend/`)**: Python, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, APScheduler (local MVP) + Celery/Redis (production), `httpx`, `feedparser`, `beautifulsoup4`.
- **Database**: PostgreSQL in production (`docker-compose.yml` / managed Postgres), SQLite supported out of the box for local MVP development (`sqlite:///./mynews.db`).
- **AI Intelligence**: Configurable Gemini (`GEMINI_API_KEY`) or OpenAI (`OPENAI_API_KEY`) structured JSON analysis with prompt-injection boundaries, plus a transparent article-grounded extractive fallback when no LLM key is set.
- **Email Notifications**: Resend API integration (`RESEND_API_KEY`) for Daily Digests (default 8:00 AM `Asia/Kolkata`) and Breaking News Alerts with deduplication and delivery tracking.

## Local Development Setup

### 1. Environment Variables
Copy `.env.example` to `.env` in the repository root and configure optional keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `RESEND_API_KEY`).

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs (Swagger UI): `http://localhost:8000/docs`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:5173`

## Running Tests

### Backend (Pytest)
```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```

### Frontend (Vitest + React Testing Library)
```bash
cd frontend
npm test
npm run build
```

## Production Deployment

### Docker Compose (Full Stack with PostgreSQL, Redis & Celery)
```bash
cp .env.example .env
docker compose up --build -d
```

### Cloud Deployment
- **Frontend**: Deploy `frontend/` to **Vercel** (`npm run build`, output `dist`, set `VITE_API_BASE_URL` to your backend `/api` URL).
- **Backend + Worker**: Deploy `backend/` to **Render** or **Railway** using `backend/Dockerfile` with managed **PostgreSQL** and **Redis**, setting `USE_CELERY=true`.
