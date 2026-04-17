# Day 12 Lab Submission

Repository này là bài nộp Day 12, gồm đầy đủ phần trả lời bài tập và project final production-ready.

## Deliverables chính

- [MISSION_ANSWERS.md](MISSION_ANSWERS.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [SELF_TEST.md](SELF_TEST.md)
- [screenshots/](screenshots)
- [06-lab-complete/](06-lab-complete)

## Final Project

Project final nằm trong [06-lab-complete](06-lab-complete) và bao gồm:

- FastAPI production-ready agent
- API key authentication
- Rate limiting bằng Redis
- Cost guard bằng Redis
- Conversation history bằng Redis
- `/health` và `/ready`
- Graceful shutdown
- Docker multi-stage
- Stack `nginx + agent + redis`
- Config deploy cho Render và Railway

## Chạy local

```powershell
cd 06-lab-complete
Copy-Item .env.example .env
docker compose up -d --build --scale agent=3
```

Kiểm tra:

```powershell
curl http://localhost:8000/health
curl http://localhost:8000/ready
python check_production_ready.py
```

## Public Deployment

- Platform: Render
- URL: `https://ai-agent-production-u6zx.onrender.com`

Chi tiết test và environment nằm trong [DEPLOYMENT.md](DEPLOYMENT.md).

## Screenshots cần có

Lưu trong thư mục [screenshots](screenshots):

- `dashboard.png`
- `running.png`
- `test.png`

Ảnh `rate-limit.png` là khuyến nghị thêm để chứng minh `429`.
