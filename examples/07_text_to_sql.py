"""第七课，独立查看候选 SQL。依赖 SQLGlot，默认离线，配置 qwen 时使用真实模型。"""
import asyncio
import httpx
from app.config import load_settings
from app.llm.client import ChatModel
from app.schemas import Plan
from app.text_to_sql.generator import generate


async def main():
    """仅生成和验证分析语句，不访问数据库。"""
    cfg = load_settings()
    async with httpx.AsyncClient(timeout=30) as client:
        model = ChatModel(cfg, client) if cfg.mode == "qwen" else None
        steps = []
        sql = await generate(Plan(action="top", country_code="IT"), "意大利网点最多的前五个城市", model, steps)
        print(steps, sql)


if __name__ == "__main__":
    asyncio.run(main())
