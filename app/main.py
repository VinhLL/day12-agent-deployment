"""
Production AI Agent — Kết hợp tất cả Day 12 concepts.
"""
import json
import logging
import re
import signal
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.auth import verify_api_key
from app.config import settings
from app.cost_guard import ensure_budget, estimate_cost, estimate_tokens, get_budget_status, record_usage
from app.rate_limiter import check_rate_limit
from app.redis_client import close_redis, ping_redis
from app.storage import append_message, get_history, history_size
from utils.mock_llm import ask as llm_ask

logging.basicConfig(level=logging.DEBUG if settings.debug else logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

START_TIME = time.time()
_is_ready = False
_shutdown_requested = False
_request_count = 0
_error_count = 0


def _json_log(level: str, **payload) -> None:
    getattr(logger, level)(json.dumps(payload, ensure_ascii=False))


def _find_name_from_history(history: list[dict]) -> str | None:
    patterns = [
        re.compile(r"\bmy name is ([A-Za-z][A-Za-z0-9_-]*)\b", re.IGNORECASE),
        re.compile(r"\bi am ([A-Za-z][A-Za-z0-9_-]*)\b", re.IGNORECASE),
        re.compile(r"\bi'm ([A-Za-z][A-Za-z0-9_-]*)\b", re.IGNORECASE),
        re.compile(r"\btôi tên là ([\wÀ-ỹ-]+)\b", re.IGNORECASE),
    ]
    for message in reversed(history):
        if message.get("role") != "user":
            continue
        content = message.get("content", "")
        for pattern in patterns:
            match = pattern.search(content)
            if match:
                return match.group(1)
    return None


def _answer_from_history(question: str, history: list[dict]) -> str | None:
    if not history:
        return None

    question_lower = question.lower().strip()
    previous_user_messages = [item["content"] for item in history if item.get("role") == "user"]
    previous_assistant_messages = [item["content"] for item in history if item.get("role") == "assistant"]

    if previous_user_messages and (
        "what did i just say" in question_lower or "tôi vừa nói gì" in question_lower
    ):
        return f'Bạn vừa nói: "{previous_user_messages[-1]}"'

    if "what is my name" in question_lower or "tôi tên gì" in question_lower:
        name = _find_name_from_history(history)
        if name:
            return f"Tên của bạn là {name}."
        return "Tôi chưa thấy bạn giới thiệu tên trong lịch sử hội thoại."

    if previous_assistant_messages and (
        "what did you just say" in question_lower or "bạn vừa nói gì" in question_lower
    ):
        return f'Tôi vừa trả lời: "{previous_assistant_messages[-1]}"'

    return None


def _generate_answer(question: str, history: list[dict]) -> str:
    contextual_answer = _answer_from_history(question, history)
    if contextual_answer:
        return contextual_answer
    return llm_ask(question)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _is_ready, _shutdown_requested
    _shutdown_requested = False
    _json_log(
        "info",
        event="startup",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        redis_url=settings.redis_url,
    )

    if not ping_redis():
        _json_log("error", event="startup_failed", reason="redis_unavailable")
        _is_ready = False
    else:
        _is_ready = True
        _json_log("info", event="ready")

    yield

    _is_ready = False
    _shutdown_requested = True
    close_redis()
    _json_log("info", event="shutdown")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins or ["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    global _request_count, _error_count
    start = time.time()
    _request_count += 1
    try:
        response: Response = await call_next(request)
    except Exception:
        _error_count += 1
        raise

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    duration_ms = round((time.time() - start) * 1000, 1)
    _json_log(
        "info",
        event="request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration_ms,
    )
    return response


class AskRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=128, description="Unique user identifier")
    question: str = Field(..., min_length=1, max_length=2000, description="Your question for the agent")


class AskResponse(BaseModel):
    user_id: str
    question: str
    answer: str
    model: str
    timestamp: str
    history_length: int
    rate_limit_remaining: int
    budget_remaining_usd: float


def _render_chat_page() -> str:
    demo_key = settings.agent_api_key if settings.environment != "production" else ""
    demo_hint = (
        f'<div class="meta">Demo API key: <code>{demo_key}</code></div>'
        if demo_key
        else '<div class="meta">Nhập API key được cấp cho môi trường này.</div>'
    )
    html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Production AI Agent</title>
  <style>
    :root {
      --bg: #f3efe7;
      --panel: rgba(255,255,255,0.88);
      --ink: #18212b;
      --muted: #5a6673;
      --accent: #0b6e4f;
      --accent-2: #f28f3b;
      --line: rgba(24,33,43,0.12);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", system-ui, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(242,143,59,0.24), transparent 28%),
        radial-gradient(circle at right, rgba(11,110,79,0.18), transparent 25%),
        linear-gradient(135deg, #f7f2ea 0%, #ecf4ef 100%);
      min-height: 100vh;
    }
    .wrap {
      max-width: 980px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }
    .hero {
      display: grid;
      gap: 18px;
      margin-bottom: 24px;
    }
    .hero h1 {
      margin: 0;
      font-size: clamp(2rem, 4vw, 3.5rem);
      line-height: 0.95;
      letter-spacing: -0.04em;
    }
    .hero p {
      margin: 0;
      max-width: 720px;
      color: var(--muted);
      font-size: 1rem;
    }
    .layout {
      display: grid;
      grid-template-columns: 320px 1fr;
      gap: 18px;
    }
    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 22px;
      backdrop-filter: blur(14px);
      box-shadow: 0 20px 60px rgba(24,33,43,0.08);
    }
    .controls {
      padding: 18px;
      display: grid;
      gap: 14px;
      align-self: start;
    }
    .label {
      display: grid;
      gap: 6px;
      color: var(--muted);
      font-size: 0.92rem;
    }
    .label span {
      font-weight: 600;
      color: var(--ink);
    }
    input, textarea, button {
      font: inherit;
    }
    input, textarea {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 12px 14px;
      background: rgba(255,255,255,0.9);
      color: var(--ink);
    }
    textarea {
      min-height: 104px;
      resize: vertical;
    }
    .chat {
      display: grid;
      grid-template-rows: 1fr auto;
      min-height: 70vh;
    }
    .messages {
      padding: 20px;
      display: grid;
      gap: 14px;
      align-content: start;
      overflow: auto;
      max-height: 70vh;
    }
    .msg {
      border-radius: 18px;
      padding: 14px 16px;
      border: 1px solid var(--line);
      max-width: 82%;
      white-space: pre-wrap;
    }
    .msg.user {
      margin-left: auto;
      background: rgba(11,110,79,0.10);
      border-color: rgba(11,110,79,0.22);
    }
    .msg.agent {
      background: rgba(255,255,255,0.95);
    }
    .meta {
      margin-top: 8px;
      color: var(--muted);
      font-size: 0.8rem;
    }
    .composer {
      padding: 18px;
      border-top: 1px solid var(--line);
      display: grid;
      gap: 12px;
    }
    .actions {
      display: flex;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    button {
      border: 0;
      border-radius: 999px;
      padding: 12px 18px;
      cursor: pointer;
      font-weight: 700;
    }
    .primary {
      background: var(--ink);
      color: white;
    }
    .secondary {
      background: rgba(242,143,59,0.16);
      color: #7d4c1b;
    }
    .status {
      color: var(--muted);
      font-size: 0.9rem;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      width: fit-content;
      padding: 8px 12px;
      border-radius: 999px;
      background: rgba(24,33,43,0.06);
      color: var(--muted);
      font-size: 0.85rem;
    }
    @media (max-width: 900px) {
      .layout {
        grid-template-columns: 1fr;
      }
      .chat {
        min-height: 60vh;
      }
      .messages {
        max-height: 56vh;
      }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <div class="pill">Simple Public Chat Demo · FastAPI + Redis</div>
      <h1>Production AI Agent</h1>
      <p>Trang này là frontend chat đơn giản cho API hiện tại. Nhập <code>user_id</code>, <code>X-API-Key</code> và gửi câu hỏi để kiểm tra luồng hội thoại, rate limit và history.</p>
    </section>

    <section class="layout">
      <aside class="panel controls">
        <label class="label">
          <span>User ID</span>
          <input id="userId" value="student-01" />
        </label>
        <label class="label">
          <span>API Key</span>
          <input id="apiKey" type="password" placeholder="Nhập X-API-Key" value="__DEMO_KEY__" />
        </label>
        __DEMO_HINT__
        <div class="status" id="appStatus">Chưa kiểm tra trạng thái service.</div>
        <button class="secondary" id="checkBtn" type="button">Kiểm tra health / ready</button>
      </aside>

      <main class="panel chat">
        <div class="messages" id="messages">
          <div class="msg agent">
            Chào bạn. Tôi là giao diện chat đơn giản cho bài final project.
            <div class="meta">Gợi ý: hỏi "My name is Alice", sau đó hỏi tiếp "What is my name?"</div>
          </div>
        </div>
        <form class="composer" id="chatForm">
          <label class="label">
            <span>Câu hỏi</span>
            <textarea id="question" placeholder="Nhập câu hỏi của bạn..." required></textarea>
          </label>
          <div class="actions">
            <div class="status" id="sendStatus">Sẵn sàng.</div>
            <button class="primary" type="submit">Gửi câu hỏi</button>
          </div>
        </form>
      </main>
    </section>
  </div>

  <script>
    const messages = document.getElementById("messages");
    const chatForm = document.getElementById("chatForm");
    const questionInput = document.getElementById("question");
    const userIdInput = document.getElementById("userId");
    const apiKeyInput = document.getElementById("apiKey");
    const sendStatus = document.getElementById("sendStatus");
    const appStatus = document.getElementById("appStatus");
    const checkBtn = document.getElementById("checkBtn");

    function addMessage(role, text, meta = "") {
      const item = document.createElement("div");
      item.className = `msg ${role}`;
      item.textContent = text;
      if (meta) {
        const metaEl = document.createElement("div");
        metaEl.className = "meta";
        metaEl.textContent = meta;
        item.appendChild(metaEl);
      }
      messages.appendChild(item);
      messages.scrollTop = messages.scrollHeight;
    }

    async function checkStatus() {
      appStatus.textContent = "Đang kiểm tra service...";
      try {
        const [health, ready] = await Promise.all([
          fetch("/health").then(r => r.json()),
          fetch("/ready").then(async r => ({ ok: r.ok, body: await r.json().catch(() => ({})) })),
        ]);
        appStatus.textContent = `health=${health.status}, ready=${ready.ok ? "true" : "false"}, redis=${health.redis_connected}`;
      } catch (error) {
        appStatus.textContent = `Không kiểm tra được service: ${error.message}`;
      }
    }

    chatForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const userId = userIdInput.value.trim();
      const apiKey = apiKeyInput.value.trim();
      const question = questionInput.value.trim();

      if (!userId || !apiKey || !question) {
        sendStatus.textContent = "Cần nhập đủ user_id, API key và câu hỏi.";
        return;
      }

      addMessage("user", question, `user_id=${userId}`);
      questionInput.value = "";
      sendStatus.textContent = "Đang gửi...";

      try {
        const response = await fetch("/ask", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-API-Key": apiKey
          },
          body: JSON.stringify({ user_id: userId, question })
        });

        const payload = await response.json();
        if (!response.ok) {
          addMessage("agent", `Lỗi ${response.status}: ${JSON.stringify(payload)}`);
          sendStatus.textContent = "Request thất bại.";
          return;
        }

        addMessage(
          "agent",
          payload.answer,
          `history=${payload.history_length}, remaining=${payload.rate_limit_remaining}, budget_remaining=$${payload.budget_remaining_usd}`
        );
        sendStatus.textContent = "Đã nhận phản hồi.";
      } catch (error) {
        addMessage("agent", `Không gọi được API: ${error.message}`);
        sendStatus.textContent = "Lỗi mạng hoặc backend.";
      }
    });

    checkBtn.addEventListener("click", checkStatus);
    checkStatus();
  </script>
</body>
</html>"""
    return html.replace("__DEMO_KEY__", demo_key).replace("__DEMO_HINT__", demo_hint)


@app.get("/", tags=["Info"])
def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "endpoints": {
            "ask": "POST /ask (requires X-API-Key)",
            "health": "GET /health",
            "ready": "GET /ready",
            "metrics": "GET /metrics?user_id=... (requires X-API-Key)",
            "docs": "GET /docs (non-production only)",
        },
    }


@app.get("/api/info", tags=["Info"])
def api_info():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "endpoints": {
            "ask": "POST /ask (requires X-API-Key)",
            "health": "GET /health",
            "ready": "GET /ready",
        },
    }


@app.post("/ask", response_model=AskResponse, tags=["Agent"])
async def ask_agent(
    body: AskRequest,
    request: Request,
    _key: str = Depends(verify_api_key),
):
    if _shutdown_requested:
        raise HTTPException(status_code=503, detail="Service is shutting down")

    if not _is_ready or not ping_redis():
        raise HTTPException(status_code=503, detail="Redis is not ready")

    rate_info = check_rate_limit(body.user_id)
    history = get_history(body.user_id)

    input_tokens = estimate_tokens(body.question)
    estimated_output_tokens = max(32, input_tokens * 2)
    estimated_total_cost = estimate_cost(input_tokens, estimated_output_tokens)
    ensure_budget(body.user_id, estimated_total_cost)

    _json_log(
        "info",
        event="agent_call",
        user_id=body.user_id,
        question_length=len(body.question),
        history_length=len(history),
        client=str(request.client.host) if request.client else "unknown",
    )

    answer = _generate_answer(body.question, history)
    output_tokens = estimate_tokens(answer)

    append_message(body.user_id, "user", body.question)
    append_message(body.user_id, "assistant", answer)
    budget = record_usage(body.user_id, input_tokens, output_tokens)

    return AskResponse(
        user_id=body.user_id,
        question=body.question,
        answer=answer,
        model=settings.llm_model,
        timestamp=datetime.now(timezone.utc).isoformat(),
        history_length=history_size(body.user_id),
        rate_limit_remaining=rate_info["remaining"],
        budget_remaining_usd=budget["remaining_usd"],
    )


@app.get("/health", tags=["Operations"])
def health():
    return {
        "status": "ok",
        "version": settings.app_version,
        "environment": settings.environment,
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "total_requests": _request_count,
        "redis_connected": ping_redis(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/ready", tags=["Operations"])
def ready():
    if not _is_ready or _shutdown_requested:
        raise HTTPException(status_code=503, detail="Service not ready")
    if not ping_redis():
        raise HTTPException(status_code=503, detail="Redis not available")
    return {"ready": True}


@app.get("/metrics", tags=["Operations"])
def metrics(user_id: str, _key: str = Depends(verify_api_key)):
    budget = get_budget_status(user_id)
    return {
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "total_requests": _request_count,
        "error_count": _error_count,
        "rate_limit_per_minute": settings.rate_limit_per_minute,
        "monthly_budget_usd": settings.monthly_budget_usd,
        "budget_used_usd": budget["used_usd"],
        "budget_remaining_usd": budget["remaining_usd"],
        "history_length": history_size(user_id),
        "redis_connected": ping_redis(),
    }


def _handle_signal(signum, _frame):
    global _is_ready, _shutdown_requested
    _shutdown_requested = True
    _is_ready = False
    _json_log("info", event="signal", signum=signum)


signal.signal(signal.SIGTERM, _handle_signal)
signal.signal(signal.SIGINT, _handle_signal)


if __name__ == "__main__":
    _json_log("info", event="boot", app=settings.app_name, host=settings.host, port=settings.port)
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        timeout_graceful_shutdown=30,
    )
