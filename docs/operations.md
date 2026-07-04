# Operations Guide

## Health Checks

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Overall health (DB check) |
| `GET /health/live` | Kubernetes liveness probe |
| `GET /health/ready` | Readiness (DB connected) |

## Logging

Logs are JSON-formatted in production:

```json
{"request_id": "...", "method": "POST", "path": "/upload/", "status": 200, "duration_ms": 150.2}
```

View logs:
```bash
docker compose logs -f backend
```

## Monitoring

Key metrics to watch:
- Upload latency (expect < 5s for synchronous, async returns immediately)
- Extraction confidence scores
- Anomaly detection rate
- Reconciliation scores

## Troubleshooting

### Upload fails with 409
File was already uploaded (content hash match). Check `/documents/` to find the existing record.

### Job stays QUEUED
The background worker thread may not have started. Restart the backend container:
```bash
docker compose restart backend
```

### Database connection errors
Ensure PostgreSQL is healthy:
```bash
docker compose ps db
docker compose exec db pg_isready -U postgres
```

### Rate limiting triggered
Clients receive `429 Too Many Requests`. Adjust via env vars:
```
RATE_LIMIT_REQUESTS=200 RATE_LIMIT_WINDOW=60
```

## Security Notes

- Change `SECRET_KEY` before deploying to production
- Restrict `CORS_ORIGINS` to specific domains in production
- Use HTTPS in production (terminate TLS at nginx/load balancer)
- Rotate API keys and secrets periodically

## Data Retention

The audit log table grows unbounded. Set up a cron job to archive/clean records older than 90 days:
```sql
DELETE FROM audit_logs WHERE created_at < NOW() - INTERVAL '90 days';
```
