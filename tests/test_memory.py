"""pytest 测试上下文显式清空与会话过期，依赖项目的 session 和 context 模块。"""
import pytest
from fastapi import HTTPException

from app.agent.context import merge_context
from app.memory import Sessions
from app.schemas import Decision, QueryPatch


def test_clear_and_keep():
    """null 删除筛选，未传品牌时保留旧值。"""
    previous = QueryPatch(country_code="DE", city="柏林", brands=["BYD"])
    query = merge_context(Decision(intent="refine", changes=QueryPatch(city=None)), previous)
    assert query.city is None and query.brands == ["BYD"]


def test_expiry():
    """淘汰最早的空闲会话，拒绝使用过期 ID。"""
    sessions = Sessions(1)
    with sessions.acquire(None) as first:
        assert first in sessions.active
    with sessions.acquire(None):
        assert first not in sessions.queries
    with pytest.raises(HTTPException), sessions.acquire(first):
        pass
