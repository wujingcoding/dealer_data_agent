"""第一课，观察 HTTP 消息。依赖 HTTPX 与项目模型适配器，执行 python -m examples.01_call_llm。"""
import asyncio
import json

import httpx
from app.config import load_settings
from app.llm.client import ChatModel


def mock(request):
    """离线打印请求体，不打印认证头。"""
    print(json.loads(request.content))
    return httpx.Response(200, json={"choices": [{"message": {"content": "模拟答复：你好！"}}]})


async def main():
    """仅在明确配置 qwen 时发送真实请求。"""
    cfg = load_settings()
    transport = None
    if cfg.mode == "demo":
        transport = httpx.MockTransport(mock)
        cfg = cfg.model_copy(update={"api_url": "https://demo.invalid"})
    async with httpx.AsyncClient(transport=transport) as client:
        model = ChatModel(cfg, client)
        print(await model.ask("请用一句话回答。", {"question": "你好"}))


if __name__ == "__main__":
    asyncio.run(main())
