# AI Starter

> Replace this line with one sentence on what the app does and who it is for.

Full-stack starter: **React (Vite) + FastAPI + SQLite**, with a small replaceable LLM layer
that has a free, clearly labelled **mock mode** and a real provider mode (Anthropic, OpenAI or Gemini).

**Live app:** _add URL_ · **Walkthrough video:** _add URL_

## Prerequisites
- Python 3.11+
- Node 20+

## Run locally
```bash
# 1. Backend
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env          # LLM_MODE=mock works with no key
uvicorn app.main:app --reload --port 8000

# 2. Frontend (second terminal)
cd frontend
npm install
npm run dev                      # http://localhost:5173  (/api is proxied to :8000)
```

## Tests
```bash
cd backend && python -m pytest -q
cd frontend && npm run build
```

## Environment variables
| Name | Default | Purpose |
|---|---|---|
| `LLM_MODE` | `mock` | `mock` = deterministic demo output labelled `[MOCK]`; `real` = call provider |
| `LLM_PROVIDER` | `anthropic` | `anthropic`, `openai` or `gemini` |
| `LLM_API_KEY` | — | Server-side only. Required when `LLM_MODE=real` |
| `LLM_MODEL` | provider default | Optional model override |
| `LLM_TIMEOUT_S` | `30` | Provider request timeout |
| `DB_PATH` | `data/app.db` | SQLite file. Use a persistent disk in production |
| `CORS_ORIGINS` | `http://localhost:5173` | Only needed if frontend is hosted separately |

## Deploy (single service, e.g. Render / Railway)
FastAPI serves the built frontend, so one service is enough and there is no CORS setup.
- **Build:** `pip install -r backend/requirements.txt && cd frontend && npm ci && npm run build`
- **Start:** `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Set env vars in the host dashboard. Attach a persistent disk and set `DB_PATH` to it,
  otherwise SQLite data is lost on every redeploy.
- After deploying: open the URL in a private window, upload a file, restart the service, check it is still there.

## API
| Method | Path | Notes |
|---|---|---|
| GET | `/api/health` | `{status, llm_mode}` |
| GET | `/api/notes` | list |
| POST | `/api/notes` | JSON `{title, content}` |
| POST | `/api/notes/upload` | multipart `.txt`, ≤ 1 MB, UTF-8, non-empty |
| GET | `/api/notes/{id}` | 404 if missing |
| DELETE | `/api/notes/{id}` | 204 / 404 |
| POST | `/api/notes/{id}/summarize` | `{mode, provider, result:{summary, key_points}}`; 502 on provider failure |
| POST | `/api/notes/{id}/ask` | JSON `{question}` (1–500 chars) → `{mode, provider, result:{answer, found}}`; `found=false` if the answer is not in the document; 404 / 422 / 502 |

## Known limitations
- No authentication; all data is shared.
- Fill in honestly before submitting.
