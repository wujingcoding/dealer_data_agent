"""通过 TestClient 检验混合查询及知识追问，供 pytest 运行。"""
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_hybrid_memory():
    """知识问答不能抹掉上轮条件，混合回答应附引用。"""
    with TestClient(create_app(Settings())) as client:
        first = client.post("/api/chat", json={"message": "德国比亚迪多少家？统计口径是什么？"}).json()
        assert first["route"] == "hybrid" and first["count"] == 2 and first["sources"]
        context = {"session_id": first["session_id"]}
        info = client.post("/api/chat", json={**context, "message": "未覆盖和零有什么区别？"}).json()
        assert info["route"] == "knowledge"
        last = client.post("/api/chat", json={**context, "message": "那法国呢？"}).json()
        assert last["count"] == 1 and last["plan"]["brands"] == ["BYD"]
