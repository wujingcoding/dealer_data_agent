"""仅在显式开启教学测试时连接 dealer_test。依赖 pytest 和 SQLAlchemy。"""
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings
from app.database.connection import open_repository
from app.main import create_app
from app.schemas import Plan
from app.tools.dealer_query import execute_query

pytestmark = pytest.mark.skipif(os.getenv("DEALER_TEST_MYSQL") != "1", reason="需启用独立教学实例测试")


@pytest.fixture
def repo():
    """专用测试库，应用账号仅具 SELECT 权限。"""
    repository = open_repository(Settings(source="mysql"), "dealer_test")
    yield repository
    repository.engine.dispose()


def test_snapshot_and_readonly(repo):
    """检查项目账号和会话的只读设置。"""
    with repo.engine.connect() as db:
        name, account, readonly = db.execute(text("SELECT DATABASE(), CURRENT_USER(), @@transaction_read_only")).one()
        assert (name, account, readonly) == ("dealer_test", "dealer_reader@127.0.0.1", 1)
    assert execute_query(repo, Plan(country_code="IT", action="count")).count == 180


def test_parity(repo):
    """对照 JSON 验证相同样本的聚合、明细及去重。"""
    baseline = open_repository(Settings())
    for country in baseline.coverage:
        for action in ["list", "count", "compare"]:
            plan = Plan(action=action, country_code=country, brands=["BYD", "MG"], group_by_city=True)
            first, second = [execute_query(source, plan) for source in (baseline, repo)]
            assert first.count == second.count
            assert first.table == second.table


@pytest.mark.parametrize("question,expected", [
    ("德国比亚迪经销商最多的前五个城市", [["柏林", 1], ["汉堡", 1]]),
    ("德国哪些城市同时拥有比亚迪和名爵", [["柏林", 2]]),
    ("德国比亚迪和名爵按城市的差值", [["汉堡", 1, 0, 1], ["柏林", 1, 1, 0], ["慕尼黑", 0, 1, -1]]),
    ("德国比亚迪的售后占比", [[50]]),
    ("法国里昂比亚迪的售后占比", []),
])
def test_mysql_analysis(repo, question, expected):
    """在实际教学 MySQL 中核对四类分析与零分母。"""
    with TestClient(create_app(Settings(source="mysql"), repository=repo)) as client:
        data = client.post("/api/chat", json={"message": question}).json()
        assert data["route"] == "text_to_sql"
        assert data["table"]["rows"] == expected, data
