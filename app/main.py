"""FastAPI 入口。依赖会话、模型、数据仓库和 LangGraph，由 Uvicorn 或 TestClient 调用。"""
from contextlib import asynccontextmanager
from time import perf_counter

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agent.demo_planner import demo_planner
from app.agent.graph import build_agent
from app.config import ROOT, load_settings
from app.database.connection import open_repository
from app.llm.client import ChatModel, InvalidModelReply, qwen_planner
from app.memory import Sessions
from app.rag.retriever import Retriever
from app.schemas import ChatRequest, ChatResponse


def home():
    """返回前端入口，其余静态文件由 /static 提供。"""
    return FileResponse(ROOT / "app/static/index.html")


def status(request: Request):
    """展示学习模式和样本版本，不公开凭据。"""
    cfg = request.app.state.config
    repo = request.app.state.repo
    return dict(mode=cfg.mode, source=cfg.source, embedding=cfg.embedding,
                model=cfg.model if cfg.mode == "qwen" else "离线规则",
                dataset="synthetic" if repo.synthetic else "external", version=repo.version,
                as_of=repo.as_of, learning=cfg.learning)


async def chat(body: ChatRequest, request: Request):
    """把上一轮的条件传给图，只在节点显式提供新上下文时更新记忆。"""
    started = perf_counter()
    app = request.app.state
    with app.sessions.acquire(body.session_id) as key:
        inputs = {"message": body.message, "previous": app.sessions.queries[key]}
        try:
            state = await app.graph.ainvoke(inputs)
        except httpx.TimeoutException:
            raise HTTPException(504, "模型请求超时，请稍后再试。") from None
        except (httpx.HTTPError, InvalidModelReply):
            raise HTTPException(502, "模型请求失败，请检查网关和响应格式。") from None
        if "next_context" in state:
            app.sessions.queries[key] = state["next_context"]
        result = state["reply"].model_dump()
        result.update(route=state["route"], elapsed_ms=round((perf_counter() - started) * 1000))
        if app.config.learning:
            result.update(steps=state["steps"] + ["返回答复"])
        else:
            result.update(sql=None, plan=None)
        return ChatResponse(session_id=key, **result)


def create_app(settings=None, planner=None, repository=None):
    """正式运行持久化向量索引，显式传入设置时采用隔离的内存索引。"""
    @asynccontextmanager
    async def lifespan(app):
        """一次性初始化资源，在进程退出时释放。"""
        cfg = settings or load_settings()
        repo = repository or open_repository(cfg)
        retriever = Retriever(cfg, persistent=settings is None)
        async with httpx.AsyncClient(timeout=30) as client:
            model = ChatModel(cfg, client) if cfg.mode == "qwen" else None
            chosen = planner or (qwen_planner(cfg, client) if model else demo_planner)
            app.state.graph = build_agent(repo, chosen, model, retriever)
            app.state.config, app.state.repo = cfg, repo
            app.state.sessions = Sessions()
            try:
                yield
            finally:
                retriever.client.close()
                if hasattr(repo, "engine"):
                    repo.engine.dispose()

    app = FastAPI(title="经销商数据助手 V4", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=ROOT / "app/static"))
    app.get("/")(home)
    app.get("/api/status")(status)
    app.post("/api/chat", response_model=ChatResponse)(chat)
    return app


app = create_app()

