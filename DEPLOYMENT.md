# Deployment Information

## Public URL hiện tại

`https://52b46e54957753.lhr.life`

## Platform hiện tại

Public SSH tunnel qua `localhost.run`, forward vào stack local của project.

Lưu ý:
- URL này là public thật.
- URL chỉ hoạt động khi stack local còn chạy và process tunnel còn sống.
- Đây là URL demo, không phải cloud deployment bền.

## API Endpoints

- `GET /`
- `GET /health`
- `GET /ready`
- `POST /ask`
- `GET /metrics`

## Test Commands

### Health Check

```bash
curl https://52b46e54957753.lhr.life/health
```

### Ready Check

```bash
curl https://52b46e54957753.lhr.life/ready
```

### API Test

```bash
curl -X POST https://52b46e54957753.lhr.life/ask \
  -H "X-API-Key: dev-key-change-me-in-production" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"public-demo","question":"My name is Alice"}'
```

```bash
curl -X POST https://52b46e54957753.lhr.life/ask \
  -H "X-API-Key: dev-key-change-me-in-production" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"public-demo","question":"What is my name?"}'
```

## Hướng deploy cloud miễn phí thật

Khuyến nghị ưu tiên:

1. Render Free Web Service cho app.
2. Render Free Key Value hoặc Upstash Free Redis cho Redis.

### Các bước deploy Render

1. Push repo lên GitHub.
2. Vào Render Dashboard -> `New` -> `Blueprint`.
3. Chọn repo và để Render đọc `render.yaml` ở root repo.
4. Cho Render tạo:
   - 1 web service Docker
   - 1 key value free
5. Xác nhận các biến môi trường:
   - `ENVIRONMENT=production`
   - `AGENT_API_KEY`
   - `JWT_SECRET`
   - `RATE_LIMIT_PER_MINUTE=10`
   - `MONTHLY_BUDGET_USD=10.0`
6. Deploy xong thì test:
   - `/health`
   - `/ready`
   - `POST /ask`
