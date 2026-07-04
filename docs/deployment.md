# Deployment Guide

## Docker Compose (Development)

```bash
docker compose up --build
```

- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Frontend: http://localhost:3000

## Docker Compose (Production)

```bash
ENVIRONMENT=production \
  SECRET_KEY=$(openssl rand -hex 32) \
  CORS_ORIGINS=https://app.example.com \
  docker compose --profile production up --build -d
```

- Nginx reverse proxy on port 80
- Backend behind `/api/` prefix
- Frontend serves on `/`

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | No | `postgresql://postgres:password@localhost:5432/compliance_os` | Database connection |
| `SECRET_KEY` | **Yes (prod)** | `change-me-in-production` | JWT signing key |
| `OPENAI_API_KEY` | No | — | OpenAI key for LLM extraction |
| `OUR_GSTIN` | No | `27AAAAA0000A1Z5` | Entity GSTIN for classification |
| `ENVIRONMENT` | No | `development` | Enables production safeguards |
| `CORS_ORIGINS` | No | `*` | Comma-separated allowed origins |
| `LOG_LEVEL` | No | `INFO` | Python log level |
| `RATE_LIMIT_ENABLED` | No | `false` | Enable rate limiting |
| `RATE_LIMIT_REQUESTS` | No | `100` | Max requests per window |
| `RATE_LIMIT_WINDOW` | No | `60` | Window in seconds |

## Database Migrations

```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Backup and Restore

```bash
# Backup
docker compose exec db pg_dump -U postgres compliance_os > backup_$(date +%Y%m%d).sql

# Restore
cat backup.sql | docker compose exec -T db psql -U postgres compliance_os
```
