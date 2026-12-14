# Architecture

```
Browser (React) ──fetch /api──▶ FastAPI ──▶ SQLite (DB_PATH)
                                   │
                                   └──▶ llm.py ──▶ mock | Anthropic / OpenAI / Gemini
```

## Choices and why
- FastAPI + SQLite: smallest stack that gives real persistence and typed validation.
- One service serves API + built frontend: one deploy, no CORS.
- LLM behind one module with mock mode: reviewers can test free; provider is swappable.
- All model output validated with pydantic; document text treated as data, not instructions.

## Excluded on purpose
- ...

## What production would need
- Auth + per-user data isolation, Postgres/managed DB, migrations, rate limiting, observability.
