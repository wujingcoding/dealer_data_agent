"""使用 JSON 样本验证 V1 统计口径，由 pytest 运行。"""
from app.config import ROOT
from app.database.json_repository import JsonDealerRepository
from app.schemas import Plan
from app.tools.dealer_query import execute_query


def test_deduplication_respects_outlet_type():
    """验证服务筛选和物理去重。"""
    repo = JsonDealerRepository(ROOT / "data" / "demo_dealers.json")
    plan = Plan(action="count", country_code="DE", brands=["BYD"])
    assert execute_query(repo, plan).count == 2
    assert execute_query(repo, plan.model_copy(update={"outlet_type": "service"})).count == 1


def test_covered_zero_and_uncovered_are_distinct():
    """零匹配不能与未覆盖混淆。"""
    repo = JsonDealerRepository(ROOT / "data" / "demo_dealers.json")
    plan = Plan(action="count", country_code="FR", brands=["BYD"], city="里昂")
    assert execute_query(repo, plan).count == 0
    missing = execute_query(repo, plan.model_copy(update={"brands": ["TOYOTA"]}))
    assert missing.status == "uncovered"
    assert missing.count is None


def test_brand_comparison_keeps_zeroes_in_city_table():
    """交叉表保留品牌的零值。"""
    repo = JsonDealerRepository(ROOT / "data" / "demo_dealers.json")
    result = execute_query(repo, Plan(action="compare", country_code="DE", brands=["BYD", "MG"],
                                      group_by_city=True))
    assert result.table.columns == ["城市", "BYD", "MG"]
    assert dict((row[0], row[1:]) for row in result.table.rows) == {
        "柏林": [1, 1], "汉堡": [1, 0], "慕尼黑": [0, 1],
    }

