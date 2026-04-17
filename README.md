# Lab 12 - Complete Production Agent

Project này là API production-ready cho Day 12, tập trung vào đúng các mục checklist:

- Config theo 12-factor
- API key authentication
- Rate limiting theo user bằng Redis
- Cost guard theo user bằng Redis
- Conversation history bằng Redis
- Health + readiness checks
- Graceful shutdown
- Docker multi-stage
- Stack local có `nginx + agent + redis`
- Có sẵn config cho Railway và Render

## Cấu trúc

```text
06-lab-complete/
|-- app/
|   |-- main.py
|   |-- config.py
|   |-- auth.py
|   |-- rate_limiter.py
|   |-- cost_guard.py
|   |-- storage.py
|   `-- redis_client.py
|-- nginx/
|   `-- nginx.conf
|-- Dockerfile
|-- docker-compose.yml
|-- railway.toml
|-- render.yaml
|-- .env.example
|-- requirements.txt
`-- check_production_ready.py
```

## Chạy local

```bash
cp .env.example .env
docker compose up -d --build
```

Service local:

```text
http://localhost:8000
```

Root `/` trả metadata JSON của service.

## Test nhanh

```bash
curl http://localhost:8000/
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

Test API:

```bash
curl -X POST http://localhost:8000/ask \
  -H "X-API-Key: dev-key-change-me-in-production" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":\"student-01\",\"question\":\"My name is Alice\"}"
```

```bash
curl -X POST http://localhost:8000/ask \
  -H "X-API-Key: dev-key-change-me-in-production" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":\"student-01\",\"question\":\"What is my name?\"}"
```

## Scale local qua nginx

```bash
docker compose up -d --build --scale agent=3
docker compose ps
docker compose logs -f nginx
docker compose logs -f agent
```

## Public demo URL tạm thời

```powershell
.\start_public_tunnel.ps1
```

## Deploy cloud

### Railway

```bash
railway login
railway init
railway variables set AGENT_API_KEY=your-secret-key
railway variables set JWT_SECRET=your-jwt-secret
railway variables set REDIS_URL=redis://...
railway up
railway domain
```

### Render

1. Push repo lên GitHub.
2. Vào Render Dashboard -> New -> Blueprint.
3. Chọn repo và để Render đọc `render.yaml` ở root repo.
4. Set secret nếu cần.
5. Deploy.

## Production readiness check

```bash
python check_production_ready.py
```
