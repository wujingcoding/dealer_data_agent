"""第三课，模拟网关工具调用。使用 HTTPX、V1 JSON 查询和真实解析器，独立运行。"""
import asyncio
import json

import httpx

from app.config import Settings
from app.database.connection import open_repository
from app.llm.client import qwen_planner
from app.schemas import Plan
from app.tools.dealer_query import execute_query


def mock(request):
    """查看模型收到的工具名并返回工具参数。"""
    name = json.loads(request.content)["tools"][0]["function"]["name"]
    print("工具", name)
    args = {"intent": "new", "changes": {"action": "count", "country_code": "DE", "brands": ["BYD"]}}
    call = {"function": {"name": name, "arguments": json.dumps(args)}}
    return httpx.Response(200, json={"choices": [{"message": {"tool_calls": [call]}}]})


async def main():
    """解析工具参数后由 Python 执行本地查询。"""
    cfg = Settings(api_url="https://demo.invalid")
    async with httpx.AsyncClient(transport=httpx.MockTransport(mock)) as client:
        decision = await qwen_planner(cfg, client)("德国比亚迪有多少家？", None)
    plan = Plan.model_validate(decision.changes.model_dump())
    print(plan)
    print(execute_query(open_repository(cfg), plan).answer)


if __name__ == "__main__":
    asyncio.run(main())
