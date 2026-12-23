"""第十课，从文档到答复。依赖 Qdrant 和可选聊天模型，独立运行。"""
import asyncio
import httpx
from app.config import load_settings
from app.llm.client import ChatModel
from app.rag.retriever import Retriever
from app.tools.knowledge_query import explain


async def main():
    """打印基于检索片段的回答与引用，离线时只摘取原文。"""
    cfg = load_settings()
    index = Retriever(cfg)
    async with httpx.AsyncClient(timeout=30) as client:
        model = ChatModel(cfg, client) if cfg.mode == "qwen" else None
        answer, sources = await explain(index, "同一家门店销售和售后是否重复计算？", model)
        print(answer, [s.chunk_id for s in sources])
    index.client.close()


if __name__ == "__main__":
    asyncio.run(main())
