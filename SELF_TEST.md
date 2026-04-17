# Self Test Guide

## 1. Chạy stack local

```powershell
cd D:\Work\day12_ha-tang-cloud_va_deployment\06-lab-complete
Copy-Item .env.example .env
docker compose up -d --build --scale agent=3
docker compose ps
```

## 2. Health check

```powershell
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

## 3. Authentication required

```powershell
python -c "import urllib.request, urllib.error, json; data=json.dumps({'user_id':'test','question':'Hello'}).encode(); req=urllib.request.Request('http://localhost:8000/ask', data=data, headers={'Content-Type':'application/json'}, method='POST'); \
try: urllib.request.urlopen(req); print(200) \
except urllib.error.HTTPError as e: print(e.code)"
```

Kỳ vọng: `401`

## 4. With API key works

```powershell
python -c "import urllib.request, json; data=json.dumps({'user_id':'test','question':'My name is Alice'}).encode(); req=urllib.request.Request('http://localhost:8000/ask', data=data, headers={'Content-Type':'application/json','X-API-Key':'dev-key-change-me-in-production'}, method='POST'); print(urllib.request.urlopen(req).read().decode())"
```

```powershell
python -c "import urllib.request, json; data=json.dumps({'user_id':'test','question':'What is my name?'}).encode(); req=urllib.request.Request('http://localhost:8000/ask', data=data, headers={'Content-Type':'application/json','X-API-Key':'dev-key-change-me-in-production'}, method='POST'); print(urllib.request.urlopen(req).read().decode())"
```

## 5. Rate limiting

```powershell
python -c "import urllib.request, urllib.error, json; codes=[]; \
import time; \
for i in range(11): \
 data=json.dumps({'user_id':'rate-test','question':f'test {i}'}).encode(); \
 req=urllib.request.Request('http://localhost:8000/ask', data=data, headers={'Content-Type':'application/json','X-API-Key':'dev-key-change-me-in-production'}, method='POST'); \
 try: codes.append(urllib.request.urlopen(req).status) \
 except urllib.error.HTTPError as e: codes.append(e.code); \
print(codes)"
```

Kỳ vọng: phần tử cuối là `429`

## 6. Production readiness script

```powershell
python check_production_ready.py
```

## 7. Ảnh cần chụp

Lưu trong thư mục `screenshots/`:

- `dashboard.png`
- `running.png`
- `test.png`
- `rate-limit.png`
