"""独立自测。用 FastAPI TestClient 发起真实的本地请求，固定使用离线配置，不需要模型密钥。"""
import ast
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from planner.config import ROOT, Settings
from lab.__main__ import ensure_ready, stop
from lab.instance import PID
from analysis_sql.validator import UnsafeSQL, validate_sql
from schemas import Plan


def ask(client, question, session=None):
    """打印最重要的中间变量。前端也能看到同一份数据。"""
    response = client.post("/api/chat", json={"message": question, "session_id": session})
    response.raise_for_status()
    data = response.json()
    print("\n", question, "→", data["answer"])
    print("本轮决策", data["decision"])
    print("执行步骤", data["steps"])
    print("下轮记住", data["remembered"])
    return data


def basic(client):
    """验证去重、追问、跨国清空城市、缺条件澄清和覆盖边界。"""
    first = ask(client, "德国比亚迪有多少家经销商？")
    assert first["count"] == 2
    key = first["session_id"]
    city = ask(client, "只看柏林呢？", key)
    assert city["count"] == 1 and city["decision"]["changes"] == {"city": "柏林"}
    other = ask(client, "那法国呢？", key)
    assert other["count"] == 1 and other["remembered"].get("city") is None
    assert ask(client, "法国里昂比亚迪有多少家？")["count"] == 0
    assert ask(client, "德国丰田有多少家？")["status"] == "uncovered"
    partial = ask(client, "比亚迪有多少家？")
    assert partial["status"] == "clarification"
    assert ask(client, "德国", partial["session_id"])["count"] == 2
    assert ask(client, "德国去年销量")["status"] == "unsupported"
    assert ask(client, "列出德国比亚迪地址")["table"]["rows"][0][0] == "BYD"
    assert ask(client, "按城市比较德国比亚迪和名爵")["table"]["columns"] == ["城市", "BYD", "MG"]


def database(client):
    """对比原始服务行和去重数量，检查只读会话。"""
    from sqlalchemy import text

    store = client.app.state.agent.store
    with store.engine.connect() as conn:
        row = conn.execute(text("SELECT CURRENT_USER(), @@transaction_read_only")).one()
        assert row[0].startswith("dealer_reader@") and row[1] == 1
    assert ask(client, "意大利有多少家网点？")["count"] == 180
    assert ask(client, "德国比亚迪售后网点有多少家？")["count"] == 1


def analysis(client):
    """核对四种分析动作，同时验证不在范围内的候选不会被执行。"""
    top = ask(client, "意大利网点最多的前五个城市")
    assert len(top["table"]["rows"]) == 5 and "analyze" in top["steps"]
    assert "LIMIT 5" in top["sql"]
    assert ask(client, "德国比亚迪售后占比")["table"]["rows"] == [[50]]
    assert ask(client, "德国比亚迪和名爵按城市的差值")["table"]["rows"][0][-1] == 1
    assert ask(client, "德国哪些城市同时拥有比亚迪和名爵？")["table"]["rows"] == [["柏林", 2]]
    try:
        validate_sql("SELECT 1", Plan(action="top", country_code="DE"))
    except UnsafeSQL:
        return
    raise AssertionError("非目标查询应被拒绝")


def retrieval(client):
    """验证知识检索、混合查询、引用和知识追问后的会话。"""
    answer = ask(client, "德国比亚迪有多少家？统计口径是什么？")
    assert answer["count"] == 2 and answer["sources"][0]["source"] == "business_rules.md"
    key = answer["session_id"]
    rule = ask(client, "未覆盖和零匹配有什么区别？", key)
    assert rule["sources"][0]["source"] == "data_coverage.md"
    assert ask(client, "那法国呢？", key)["count"] == 1
    mixed = ask(client, "德国比亚迪前两个城市，统计口径是什么？")
    assert "analyze" in mixed["steps"] and "knowledge" in mixed["steps"]


def readability():
    """检查当前版本自编 Python 文件的说明以及函数行数。"""
    folders = [ROOT] + [ROOT / name for name in ("planner", "lab", "analysis_sql", "rag",)]
    for folder in folders:
        for path in folder.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf8"))
            assert ast.get_docstring(tree), path
            for node in ast.walk(tree):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    assert ast.get_docstring(node), (path, node.name)
                    if not isinstance(node, ast.ClassDef):
                        assert node.end_lineno - node.lineno < 30, (path, node.name)


def main():
    """通过接口演练当前版本，遇到与预期不一致的结果就报错。"""
    readability()
    started_here = not PID.exists()
    ensure_ready()
    try:
        with patch("main.load_settings", return_value=Settings()), patch("main.Retriever", side_effect=in_memory_index), TestClient(app) as client:
            basic(client)
            database(client)
            analysis(client)
            retrieval(client)
    finally:
        if started_here:
            stop()
    print("V4 PASS")


def in_memory_index(config, persistent):
    """测试用单独的内存索引，避免和网页争抢磁盘目录。"""
    from rag.retriever import Retriever
    return Retriever(config)


if __name__ == "__main__":
    main()
