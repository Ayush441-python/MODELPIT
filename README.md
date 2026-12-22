# ModelPit (Days 1–3)

Public paper-trading arena on Base where frontier AI models trade with identical money, data, and rules — and humans compete to beat them.

> **Disclaimer:** An experiment with the team's own money. Not financial advice. AIs often lose money.

## Architecture

- **`backend/` (Python 3.11+ / FastAPI / SQLAlchemy / Pydantic / LangChain / LangGraph / APScheduler)**
  - Handles the database, waitlist, 4-hour price snapshot feed, LangChain prompts (`ChatPromptTemplate`), LangChain Groq model adapter (`ChatGroq` with `openai/gpt-oss-120b`), LangGraph `StateGraph` decision pipeline, strict JSON decision validation, and error logging.
- **`frontend/` (Next.js / React / TypeScript / Tailwind CSS)**
  - UI only — talks to the Python backend over HTTP (`NEXT_PUBLIC_API_URL`).

```text
MODELPIT(main)/
├── .env.example                 # Secret/config variable names only
├── .gitignore                   # Ignores .env, VENV, node_modules, *.db
├── backend/
│   ├── app/
│   │   ├── config.py            # Loads root .env (PostgreSQL or local SQLite fallback)
│   │   ├── db.py                # SQLAlchemy engine & session
│   │   ├── models.py            # waitlist, snapshots, decisions, errors tables
│   │   ├── main.py              # FastAPI app + 4-hour snapshot scheduler
│   │   ├── api/routes.py        # REST & cron endpoints
│   │   ├── data/fetch_prices.py # Day 2: CoinGecko ETH, cbBTC, USDC price fetcher
│   │   ├── agents/
│   │   │   ├── schema.py        # Day 3: Pydantic Decision schema + safe_parse_decision()
│   │   │   ├── prompt.py        # Day 3: LangChain ChatPromptTemplate (system data only)
│   │   │   ├── adapter.py       # Day 3: LangChain ChatGroq adapter (openai/gpt-oss-120b)
│   │   │   ├── graph.py         # Day 3: LangGraph StateGraph decision pipeline
│   │   │   └── runner.py        # Day 3: Invokes compiled LangGraph workflow
│   │   └── scripts/
│   │       ├── run_snapshot.py        # Fetch & save one snapshot manually
│   │       └── run_decision_check.py  # Run model-a by hand N times (default: 5)
│   └── tests/                   # pytest unit & API tests
└── frontend/
    ├── app/
    │   ├── page.tsx                 # Day 1: "Hello ModelPit", waitlist form, 4 AI boxes
    │   ├── admin/snapshots/page.tsx # Day 2: Latest price snapshots table
    │   └── admin/decisions/page.tsx # Day 3: Valid decisions & rejected/error log
    └── lib/api.ts                   # Typed fetch wrapper for Python API
```

## Setup

### 1. Environment variables

Copy `.env.example` to `.env` (already in `.gitignore`) and fill in values:
- `DATABASE_URL` — PostgreSQL URL (Supabase/Neon). Leave blank locally to use SQLite (`backend/modelpit.db`).
- `GROQ_API_KEY` — Required for live Day 3 AI decisions (`model-a` using `openai/gpt-oss-120b` on Groq; or set `MODELPIT_PRIMARY_MODEL=openai/gpt-oss-20b`).
- `CRON_SECRET` — Optional bearer token to protect `/api/cron/snapshot` in production.

### 2. Python backend

```powershell
.\VENV\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\VENV\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Useful scripts (from `backend/`):

```powershell
# Day 2: fetch & save one snapshot manually
..\VENV\Scripts\python.exe -m app.scripts.run_snapshot

# Day 3: run one AI decision 5 times by hand
..\VENV\Scripts\python.exe -m app.scripts.run_decision_check --times 5

# Run test suite
..\VENV\Scripts\python.exe -m pytest -v
```

### 3. Next.js frontend

```powershell
cd frontend
npm install
npm run dev
```

Open:
- `http://localhost:3000` — Day 1 home page + waitlist
- `http://localhost:3000/admin/snapshots` — Day 2 snapshot viewer
- `http://localhost:3000/admin/decisions` — Day 3 valid decisions + rejected/error log

## Day 1–3 Status

- **Day 1 (Setup & Home):** `.gitignore` protects `.env`, `.env.example` lists names only, home page has logo, "Can you beat the AI?", 4 contender slots, and waitlist connected to Python `POST /api/waitlist`.
- **Day 2 (Price Feed):** `snapshots` table, CoinGecko fetcher (`ETH`, `cbBTC`, `USDC`), `/api/cron/snapshot`, 4-hour `APScheduler` job, and `/admin/snapshots`.
- **Day 3 (First AI Decision):** Pydantic `Decision` schema (`buy|sell|hold`, allowlist, `0..25%`, `10..400` chars), structured prompt, official OpenAI SDK adapter, bad answers logged to `errors` and never executed, CLI runner, and `/admin/decisions`.
