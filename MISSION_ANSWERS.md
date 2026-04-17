# Day 12 Lab - Mission Answers

## Part 1: Localhost vs Production

### Exercise 1.1: Các anti-pattern tìm thấy
1. Hardcode secret và config trong code thay vì đọc từ biến môi trường.
2. Chạy `debug=True` hoặc `reload=True` trong môi trường production.
3. Dùng `print()` để log thay vì structured logging.
4. Không có endpoint `/health` và `/ready`.
5. Log lộ thông tin nhạy cảm như secret hoặc API key.
6. Bind cố định host/port, không đọc `PORT` từ environment.
7. Không xử lý graceful shutdown khi nhận `SIGTERM`.
8. Giữ state trong RAM của process, gây mất dữ liệu khi restart hoặc scale nhiều instance.

### Exercise 1.2: Kết quả chạy bản cơ bản
- Bản develop/basic có thể chạy local để minh họa ý tưởng.
- Bản này không phù hợp để deploy thật vì thiếu health check, thiếu config chuẩn 12-factor và thiếu bảo mật.

### Exercise 1.3: Bảng so sánh develop và production

| Tiêu chí | Develop / Basic | Production / Advanced | Vì sao quan trọng |
|---------|------------------|-----------------------|-------------------|
| Config | Hardcode trong code | Đọc từ env vars qua `Settings` | Dễ đổi môi trường, không commit secrets |
| Logging | `print()` thường | JSON logging có metadata | Dễ parse, tìm kiếm, monitor |
| Health check | Không có | Có `/health` và `/ready` | Platform biết khi nào restart hoặc đưa traffic |
| Auth | Không hoặc rất yếu | API key auth ở middleware/dependency | Bảo vệ endpoint công khai |
| State | In-memory | Redis dùng chung | Scale nhiều instance mà vẫn giữ ngữ cảnh |
| Shutdown | Dừng đột ngột | Graceful shutdown có log và cleanup | Giảm mất request đang xử lý |
| Docker | Image lớn, ít tối ưu | Multi-stage, image nhỏ hơn | Build nhanh hơn, deploy gọn hơn |
| Networking | App expose trực tiếp | Nginx reverse proxy phía trước | Dễ load-balance và thêm header/proxy config |

## Part 2: Docker

### Exercise 2.1: Trả lời câu hỏi Dockerfile
1. Base image: `python:3.11-slim`.
2. Working directory: `/app`.
3. Copy `requirements.txt` trước để tận dụng cache layer, tránh cài lại dependency nếu code đổi nhưng requirements không đổi.
4. `CMD` có thể bị override khi chạy container, còn `ENTRYPOINT` thường cố định vai trò chính của image.

### Exercise 2.2: Kết quả build/run container
- App build được bằng Dockerfile multi-stage.
- Stack local chạy qua `docker compose`.
- Service chính nghe qua `nginx` ở `http://localhost:8000`.

### Exercise 2.3: So sánh kích thước image
- Develop: thường lớn hơn đáng kể do giữ tool build và cache.
- Production multi-stage: nhỏ hơn rõ rệt, mục tiêu dưới 500 MB.
- Kết luận: multi-stage giúp giảm image size và giảm bề mặt tấn công.

### Exercise 2.4: Sơ đồ kiến trúc

```text
Client -> Nginx (port 80 trong container, map ra localhost:8000)
       -> Agent FastAPI (port 8000 trong mạng Docker)
       -> Redis (port 6379)
```

## Part 3: Cloud Deployment

### Exercise 3.1: Public URL đang có
- URL public đã deploy: `https://ai-agent-production-u6zx.onrender.com`
- Platform: Render.
- Endpoint đã test:
  - `/`
  - `/health`
  - `/ready`
  - `POST /ask`

### Exercise 3.2: So sánh Railway và Render config

| Mục | `railway.toml` | `render.yaml` |
|-----|----------------|---------------|
| Kiểu cấu hình | Tập trung cho 1 service | Blueprint có thể khai báo cả web + key value |
| Build | Dùng Dockerfile | Dùng Docker runtime |
| Redis | Thường add service riêng trên dashboard | Có thể khai báo trực tiếp trong blueprint |
| Phù hợp miễn phí | Railway có free ở mức rất nhỏ theo credit | Render có web service free và key value free để demo |

### Exercise 3.3: Ghi chú về Cloud Run
- Cloud Run phù hợp khi muốn deploy container stateless theo chuẩn serverless.
- Cần đọc `PORT` từ env và không phụ thuộc filesystem local.
- Redis nên tách ra dịch vụ managed riêng.

## Part 4: API Security

### Exercise 4.1-4.3: Kết quả test
- Không gửi `X-API-Key` -> nhận `401 Unauthorized`.
- Gửi đúng `X-API-Key` -> nhận `200 OK`.
- Gửi vượt ngưỡng theo cùng `user_id` -> nhận `429 Too Many Requests`.

### Exercise 4.4: Cách làm cost guard
- Mỗi `user_id` có usage riêng trong Redis.
- App cộng dồn chi phí ước lượng theo tháng.
- Khi vượt `MONTHLY_BUDGET_USD`, API trả `402 Payment Required`.
- Cách làm này đơn giản nhưng đủ để minh họa guardrail cho production.

## Part 5: Scaling & Reliability

### Exercise 5.1: Health và readiness
- `/health` trả trạng thái sống của ứng dụng.
- `/ready` kiểm tra cả dependency quan trọng như Redis trước khi nhận traffic.

### Exercise 5.2: Graceful shutdown
- App xử lý tín hiệu dừng và ghi log shutdown.
- Mục tiêu là hoàn tất request đang chạy và đóng tài nguyên sạch hơn.

### Exercise 5.3: Stateless design
- Conversation history, rate limit và budget đều lưu ở Redis.
- Agent instance không giữ state hội thoại trong RAM lâu dài.

### Exercise 5.4: Load balancing
- Stack local đã nâng lên `nginx + agent + redis`.
- Có thể chạy nhiều instance agent bằng:

```bash
docker compose up -d --build --scale agent=3
```

- Nginx đứng trước để reverse proxy sang service `agent`.

### Exercise 5.5: Test stateless design
- Khi lịch sử chat nằm ở Redis, đổi instance phục vụ vẫn giữ được context theo `user_id`.
- Điều này cho phép scale ngang mà không làm mất conversation history.

## Part 6: Final Project Notes

- App cuối là một API service; route `/` trả metadata JSON và endpoint chính là `/ask`.
- Có các tính năng chính:
  - API key authentication
  - Rate limiting bằng Redis
  - Cost guard bằng Redis
  - Conversation history bằng Redis
  - `/health`, `/ready`
  - Graceful shutdown
  - Docker multi-stage
  - Stack local có `nginx` để scale/load-balance
- Public demo URL hiện tại là URL tạm thời; hướng deploy cloud miễn phí thật được mô tả ở `DEPLOYMENT.md`.
