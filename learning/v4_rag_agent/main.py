"""V4 的启动文件。FastAPI 接收提问，Sessions 保管历史条件，DealerAgent 负责回答。"""
from contextlib import asynccontextmanager
from time import perf_counter

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

from agent import DealerAgent
from memory import Sessions
from planner.config import ROOT, load_settings
from planner.model import ChatModel, InvalidModelReply
from schemas import ChatRequest, ChatResponse
from store import Store
from rag.retriever import Retriever


@asynccontextmanager
async def lifespan(app):
    """启动时准备资源，关闭时释放数据库和 HTTP 连接。"""
    config = load_settings()
    store = Store()
    retriever = Retriever(config, persistent=True)
    async with httpx.AsyncClient(timeout=30) as client:
        model = ChatModel(config, client) if config.mode == "qwen" else None
        app.state.agent = DealerAgent(store, model, retriever)
        app.state.sessions = Sessions()
        app.state.mode = config.mode
        app.state.embedding = config.embedding
        try:
            yield
        finally:
            store.engine.dispose()
            retriever.client.close()


app = FastAPI(title="经销商数据助手 · V4", lifespan=lifespan)


@app.get("/")
def home():
    """浏览器打开首页时返回本版本的教学页面。"""
    return FileResponse(ROOT / "web/index.html")


@app.get("/api/status")
def status(request: Request):
    """只返回可公开的学习状态。"""
    state = request.app.state
    return {"version": "V4", "mode": state.mode, "source": "MySQL", "embedding": state.embedding}


@app.post("/api/chat")
async def chat(body: ChatRequest, request: Request) -> ChatResponse:
    """第一处断点。取上轮条件，执行图，保存结果，再返回本次状态变化。"""
    started = perf_counter()
    sessions = request.app.state.sessions
    agent = request.app.state.agent
    with sessions.acquire(body.session_id) as key:
        previous = sessions.queries[key]
        inputs = {"message": body.message, "previous": previous}
        try:
            state = await agent.graph.ainvoke(inputs)
        except (httpx.HTTPError, InvalidModelReply):
            raise HTTPException(502, "模型调用失败，请检查本版本 .env 的网关和返回格式。") from None

        remembered = state.get("remembered", previous)
        sessions.queries[key] = remembered
        result = state["reply"].model_dump()
        result.update(
            session_id=key, steps=state["steps"],
            previous=previous.model_dump(exclude_none=True) if previous else None,
            decision=state["decision"].model_dump(exclude_unset=True),
            remembered=remembered.model_dump(exclude_none=True) if remembered else None,
            elapsed_ms=round((perf_counter() - started) * 1000),
        )
        return ChatResponse(**result)


if __name__ == "__main__":
    from lab.__main__ import ensure_ready

    ensure_ready()
    uvicorn.run(app, host="127.0.0.1", port=8114)
