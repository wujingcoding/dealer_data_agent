"""使用 TestClient 和 MockTransport 回归 V1，供 pytest 调用。"""
import asyncio
import json

import httpx
from fastapi.testclient import TestClient

from app.llm.client import qwen_planner
from app.config import Settings
from app.main import create_app
from app.schemas import QueryPatch


def ask(client, message, session_id=None):
    """通过真实聊天接口发送测试消息。"""
    response = client.post("/api/chat", json={"message": message, "session_id": session_id})
    assert response.status_code == 200, response.text
    return response.json()


def test_follow_up_reuses_query_and_drops_stale_city_when_country_changes():
    """跨国时不保留旧城市。"""
    with TestClient(create_app(Settings())) as client:
        assert "经销商数据助手" in client.get("/").text
        first = ask(client, "查询德国比亚迪的进销商数量")
        berlin = ask(client, "只看柏林呢？", first["session_id"])
        france = ask(client, "那法国呢？", first["session_id"])
        details = ask(client, "只看巴黎，列出地址。", first["session_id"])
        assert (first["count"], berlin["count"], france["count"]) == (2, 1, 1)
        assert france["plan"]["city"] is None
        assert details["plan"]["action"] == "list"
        assert details["table"]["rows"][0][:2] == ["BYD", "巴黎"]


def test_clarification_retains_partial_query_and_sessions_are_isolated():
    """澄清后可继续查询，其他会话不共享条件。"""
    with TestClient(create_app(Settings())) as client:
        initial = ask(client, "比亚迪有哪些经销商？")
        assert initial["status"] == "clarification"
        assert ask(client, "德国", initial["session_id"])["count"] == 2
        assert ask(client, "它的销量是多少？", initial["session_id"])["status"] == "unsupported"
        assert ask(client, "那法国呢？")["status"] == "clarification"


def test_qwen_tool_reply_parses_patch_and_sends_only_context():
    """确认模型收到的只有问题和历史条件。"""
    def gateway(request):
        """模拟工具调用响应并核对请求。"""
        payload = json.loads(request.content)
        assert request.url.path == "/chat/completions"
        assert payload["tools"][0]["function"]["name"] == "submit_query_plan"
        assert json.loads(payload["messages"][1]["content"]) == {
            "question": "那法国呢？", "previous_query": {"action": "count", "country_code": "DE"},
        }
        return httpx.Response(200, json={"choices": [{"message": {"tool_calls": [
            {"function": {"name": "submit_query_plan", "arguments": json.dumps({
                "intent": "refine", "changes": {"country_code": "FR"},
            })}},
        ]}}]})

    async def run():
        """在隔离的客户端内执行规划器。"""
        async with httpx.AsyncClient(transport=httpx.MockTransport(gateway)) as client:
            settings = Settings(mode="qwen", api_url="https://gateway.invalid", api_key="test-key")
            decision = await qwen_planner(settings, client)(
                "那法国呢？", QueryPatch(action="count", country_code="DE")
            )
            assert decision.changes.model_dump(exclude_unset=True) == {"country_code": "FR"}

    asyncio.run(run())

