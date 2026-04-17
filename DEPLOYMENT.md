# Deployment Information

## Public URL

`https://ai-agent-production-u6zx.onrender.com`

## Platform

Render

## Public Service Summary

- Root: trả metadata JSON
- `GET /health`
- `GET /ready`
- `POST /ask`

## Test Commands

### Health Check

```bash
curl https://ai-agent-production-u6zx.onrender.com/health
```

Kỳ vọng:

```json
{"status":"ok"}
```

### Authentication Required

```bash
curl -X POST https://ai-agent-production-u6zx.onrender.com/ask \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","question":"Hello"}'
```

Kỳ vọng: `401`

### API Test

```bash
curl -X POST https://ai-agent-production-u6zx.onrender.com/ask \
  -H "X-API-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"public-demo","question":"My name is Alice"}'
```

```bash
curl -X POST https://ai-agent-production-u6zx.onrender.com/ask \
  -H "X-API-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"public-demo","question":"What is my name?"}'
```

## Environment Variables Set

- `PORT`
- `REDIS_URL`
- `AGENT_API_KEY`
- `JWT_SECRET`
- `RATE_LIMIT_PER_MINUTE`
- `MONTHLY_BUDGET_USD`

## Screenshots

- [Deployment dashboard](screenshots/dashboard.png)
- [Service running](screenshots/running.png)
- [Test results](screenshots/test.png)
- [Rate limit test](screenshots/rate-limit.png)
