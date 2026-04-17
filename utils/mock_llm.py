"""
Mock LLM dùng cho 06-lab-complete.
Không cần API key thật. Trả lời giả lập để focus vào deployment.
"""
import random
import time


MOCK_RESPONSES = {
    "default": [
        "Đây là câu trả lời từ AI agent mock. Trong production, đây sẽ là response từ model thật.",
        "Agent đang hoạt động tốt. Bạn có thể tiếp tục đặt câu hỏi.",
        "Tôi là AI agent đã được cấu hình để chạy local hoặc deploy lên cloud.",
    ],
    "docker": [
        "Docker giúp đóng gói app và dependencies để chạy nhất quán ở nhiều môi trường.",
    ],
    "deploy": [
        "Deployment là quá trình đưa ứng dụng từ máy phát triển lên môi trường public hoặc production.",
    ],
    "health": [
        "Agent đang hoạt động bình thường. All systems operational.",
    ],
}


def ask(question: str, delay: float = 0.1) -> str:
    time.sleep(delay + random.uniform(0, 0.05))
    question_lower = question.lower()
    for keyword, responses in MOCK_RESPONSES.items():
        if keyword in question_lower:
            return random.choice(responses)
    return random.choice(MOCK_RESPONSES["default"])


def ask_stream(question: str):
    response = ask(question)
    for word in response.split():
        time.sleep(0.05)
        yield word + " "
