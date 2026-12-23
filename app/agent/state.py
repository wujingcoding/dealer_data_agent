"""描述一次图执行的数据。依赖 schemas，供 LangGraph 各节点按字段读写。"""
from typing import TypedDict
from app.schemas import Decision, Plan, QueryPatch, Reply


class GraphState(TypedDict, total=False):
    """节点仅返回自己需要更新的键。steps 保存可公开的实际操作。"""

    message: str
    previous: QueryPatch | None
    decision: Decision
    plan: Plan
    next_context: QueryPatch | None
    route: str
    steps: list[str]
    reply: Reply
