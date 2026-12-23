"""定义请求、计划、引用和答复。依赖 Pydantic，由 API、工作流与工具共用。"""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

Action = Literal["count", "list", "compare", "coverage", "top", "both", "gap", "rate"]
OutletType = Literal["sales", "service"]
Cell = str | int | float


class Schema(BaseModel):
    """统一拒绝未知字段，避免模型拼错参数后静默丢失。"""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class QueryPatch(Schema):
    """本轮修改，未出现的字段沿用上次条件，显式 null 表示清除。"""

    action: Action | None = None
    country_code: str | None = Field(default=None, max_length=40)
    brands: list[str] | None = Field(default=None, max_length=10)
    city: str | None = Field(default=None, max_length=80)
    outlet_type: OutletType | None = None
    group_by_city: bool = False
    limit: int = Field(default=5, ge=1, le=50)


class Plan(QueryPatch):
    """校验通过的执行计划，必须有动作。"""

    action: Action


class Decision(Schema):
    """规划器输出，knowledge 表示数据查询同时需要解释。"""

    intent: Literal["new", "refine", "clarify", "unsupported", "knowledge"]
    knowledge: bool = False
    changes: QueryPatch = Field(default_factory=QueryPatch)
    question: str | None = Field(default=None, max_length=200)


class Dealer(Schema):
    """一条销售或售后服务记录。"""

    outlet_id: str
    country_code: str
    brand: str
    city: str
    name: str
    address: str
    outlet_type: OutletType


class Dataset(Schema):
    """合成快照与覆盖清单。"""

    version: str
    as_of: str
    synthetic: Literal[True]
    coverage: dict[str, list[str]]
    records: list[Dealer]

    @model_validator(mode="after")
    def validate_records(self):
        """检查覆盖范围和物理网点标识的一致性。"""
        locations = {}
        for row in self.records:
            if row.brand not in self.coverage.get(row.country_code, []):
                raise ValueError("记录中的国家与品牌必须在覆盖范围内")
            identity = (row.country_code, row.brand, row.outlet_id)
            location = (row.city, row.name, row.address)
            if identity in locations and locations[identity] != location:
                raise ValueError("同一物理网点的城市、名称和地址必须一致")
            locations[identity] = location
        return self


class Table(Schema):
    """前端结果表。"""

    columns: list[str]
    rows: list[list[Cell]]


class ChatRequest(Schema):
    """聊天请求，首轮不需要会话 ID。"""

    message: str = Field(min_length=1, max_length=500)
    session_id: UUID | None = None


class Citation(Schema):
    """一条可追溯的原文证据。"""

    source: str
    section: str
    chunk_id: str
    text: str
    score: float


class Reply(Schema):
    """节点产生的业务结果与执行记录。"""

    status: Literal["ok", "clarification", "unsupported", "uncovered"]
    answer: str
    plan: Plan | None = None
    table: Table | None = None
    count: int | None = None
    version: str
    as_of: str
    synthetic: bool = True
    method: str | None = None
    sql: str | None = None
    sources: list[Citation] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    elapsed_ms: int = 0
    previous: dict | None = None
    decision: dict = Field(default_factory=dict)
    remembered: dict | None = None


class ChatResponse(Reply):
    """返回浏览器的完整响应。"""

    session_id: UUID
