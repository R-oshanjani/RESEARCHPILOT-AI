# ResearchPilot AI — Autonomous Multi-Agent AI Research Assistant

ResearchPilot AI is a full-stack autonomous research platform built with **React + Vite + Tailwind CSS**, **Django + Django REST Framework + PostgreSQL**, **Celery + Redis**, **LangGraph + LangChain**, **Tavily Search**, **Hugging Face Sentence Transformers + FAISS**, and **ReportLab**.

---

## Key Capabilities

1. **Five-Agent LangGraph Workflow (`backend/agents/`)**:
   - **Planner Agent (`planner.py`)**: Decomposes topics into sub-questions, search queries, and task schedules.
   - **Research Agent (`researcher.py`)**: Executes Tavily searches, fetches & sanitizes webpage content, deduplicates URLs, and builds a per-research FAISS vector index.
   - **Analysis Agent (`analyst.py`)**: Queries FAISS RAG chunks to compare sources, synthesize findings, and extract insights, advantages, challenges, and opportunities.
   - **Fact-Checking Agent (`fact_checker.py`)**: Audits claims against retrieved FAISS chunks, strips unverified citations, flags unsupported/conflicting claims, and loops back to the Research Agent when evidence is insufficient.
   - **Report Generation Agent (`report_generator.py`)**: Produces a structured multi-section research report with verified references only.
2. **Human-in-the-Loop Checkpointing**:
   - Uses LangGraph `interrupt(...)` backed by `SqliteSaver` so workflows pause before report generation, letting the user inspect sources and flagged claims to **Approve**, **Request Additional Research**, or **Reject**.
3. **Real-Time SSE Streaming**:
   - `/api/research/{id}/stream/` streams live agent status updates and execution logs.
4. **Professional PDF Reports**:
   - ReportLab generates multi-page PDFs with cover page, formatted sections, page numbers, and clickable reference URLs, downloadable only by the report owner.
5. **JWT Authentication & Security**:
   - Custom email-based `User` model, Simple JWT with token rotation & blacklisting, password reset tokens, owner-scoped object permissions, SSRF URL guards, and prompt-injection sanitization for untrusted webpage content.

---

## Project Structure

```text
RESEARCHPILOT AI/
├── backend/
│   ├── accounts/          # Custom User model, JWT auth, profile & password reset APIs
│   ├── agents/            # LangGraph StateGraph, 5 AI agents, FAISS RAG, Tavily tools
│   ├── core/              # Healthcheck, pagination, permissions, exception handler
│   ├── reports/           # ResearchReport model, ReportLab PDF generator, download API
│   ├── research/          # Research, ResearchTask, ResearchSource, AgentExecution, Celery & SSE
│   ├── researchpilot/     # Django settings, URLs, Celery app, WSGI/ASGI
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/    # AgentTimeline, HumanApprovalPanel, SourcesList, StatusBadge, etc.
│   │   ├── context/       # AuthContext (JWT session & profile state)
│   │   ├── hooks/         # useResearchStream (SSE + snapshot sync)
│   │   ├── layouts/       # AppLayout, AuthLayout
│   │   ├── pages/         # Landing, Auth, Dashboard, Workspace, Results, History, Settings
│   │   ├── services/      # Axios client with automatic JWT refresh
│   │   └── tests/         # Vitest + React Testing Library suite
│   └── package.json
└── README.md
```

---

## Local Setup (Windows PowerShell)

### 1. Configure Environment Variables

Copy `backend\.env.example` to `backend\.env` and fill in your credentials:

```powershell
Copy-Item backend\.env.example backend\.env
```

Required external API keys in `backend\.env` for live autonomous research:
- `LLM_PROVIDER=openai` (or `gemini`)
- `OPENAI_API_KEY=...` (supports OpenAI or OpenAI-compatible services like Deploy `portal.deploy.com` when paired with `OPENAI_BASE_URL=https://portal.deploy.com/v1` and `OPENAI_MODEL=<your-model-id>`) or `GOOGLE_API_KEY=...` (when using Gemini)
- `TAVILY_API_KEY=...` (for live web search)

Database & Queue options in `backend\.env`:
- **PostgreSQL (recommended)**: `DB_ENGINE=postgresql` with `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`.
- **SQLite (quick local dev)**: `DB_ENGINE=sqlite`.
- **Celery + Redis**: Ensure Redis is running on `localhost:6379`, or set `CELERY_TASK_ALWAYS_EAGER=True` for single-process local testing.

### 2. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

In a second PowerShell terminal (with Redis running on `localhost:6379`):

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
celery -A researchpilot worker --loglevel=info --pool=solo
```

> Note: `--pool=solo` is required for Celery workers running natively on Windows.

API Documentation (Swagger UI): `http://localhost:8000/api/docs/`

### 3. Frontend Setup

```powershell
cd frontend
Copy-Item .env.example .env
npm.cmd install
npm.cmd run dev
```

Frontend runs at `http://localhost:5173`.

---

## Running Tests

### Backend Tests (Pytest)

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

To run optional live API integration tests (requires real `TAVILY_API_KEY`):

```powershell
.\.venv\Scripts\python.exe -m pytest -v -m integration
```

### Frontend Tests (Vitest)

```powershell
cd frontend
npm.cmd test
```

### Production Build (Frontend)

```powershell
cd frontend
npm.cmd run build
```

Serve `frontend/dist` behind Nginx or a static file host, and run the backend with Waitress/Gunicorn + `collectstatic` + Celery worker.
