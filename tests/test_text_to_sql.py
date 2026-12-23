"""用 pytest 验证受限分析语句和模型反馈，不连接外部服务。"""
import asyncio

import pytest

from app.schemas import Plan
from app.text_to_sql.generator import Candidate, generate
from app.text_to_sql.schema import template
from app.text_to_sql.validator import UnsafeSQL, validate_sql

PLAN = Plan(action="top", country_code="DE")


@pytest.mark.parametrize("query", [
    "DELETE FROM dealer_outlets", "SELECT * FROM dealer_outlets", "SELECT 1; SELECT 2",
    template(PLAN) + " /* hint */", template(PLAN).replace("LIMIT 5", "LIMIT 500"),
    template(PLAN).replace("scoped_outlets", "dealer_outlets_view"),
])
def test_reject_bad_sql(query):
    """超出当前分析范围的语句不能进入数据库。"""
    with pytest.raises(UnsafeSQL):
        validate_sql(query, PLAN)


def test_correction():
    """模拟模型先返回错误列，再按反馈纠正。"""
    class Fake:
        """根据是否收到反馈选择候选。"""

        async def ask(self, prompt, data, schema, name):
            """第二次才提交允许的结构。"""
            return Candidate(sql=template(PLAN) if "feedback" in data else "SELECT city")

    steps = []
    assert "LIMIT 5" in asyncio.run(generate(PLAN, "前五", Fake(), steps))
    assert len(steps) == 3
