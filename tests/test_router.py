"""验证任务分派与缺失参数提示。依赖 QueryPatch，由 pytest 调用。"""
from app.agent.router import missing_condition, route
from app.schemas import QueryPatch


def test_routes():
    """任务与知识需求分别决定工具类型和是否继续检索。"""
    query = QueryPatch(action="top")
    assert missing_condition(query)
    assert route(query, False) == "text_to_sql"
    assert route(query, True) == "hybrid"
    assert route(QueryPatch(action="count"), False) == "parameter_query"
