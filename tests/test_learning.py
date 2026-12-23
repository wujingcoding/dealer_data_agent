"""用 TestClient 与模拟 HTTP 响应检查完整学习路径，供 pytest 运行，不调用真实模型。"""
import json

import httpx
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_follow_up_comparison():
    """比较第二个品牌后仍能按城市展示，未知品牌不能被当成全市场。"""
    with TestClient(create_app(Settings())) as client:
        session = None
        for message in ["德国比亚迪有多少家？", "那法国呢？", "和名爵比较一下。", "按照城市分布展示。"]:
            result = client.post("/api/chat", json={"message": message, "session_id": session}).json()
            session = result["session_id"]
        assert result["table"]["columns"] == ["城市", "BYD", "MG"]
        unknown = client.post("/api/chat", json={"message": "德国某某品牌多少家？"}).json()
        assert unknown["status"] == "clarification"


def test_qwen_json_hybrid(monkeypatch):
    """模拟文本 JSON 规划和证据总结，验证在线分支完整运行。"""
    calls = []

    async def gateway(self, url, *, json, headers):
        """第一轮规划，第二轮生成说明，两轮都不发送网点地址。"""
        calls.append(json)
        assert "演示地址" not in str(json)
        plan = '{"intent":"new","changes":{"country_code":"DE","brands":["BYD"],"action":"count"},"knowledge":true}'
        content = plan if len(calls) == 1 else "同一物理网点去重。"
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(httpx.AsyncClient, "post", gateway)
    cfg = Settings(mode="qwen", api_url="https://demo.invalid", api_key="fake", plan_format="json")
    with TestClient(create_app(cfg)) as client:
        answer = client.post("/api/chat", json={"message": "德国比亚迪多少家？如何去重？"}).json()
    assert answer["count"] == 2 and "同一物理网点去重" in answer["answer"]
    assert answer["sources"] and len(calls) == 2
    assert json.loads(calls[1]["messages"][1]["content"])["evidence"]


def test_disabled_learning():
    """关闭学习面板时不返回 SQL 和计划。"""
    with TestClient(create_app(Settings(learning=False))) as client:
        data = client.post("/api/chat", json={"message": "德国比亚迪多少家"}).json()
        assert data["count"] == 2
        assert not data["steps"] and data["plan"] is None and data["sql"] is None
