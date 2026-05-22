# chatintel

Open source conversation intelligence platform. Upload customer chat logs, analyze sentiment and metrics, and run LLM-as-judge evaluations — all self-hosted.

## Features

- **Ingestion** — upload CSV, JSON, or JSONL conversation files
- **Conversations** — browse, search, and filter your data
- **Dashboard** — metrics over time with label breakdowns
- **Labels** — tag and categorise conversations
- **Evaluations** — LLM-as-judge scoring (helpfulness, tone, resolution, clarity)

## Quick start

```bash
cp .env.example .env
# Edit .env — set JWT_SECRET and at least one LLM API key
docker compose up
```

Open http://localhost:3000, create an account, and upload your first file.

## Data format

ChatIntel accepts any CSV or JSON file with conversation data. Minimum required fields:

| Field | Description |
|---|---|
| `conversation_id` | Unique ID for the conversation |
| `role` | Message sender: `user` or `assistant` |
| `content` | Message text |

Optional fields: `user_id`, `platform`, `status`, `sentiment`, `satisfaction_score`, `start_time`, `end_time`.

## Configuration

| Variable | Description |
|---|---|
| `JWT_SECRET` | Secret for signing auth tokens (required) |
| `DEFAULT_LLM_MODEL` | LiteLLM model string, e.g. `gpt-4o-mini` |
| `OPENAI_API_KEY` | OpenAI key for evaluations |
| `ANTHROPIC_API_KEY` | Anthropic key for evaluations |
| `GOOGLE_API_KEY` | Google key for evaluations |
| `STORAGE_BACKEND` | `local` (default) or `s3` |

## Development

```bash
# API
cd api && pip install -r requirements.txt
cp ../.env.example .env
alembic upgrade head
uvicorn chatintel.main:app --reload

# Web
cd web && npm install
npm run dev
```

## Architecture

```
web/     React + Vite + shadcn/ui
api/     FastAPI + SQLAlchemy + PostgreSQL
```

Background file processing runs via Celery workers. No cloud dependencies required.

## License

Apache 2.0
